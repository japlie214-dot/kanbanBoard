/* resources/app/state.js — Shared strict-CSP state, API helpers, and SemVer utilities */
(function (global) {
  "use strict";

  const state = {
    activeView: "board",
    activeProject: "all",
    projects: [],
    versionCache: {},
    activeCaseId: null,
    expandedRelease: null,
    highlightedRefs: new Set(),
    highlightLabel: "",
  };

  function csrfToken() {
    const m = document.querySelector('meta[name="kb-csrf"]');
    return m ? m.getAttribute("content") || "" : "";
  }

  async function api(url, opts) {
    const o = opts || {};
    const headers = Object.assign({ "Content-Type": "application/json" }, o.headers || {});
    if (o.method && o.method !== "GET") headers["X-Kanban-CSRF"] = csrfToken();
    const res = await fetch(url, Object.assign({}, o, { headers }));
    const data = await res.json().catch(() => ({ ok: false, error: "Invalid JSON" }));
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
    return data;
  }

  function esc(s) {
    return String(s || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function abbrFor(slug) {
    if (slug === "all") return "ALL";
    const parts = String(slug || "").split(/[-_\s]+/).filter(Boolean);
    if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
    return String(slug || "PR").slice(0, 2).toUpperCase();
  }

  function parseSemver(v) {
    const m = String(v || "").trim().match(/^[vV]?(\d+)\.(\d+)\.(\d+)$/);
    return m ? [Number(m[1]), Number(m[2]), Number(m[3])] : null;
  }

  function gtSemver(a, b) {
    if (!a || !b) return false;
    for (let i = 0; i < 3; i++) {
      if (a[i] !== b[i]) return a[i] > b[i];
    }
    return false;
  }

  global.KBApp = {
    state,
    csrfToken,
    api,
    esc,
    abbrFor,
    parseSemver,
    gtSemver,
  };
})(window);
