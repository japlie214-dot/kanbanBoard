/* doc_shared/v530_doc_enhancer.js — Strict-CSP v5.3.0 Doc UX Enhancer */
(function (global) {
  "use strict";

  const TOOLTIPS = [
    { match: /tell/i,     tip: "Re-run kb-doc TELL for this section using current code + open TELL feedback" },
    { match: /show/i,     tip: "Generate or refresh the animated SHOW explainer using current TELL + open SHOW feedback" },
    { match: /feedback/i, tip: "Leave targeted TELL or SHOW feedback for kb-doc" },
    { match: /revert/i,   tip: "Roll back this section to one of the last 5 snapshots" },
    { match: /logs/i,     tip: "Open Live Logs & Queue monitor" },
  ];

  let prevRunning = new Set();
  let activeStage = null;

  function activeProject() {
    const app = document.getElementById("doc-app");
    if (app && app.dataset && app.dataset.project) return app.dataset.project;
    const meta = document.querySelector('meta[name="kb-project"]');
    if (meta && meta.content) return meta.content;
    const m = window.location.pathname.match(/^\/doc\/([^/?#]+)/);
    return m ? decodeURIComponent(m[1]) : "";
  }

  function activeSlug() {
    const cur = document.querySelector("[data-active-slug]");
    if (cur) return cur.getAttribute("data-active-slug") || "";
    const h = (window.location.hash || "").replace(/^#/, "");
    const m = h.match(/^docs\/[^/]+\/([^?]+)/);
    return m ? decodeURIComponent(m[1]) : "";
  }

  function activeMode() {
    const showBtn = Array.from(document.querySelectorAll(".kb-mode-toggle button")).find(
      (b) => b.textContent && b.textContent.trim().toUpperCase() === "SHOW"
    );
    if (showBtn && (showBtn.classList.contains("active") || showBtn.getAttribute("aria-pressed") === "true")) {
      return "show";
    }
    return "tell";
  }

  function relocateActionButtons() {
    const main = document.querySelector(".kb-doc-main") || document.querySelector("main");
    if (!main || document.getElementById("v53-bottom-actions")) return;

    const candidates = Array.from(main.querySelectorAll("button, a")).filter((el) => {
      const txt = (el.textContent || "").trim();
      return /^(↻\s*TELL|TELL WIP…|Generate SHOW|Rendering SHOW…|Feedback|Revert|Logs\s*↗)$/i.test(txt);
    });
    if (!candidates.length) return;

    const footer = document.createElement("footer");
    footer.id = "v53-bottom-actions";
    footer.className = "kb-bottom-actions";

    candidates.forEach((btn) => {
      const txt = (btn.textContent || "").trim();
      const found = TOOLTIPS.find((t) => t.match.test(txt));
      const tip = found ? found.tip : txt;
      const wrap = document.createElement("span");
      wrap.className = "kb-tip-wrap";
      wrap.setAttribute("data-tip", tip);
      btn.setAttribute("title", tip);
      wrap.appendChild(btn);
      footer.appendChild(wrap);
    });
    const docFoot = main.querySelector("#kb-doc-footer");
    if (docFoot) main.insertBefore(footer, docFoot);
    else main.appendChild(footer);
  }

  function enhanceFeedbackTarget() {
    const input = document.querySelector('#kb-doc-fb-panel input, input[placeholder*="feedback" i], textarea[placeholder*="feedback" i]');
    if (!input || document.getElementById("v53-fb-target")) return;
    const wrap = document.createElement("label");
    wrap.className = "kb-fb-target-row";
    wrap.innerHTML = "<span>Target:</span>";
    const sel = document.createElement("select");
    sel.id = "v53-fb-target";
    sel.className = "kb-fb-target-select";
    sel.innerHTML = '<option value="tell">TELL</option><option value="show">SHOW</option>';
    sel.value = activeMode();
    wrap.appendChild(sel);
    input.parentNode.insertBefore(wrap, input);
  }

  const origFetch = global.fetch ? global.fetch.bind(global) : null;
  if (origFetch) {
    global.fetch = function (resource, init) {
      try {
        const url = typeof resource === "string" ? resource : (resource && resource.url) || "";
        if (url.includes("/api/doc/feedback") && init && String(init.method || "GET").toUpperCase() === "POST" && typeof init.body === "string") {
          const body = JSON.parse(init.body);
          if (!body.target) {
            const sel = document.getElementById("v53-fb-target");
            body.target = (sel && sel.value) || activeMode();
            init = Object.assign({}, init, { body: JSON.stringify(body) });
          }
        }
      } catch (_) {}
      return origFetch(resource, init);
    };
  }

  async function autoReloadShow(project, slug) {
    const stageHost = document.querySelector("#kb-show-stage, .kb-show-stage, [data-show-stage]");
    if (!stageHost || !global.CinemaEngine || !slug) return;
    try {
      if (activeStage && typeof activeStage.destroy === "function") {
        activeStage.destroy();
      }
      const modUrl = `/api/doc/show.js?project=${encodeURIComponent(project)}&slug=${encodeURIComponent(slug)}&bust=${Date.now()}`;
      const mod = await import(modUrl);
      if (mod && typeof mod.mountShow === "function") {
        activeStage = mod.mountShow(stageHost, global.CinemaEngine, { project, slug });
      }
    } catch (_) {}
  }

  async function pollDocCompletion() {
    const proj = activeProject();
    if (!proj || !origFetch) return;
    try {
      const res = await origFetch(`/api/doc/status?project=${encodeURIComponent(proj)}`);
      if (!res.ok) return;
      const st = await res.json();
      const jobs = st.jobs || [];
      const curRunning = new Set();
      jobs.forEach((j) => {
        if (j.project === proj && (j.status === "running" || j.status === "queued")) {
          curRunning.add(`${j.mode || j.kind || "show"}:${j.slug || ""}`);
        }
      });

      prevRunning.forEach((key) => {
        if (!curRunning.has(key)) {
          const [mode, slug] = key.split(":");
          const curSlug = activeSlug();
          if (mode === "show" && (!slug || !curSlug || slug === curSlug) && activeMode() === "show") {
            autoReloadShow(proj, slug || curSlug);
          } else if (mode === "tell") {
            window.dispatchEvent(new CustomEvent("kb:doc-updated", { detail: { project: proj, mode, slug } }));
          }
        }
      });
      prevRunning = curRunning;
    } catch (_) {}
  }

  function boot() {
    relocateActionButtons();
    enhanceFeedbackTarget();
    const obs = new MutationObserver(() => {
      relocateActionButtons();
      enhanceFeedbackTarget();
    });
    if (document.body) obs.observe(document.body, { childList: true, subtree: true });
    global.setInterval(pollDocCompletion, 2500);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})(window);
