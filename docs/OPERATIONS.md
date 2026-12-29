# Operations playbook: rousseau-agent.com

Recovery runbook for the site when something is on fire. Kept short
and specific so a call at 3 a.m. isn't the wrong time to learn how the
pipeline works. The standard the site is held to, and the evidence for
each check, is in [WEBSITE-RUNBOOK.md](WEBSITE-RUNBOOK.md).

## Live health check

```bash
# 200, served by the Worker: no x-github-request-id header.
curl -q -4 -sI https://rousseau-agent.com/ | grep -iE '^HTTP|x-github-request-id'

# 404 with the site's own 404 page.
curl -q -4 -s -o /dev/null -w '%{http_code}\n' https://rousseau-agent.com/no-such-page

# The preview Worker (last feat/** push).
curl -q -4 -sI https://rousseau-agent-site-preview.team-rousseau-account.workers.dev/ | head -1
```

If any of these is wrong, jump to the matching section below.

## The serving chain

```
rousseau-agent.com (proxied DNS record in the Cloudflare zone)
        ↓
Worker route rousseau-agent.com/*  → Worker `rousseau-agent-site`
        ↓
Workers static assets: public/ as built by `make build` on main
```

There is no origin server: the Worker answers every request on the
route. The deploy is `.github/workflows/deploy-cloudflare.yml`; its
token and account id are the repository secrets
`CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`.

## Symptom → likely cause map

| Symptom | Likely cause | First-line fix |
| :--- | :--- | :--- |
| Old content after a merge | The main deploy run failed or is still running | Read the latest `Deploy Cloudflare` run on `main`; re-run it once the cause is fixed. |
| `x-github-request-id` header on the apex | The Worker route is missing, so the request reached the old GitHub Pages origin | Check the route `rousseau-agent.com/*` on the `rousseau-agent-site` Worker; re-run the main deploy. |
| Cloudflare `522`/`523` on the apex | No route and an origin record that points nowhere | Same as above: the route must exist. |
| `200` on `/no-such-page` | `not_found_handling` changed in `wrangler.jsonc`, or `404.html` missing from the build | Restore `"404-page"`; `make build` must leave `public/404.html`. |
| Deploy fails at authentication | The API token expired or lost a permission | Owner: issue a new token scoped to the account's Workers and the zone's routes, store it as `CLOUDFLARE_API_TOKEN`. |

## Rolling back

Revert the bad commit on `main` (`git revert <commit>`) through a pull
request; the main deploy then publishes the previous tree. A Worker
version can also be rolled back from the Cloudflare dashboard
(Workers, `rousseau-agent`, Deployments) while the revert lands.

## Escalation

1. Check <https://www.cloudflarestatus.com> for a Workers or zone
   incident.
2. Re-run the last green `Deploy Cloudflare` run on `main`.
3. Zone-level changes (DNS, redirects, headers) are the owner's; the
   runbook lists the current state and the script that applies them.
