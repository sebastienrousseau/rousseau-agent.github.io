/* SPDX-License-Identifier: MIT
 * Lazy-loads MermaidJS v10 ONLY on pages with <pre class="mermaid"> blocks,
 * injects crisp Google-Cloud-style vector SVG icons via safe DOM APIs,
 * auto-fits card & cluster foreignObjects so zero text ever clips,
 * adds golden-ratio spacing, color-codes sequence actors left-to-right,
 * supports live light/dark re-rendering, and deduplicates SVG IDs (WCAG F77).
 */
(async function rousseauMermaidInit() {
  "use strict";
  var blocks = document.querySelectorAll("pre.mermaid");
  if (!blocks.length) return;

  blocks.forEach(function (el) {
    var src = el.textContent || "";
    el.dataset.mermaidSrc = src;
    /* Apply semantic background tint directly on parent figure.mermaid-figure (or pre.mermaid) */
    var host = el.closest("figure.mermaid-figure") || el;
    if (src.indexOf("Header Bar") !== -1 || src.indexOf("Podman Quadlet") !== -1) {
      host.classList.add("mermaid-warm");
    } else if (src.indexOf("Rootless Podman Boundary") !== -1 || src.indexOf("stateDiagram-v2") !== -1) {
      host.classList.add("mermaid-green");
    } else if (src.indexOf("Managed Cloud LLM") !== -1 || src.indexOf("LLMCompressor") !== -1) {
      host.classList.add("mermaid-purple");
    } else if (src.indexOf("sequenceDiagram") !== -1 || src.indexOf("Apple iMessage") !== -1 || src.indexOf("MCP 2026") !== -1) {
      host.classList.add("mermaid-blue");
    } else {
      host.classList.add("mermaid-slate");
    }
  });

  var SVG_NS = "http://www.w3.org/2000/svg";

  /* Static 24x24 stroke-based vector icon paths (zero innerHTML, CodeQL clean). */
  var ICONS = {
    term:     ["M4 17l6-5-6-5", "M12 19h8"],
    chat:     ["M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"],
    route:    ["M16 3h5v5", "M4 20L21 3", "M21 16v5h-5", "M15 15l6 6", "M4 4l5 5"],
    cpu:      ["M9 9h6v6H9z", "M4 4h16v16H4z", "M9 1v3", "M15 1v3", "M9 20v3", "M15 20v3", "M20 9h3", "M20 14h3", "M1 9h3", "M1 14h3"],
    shield:   ["M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z", "M9 12l2 2 4-4"],
    lock:     ["M5 11h14v10H5z", "M7 11V7a5 5 0 0 1 10 0v4"],
    proof:    ["M12 2l3 6 6 .9-4.5 4.3 1.1 6.2L12 16.5 6.4 19.4l1.1-6.2L3 8.9 9 8z"],
    cloud:    ["M18 10h-1.26A8 8 0 1 0 9 20h9a5 5 0 0 0 0-10z"],
    server:   ["M2 4h20v6H2z", "M2 14h20v6H2z", "M6 7h.01", "M6 17h.01"],
    db:       ["M12 3c-4.97 0-9 1.34-9 3v12c0 1.66 4.03 3 9 3s9-1.34 9-3V6c0-1.66-4.03-3-9-3z", "M3 12c0 1.66 4.03 3 9 3s9-1.34 9-3", "M3 6c0 1.66 4.03 3 9 3s9-1.34 9-3"],
    audit:    ["M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z", "M14 2v6h6", "M9 15l2 2 4-4"],
    plug:     ["M12 22v-5", "M9 8V2", "M15 8V2", "M18 8v5a4 4 0 0 1-4 4h-4a4 4 0 0 1-4-4V8z"],
    box:      ["M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z", "M3.27 6.96L12 12.01l8.73-5.05", "M12 22.08V12"],
    mic:      ["M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z", "M19 10v2a7 7 0 0 1-14 0v-2", "M12 19v4", "M8 23h8"],
    layers:   ["M12 2L2 7l10 5 10-5-10-5z", "M2 17l10 5 10-5", "M2 12l10 5 10-5"],
    alert:    ["M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z", "M12 9v4", "M12 17h.01"],
    check:    ["M22 11.08V12a10 10 0 1 1-5.93-9.14", "M22 4L12 14.01l-3-3"],
    heart:    ["M22 12h-4l-3 9L9 3l-3 9H2"],
    disk:     ["M22 12H2", "M5.45 5.11L2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z", "M6 16h.01", "M10 16h.01"],
    layout:   ["M3 3h18v18H3z", "M3 9h18", "M9 21V9"],
    key:      ["M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.777zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4"],
    code:     ["M16 18l6-6-6-6", "M8 6l-6 6 6 6"]
  };

  function buildIconSvg(name) {
    var paths = ICONS[name] || ICONS.box;
    var svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false");
    paths.forEach(function (d) {
      var p = document.createElementNS(SVG_NS, "path");
      p.setAttribute("d", d);
      svg.appendChild(p);
    });
    return svg;
  }

  function injectIcons() {
    document.querySelectorAll("pre.mermaid .gi").forEach(function (badge) {
      if (badge.querySelector("svg")) return;
      var cls = badge.className || "";
      var match = cls.match(/\bico-([a-z]+)\b/);
      var name = match ? match[1] : "box";
      badge.appendChild(buildIconSvg(name));
    });
  }

  /* Auto-fit card & cluster foreignObjects so bold typography NEVER clips. */
  function fitCardsAndClusters() {
    document.querySelectorAll("pre.mermaid > svg g.node").forEach(function (node) {
      var gc = node.querySelector(".gc");
      var fo = node.querySelector("foreignObject");
      var rect = node.querySelector("rect.basic, rect.label-container, rect");
      if (!gc || !fo || !rect) return;
      var neededW = Math.ceil(gc.scrollWidth) + 8;
      var foW = parseFloat(fo.getAttribute("width") || "0");
      var rectW = parseFloat(rect.getAttribute("width") || "0");
      if (neededW > foW) {
        var diff = neededW - foW;
        fo.setAttribute("width", String(neededW));
        var lblG = fo.parentElement;
        if (lblG) {
          var tr = lblG.getAttribute("transform") || "";
          var m = tr.match(/translate\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\)/);
          if (m) {
            lblG.setAttribute("transform", "translate(" + (parseFloat(m[1]) - diff / 2) + ", " + m[2] + ")");
          }
        }
      }
      if (neededW + 12 > rectW) {
        var newRW = neededW + 12;
        rect.setAttribute("width", String(newRW));
        rect.setAttribute("x", String(-newRW / 2));
      }
    });

    /* Add golden-ratio breathing room to stateDiagram-v2 state boxes */
    document.querySelectorAll("pre.mermaid > svg g.statediagram-state").forEach(function (st) {
      var rect = st.querySelector("rect.basic");
      var fo = st.querySelector("foreignObject");
      if (!rect) return;
      var x = parseFloat(rect.getAttribute("x") || "0");
      var y = parseFloat(rect.getAttribute("y") || "0");
      var w = parseFloat(rect.getAttribute("width") || "0");
      var h = parseFloat(rect.getAttribute("height") || "0");
      if (!w || !h) return;
      var padX = 34;
      var padY = 16;
      rect.setAttribute("x", String(x - padX / 2));
      rect.setAttribute("y", String(y - padY / 2));
      rect.setAttribute("width", String(w + padX));
      rect.setAttribute("height", String(h + padY));
      if (fo) {
        var foW = parseFloat(fo.getAttribute("width") || "0");
        fo.setAttribute("width", String(foW + 16));
      }
    });

    /* Keep Mermaid ~~~ invisible layout edges truly invisible despite CSS overrides */
    document.querySelectorAll("pre.mermaid > svg path.flowchart-link, pre.mermaid > svg .edgePath path").forEach(function (p) {
      var stAttr = (p.getAttribute("style") || "").replace(/\s+/g, "");
      if (stAttr.indexOf("stroke-width:0") !== -1 || p.classList.contains("edge-thickness-invisible")) {
        p.style.setProperty("display", "none", "important");
      }
    });

    document.querySelectorAll("pre.mermaid > svg g.cluster").forEach(function (cluster) {
      var rect = cluster.querySelector("rect");
      if (!rect) return;
      var x = parseFloat(rect.getAttribute("x") || "0");
      var y = parseFloat(rect.getAttribute("y") || "0");
      var w = parseFloat(rect.getAttribute("width") || "0");
      var h = parseFloat(rect.getAttribute("height") || "0");
      if (!w || !h) return;
      rect.setAttribute("x", String(x - 16));
      rect.setAttribute("y", String(y - 14));
      rect.setAttribute("width", String(w + 32));
      rect.setAttribute("height", String(h + 28));

      var lbl = cluster.querySelector(".cluster-label");
      var fo = lbl ? lbl.querySelector("foreignObject") : null;
      var span = lbl ? lbl.querySelector("span, div, p") : null;
      if (lbl && fo && span) {
        var textW = Math.ceil(span.scrollWidth) + 24;
        var oldW = parseFloat(fo.getAttribute("width") || "0");
        var targetW = Math.max(oldW + 24, textW);
        fo.setAttribute("width", String(targetW));
        /* Center the expanded cluster label over the cluster rect */
        var centerX = (x - 16) + (w + 32) / 2 - targetW / 2;
        var tr = lbl.getAttribute("transform") || "";
        var m = tr.match(/translate\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\)/);
        var newY = m ? parseFloat(m[2]) - 8 : y - 6;
        lbl.setAttribute("transform", "translate(" + centerX + ", " + newY + ")");
      }
    });
  }

  function polishSequence() {
    document.querySelectorAll("pre.mermaid > svg").forEach(function (svg) {
      var actors = Array.prototype.slice.call(svg.querySelectorAll("rect.actor"));
      if (!actors.length) return;
      /* Group actor rects by unique X position sorted strictly left-to-right */
      var xs = [];
      actors.forEach(function (r) {
        var rx = Math.round(parseFloat(r.getAttribute("x") || "0"));
        if (xs.indexOf(rx) === -1) xs.push(rx);
      });
      xs.sort(function (a, b) { return a - b; });
      actors.forEach(function (r) {
        var rx = Math.round(parseFloat(r.getAttribute("x") || "0"));
        var idx = xs.indexOf(rx);
        r.classList.add("actor-role-" + ((idx % 3) + 1));
      });
      /* Round sequence rect phase bands cleanly and index for AAA dark-mode tinting */
      svg.querySelectorAll("rect.rect").forEach(function (band, bIdx) {
        band.setAttribute("rx", "12");
        band.setAttribute("ry", "12");
        band.classList.add("seq-band-" + ((bIdx % 4) + 1));
      });
    });
  }

  function isDarkMode() {
    var attr = document.documentElement.getAttribute("data-theme");
    if (attr === "dark") return true;
    if (attr === "light") return false;
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  }

  function themeVars(dark) {
    if (dark) {
      return {
        fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
        fontSize: "16px",
        primaryColor: "#22252C",
        primaryTextColor: "#F4F5F7",
        primaryBorderColor: "#669DF6",
        lineColor: "#B8C0CC",
        textColor: "#F4F5F7",
        clusterBkg: "#1E2128",
        clusterBorder: "#5F6368",
        actorBkg: "#172B44",
        actorBorder: "#669DF6",
        actorTextColor: "#F4F5F7",
        actorLineColor: "#78909C",
        noteBkgColor: "#22252C",
        noteBorderColor: "#454B57",
        noteTextColor: "#F4F5F7",
        edgeLabelBackground: "#22252C"
      };
    }
    return {
      fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
      fontSize: "15px",
      primaryColor: "#FFFFFF",
      primaryTextColor: "#1C1C1E",
      primaryBorderColor: "#1A73E8",
      lineColor: "#546E7A",
      textColor: "#1C1C1E",
      clusterBkg: "#F5F7FA",
      clusterBorder: "#B0BEC5",
      actorBkg: "#EFF5FF",
      actorBorder: "#1A73E8",
      actorTextColor: "#111317",
      actorLineColor: "#90A4AE",
      noteBkgColor: "#FFFFFF",
      noteBorderColor: "#CFD8DC",
      noteTextColor: "#1C1C1E",
      edgeLabelBackground: "#FFFFFF"
    };
  }

  function sizeSvgs() {
    document.querySelectorAll("pre.mermaid > svg").forEach(function (svg) {
      var vb = svg.viewBox && svg.viewBox.baseVal ? svg.viewBox.baseVal : null;
      if (vb && vb.width > 0 && vb.height > 0) {
        var pad = 26;
        svg.setAttribute(
          "viewBox",
          (vb.x - pad) + " " + (vb.y - pad) + " " + (vb.width + pad * 2) + " " + (vb.height + pad * 2)
        );
      }
      var vbW = vb && vb.width ? vb.width : 0;
      svg.removeAttribute("height");
      svg.removeAttribute("width");
      svg.style.width = "100%";
      svg.style.height = "auto";
      if (vbW > 0 && vbW < 520) {
        svg.style.maxWidth = Math.max(Math.round(vbW * 1.2), 580) + "px";
      } else {
        svg.style.maxWidth = "100%";
      }
    });
  }

  function dedupeSvgIds() {
    var seen = Object.create(null);
    document.querySelectorAll("pre.mermaid > svg").forEach(function (svg, idx) {
      var rename = Object.create(null);
      svg.querySelectorAll("[id]").forEach(function (node) {
        var orig = node.getAttribute("id");
        if (!orig) return;
        if (!seen[orig]) {
          seen[orig] = true;
          return;
        }
        var fresh = "m" + idx + "-" + orig;
        node.setAttribute("id", fresh);
        rename[orig] = fresh;
      });
      if (!Object.keys(rename).length) return;
      svg.querySelectorAll("*").forEach(function (el) {
        for (var i = 0; i < el.attributes.length; i++) {
          var attr = el.attributes[i];
          var val = attr.value;
          if (!val) continue;
          Object.keys(rename).forEach(function (orig) {
            var fresh = rename[orig];
            if (val.indexOf("url(#" + orig + ")") !== -1) {
              val = val.split("url(#" + orig + ")").join("url(#" + fresh + ")");
            }
            if (val === "#" + orig) {
              val = "#" + fresh;
            }
          });
          if (val !== attr.value) attr.value = val;
        }
      });
    });
  }

  try {
    var mod = await import("https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs");
    var mermaid = mod.default;

    async function renderAll() {
      var dark = isDarkMode();
      mermaid.initialize({
        startOnLoad: false,
        securityLevel: "antiscript",
        theme: "base",
        themeVariables: themeVars(dark),
        flowchart: {
          htmlLabels: true,
          useMaxWidth: false,
          curve: "basis",
          nodeSpacing: 48,
          rankSpacing: 76,
          padding: 10,
          subGraphTitleMargin: { top: 16, bottom: 24 }
        },
        sequence: {
          useMaxWidth: false,
          mirrorActors: false,
          actorMargin: 64,
          width: 224,
          height: 62,
          boxMargin: 18,
          messageMargin: 48,
          noteMargin: 14
        },
        state: {
          useMaxWidth: false,
          dividerMargin: 16,
          sizeUnit: 6,
          padding: 16
        }
      });
      blocks.forEach(function (el) {
        el.removeAttribute("data-processed");
        var src = el.dataset.mermaidSrc || "";
        if (dark) {
          /* Replace light classDef card fills with AAA dark-mode surfaces before Mermaid compiles #id !important rules */
          src = src
            .replace(/classDef ingress[^\n]*/g, "classDef ingress fill:#182233,stroke:#669DF6,stroke-width:2px,color:#F8FAFC")
            .replace(/classDef control[^\n]*/g, "classDef control fill:#261E15,stroke:#F6AD55,stroke-width:2px,color:#F8FAFC")
            .replace(/classDef security[^\n]*/g, "classDef security fill:#14261D,stroke:#5BB974,stroke-width:2px,color:#F8FAFC")
            .replace(/classDef ai[^\n]*/g, "classDef ai fill:#221931,stroke:#C58AF9,stroke-width:2px,color:#F8FAFC")
            .replace(/classDef storage[^\n]*/g, "classDef storage fill:#1E232B,stroke:#94A3B8,stroke-width:2px,color:#F8FAFC")
            .replace(/classDef alert[^\n]*/g, "classDef alert fill:#32181A,stroke:#F87171,stroke-width:2px,color:#F8FAFC")
            .replace(/classDef decision[^\n]*/g, "classDef decision fill:#2B2012,stroke:#F6AD55,stroke-width:2px,color:#F8FAFC")
            .replace(/classDef stIngress[^\n]*/g, "classDef stIngress fill:#182233,stroke:#669DF6,color:#F8FAFC")
            .replace(/classDef stControl[^\n]*/g, "classDef stControl fill:#261E15,stroke:#F6AD55,color:#F8FAFC")
            .replace(/classDef stSecurity[^\n]*/g, "classDef stSecurity fill:#14261D,stroke:#5BB974,color:#F8FAFC")
            .replace(/classDef stAi[^\n]*/g, "classDef stAi fill:#221931,stroke:#C58AF9,color:#F8FAFC")
            .replace(/classDef stStorage[^\n]*/g, "classDef stStorage fill:#1E232B,stroke:#94A3B8,color:#F8FAFC")
            .replace(/classDef stAlert[^\n]*/g, "classDef stAlert fill:#32181A,stroke:#F87171,color:#F8FAFC");
        }
        el.textContent = src;
      });
      await mermaid.run({ querySelector: "pre.mermaid" });
      injectIcons();
      fitCardsAndClusters();
      polishSequence();
      sizeSvgs();
      dedupeSvgIds();
    }

    await renderAll();

    var obs = new MutationObserver(function (mutations) {
      for (var i = 0; i < mutations.length; i++) {
        if (mutations[i].attributeName === "data-theme") {
          renderAll().catch(function () {});
          break;
        }
      }
    });
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    if (window.matchMedia) {
      var mq = window.matchMedia("(prefers-color-scheme: dark)");
      if (mq.addEventListener) {
        mq.addEventListener("change", function () { renderAll().catch(function () {}); });
      }
    }
  } catch (err) {
    console.warn("mermaid load failed", err);
  }
})();
