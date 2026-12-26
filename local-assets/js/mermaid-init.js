/* SPDX-License-Identifier: MIT
 * Lazy-loads MermaidJS v10 ONLY on pages with <pre class="mermaid"> blocks,
 * matches Opensource theme tokens in light and dark mode, sizes SVGs for
 * full-column legibility, re-renders on theme toggle, and deduplicates SVG IDs.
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
        fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, sans-serif",
        fontSize: "16px",
        primaryColor: "#252527",
        primaryTextColor: "#F0EEE9",
        primaryBorderColor: "#FFA683",
        secondaryColor: "#2C2C2F",
        tertiaryColor: "#1C1C1E",
        lineColor: "#D8D4CC",
        textColor: "#F0EEE9",
        clusterBkg: "#232325",
        clusterBorder: "#7D7973",
        actorBkg: "#252527",
        actorBorder: "#FFA683",
        actorTextColor: "#F0EEE9",
        actorLineColor: "#7D7973",
        noteBkgColor: "#3D2318",
        noteBorderColor: "#FFA683",
        noteTextColor: "#F0EEE9",
        labelBoxBkgColor: "#232325",
        labelBoxBorderColor: "#7D7973",
        labelTextColor: "#F0EEE9",
        edgeLabelBackground: "#252527"
      };
    }
    return {
      fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, sans-serif",
      fontSize: "16px",
      primaryColor: "#F0EEE9",
      primaryTextColor: "#1C1C1E",
      primaryBorderColor: "#7F2805",
      secondaryColor: "#E7E3DC",
      tertiaryColor: "#FAF9F6",
      lineColor: "#3A3936",
      textColor: "#1C1C1E",
      clusterBkg: "#E7E3DC",
      clusterBorder: "#7E7972",
      actorBkg: "#F0EEE9",
      actorBorder: "#7F2805",
      actorTextColor: "#1C1C1E",
      actorLineColor: "#7E7972",
      noteBkgColor: "#FBE3D8",
      noteBorderColor: "#7F2805",
      noteTextColor: "#1C1C1E",
      labelBoxBkgColor: "#E7E3DC",
      labelBoxBorderColor: "#7E7972",
      labelTextColor: "#1C1C1E",
      edgeLabelBackground: "#FAF9F6"
    };
  }

  function sizeSvgs() {
    document.querySelectorAll("pre.mermaid svg").forEach(function (svg) {
      svg.removeAttribute("height");
      var vb = svg.getAttribute("viewBox");
      if (!vb) return;
      var parts = vb.trim().split(/[\s,]+/).map(Number);
      if (parts.length !== 4 || !parts[2] || !parts[3]) return;
      var vbW = parts[2];
      // Render at generous readable scale without overscaling narrow 1-column graphs.
      var targetMax = Math.max(540, Math.min(Math.round(vbW * 1.15), 820));
      svg.style.width = "100%";
      svg.style.maxWidth = targetMax + "px";
      svg.style.height = "auto";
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
          nodeSpacing: 40,
          rankSpacing: 50,
          padding: 16
        },
        sequence: {
          useMaxWidth: false,
          mirrorActors: false,
          actorMargin: 50,
          width: 190,
          height: 56,
          boxMargin: 12,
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
