/* SPDX-License-Identifier: MIT
 * Lazy-loads MermaidJS v10 ONLY on pages with <pre class="mermaid"> blocks,
 * applies Google-Cloud-Architecture-style responsive full-width sizing,
 * live light/dark re-rendering, and WCAG F77 SVG ID deduplication.
 */
(async function rousseauMermaidInit() {
  "use strict";
  var blocks = document.querySelectorAll("pre.mermaid");
  if (!blocks.length) return;

  blocks.forEach(function (el) {
    el.dataset.mermaidSrc = el.textContent || "";
  });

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
        fontSize: "15.5px",
        primaryColor: "#24262B",
        primaryTextColor: "#F4F3EF",
        primaryBorderColor: "#8AB4F8",
        lineColor: "#D8D4CC",
        textColor: "#F4F3EF",
        clusterBkg: "#22252A",
        clusterBorder: "#5F6368",
        actorBkg: "#172B44",
        actorBorder: "#8AB4F8",
        actorTextColor: "#F4F3EF",
        actorLineColor: "#80868B",
        noteBkgColor: "#3A2317",
        noteBorderColor: "#FFA683",
        noteTextColor: "#F4F3EF",
        edgeLabelBackground: "#1A1B1E"
      };
    }
    return {
      fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
      fontSize: "15.5px",
      primaryColor: "#FFFFFF",
      primaryTextColor: "#1C1C1E",
      primaryBorderColor: "#1A73E8",
      lineColor: "#455A64",
      textColor: "#1C1C1E",
      clusterBkg: "#F4F6F8",
      clusterBorder: "#9AA0A6",
      actorBkg: "#EEF4FD",
      actorBorder: "#1A73E8",
      actorTextColor: "#1C1C1E",
      actorLineColor: "#80868B",
      noteBkgColor: "#FEF5EC",
      noteBorderColor: "#EA8600",
      noteTextColor: "#1C1C1E",
      edgeLabelBackground: "#FFFFFF"
    };
  }

  function sizeSvgs() {
    document.querySelectorAll("pre.mermaid svg").forEach(function (svg) {
      var vb = svg.viewBox && svg.viewBox.baseVal ? svg.viewBox.baseVal : null;
      var vbW = vb && vb.width ? vb.width : 0;
      svg.removeAttribute("height");
      svg.removeAttribute("width");
      svg.style.width = "100%";
      svg.style.height = "auto";
      if (vbW > 0 && vbW < 480) {
        svg.style.maxWidth = Math.max(Math.round(vbW * 1.25), 540) + "px";
      } else {
        svg.style.maxWidth = "100%";
      }
    });
  }

  function dedupeSvgIds() {
    var seen = Object.create(null);
    document.querySelectorAll("pre.mermaid svg").forEach(function (svg, idx) {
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
          nodeSpacing: 36,
          rankSpacing: 46,
          padding: 16
        },
        sequence: {
          useMaxWidth: false,
          mirrorActors: false,
          actorMargin: 52,
          width: 210,
          height: 58,
          boxMargin: 14,
          messageMargin: 40
        }
      });
      blocks.forEach(function (el) {
        el.removeAttribute("data-processed");
        el.textContent = el.dataset.mermaidSrc || "";
      });
      await mermaid.run({ querySelector: "pre.mermaid" });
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
  } catch (err) {
    console.warn("mermaid load failed", err);
  }
})();
