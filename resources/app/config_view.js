/* resources/app/config_view.js — Full-page Config (Global + Project Scopes), Rainbow Dirty Save & Live Queue Retry */
(function (global) {
  "use strict";

  const App = global.KBApp;
  const st = App.state;

  const FIELD_SPECS = [
    ["primary_backend", "text"],
    ["primary_model", "text"],
    ["fallback_backend", "text"],
    ["fallback_model", "text"],
    ["fallback_reasoning_effort", "text"],
    ["timeout_seconds", "number"],
    ["auto_tell_on_bump", "bool"],
    ["cluster_threshold", "number"],
    ["total_threshold", "number"],
    ["snooze_delta", "number"],
    ["feedback_retention_days", "number"],
  ];

  async function renderConfigView() {
    const host = document.getElementById("v42-config-view");
    if (!host) return;
    let scope = "global";

    host.innerHTML = `
      <div class="v42-page-head">
        <div>
          <h1>Config &amp; Queue</h1>
          <div class="v42-muted-sm">Global defaults &amp; project overrides · Timeout 30–1800s (default 600s) · Cluster threshold default 5</div>
        </div>
        <div class="v42-board-controls">
          <span id="v42-cfg-unsaved-pill" class="v42-unsaved-pill v42-hidden">Unsaved Changes</span>
          <button type="button" id="v42-cfg-open-logs" class="v42-pill">Open Logs →</button>
          <button type="button" id="v42-cfg-discard" class="v42-pill v42-hidden">Discard</button>
          <button type="button" id="v42-cfg-save" class="v42-pill">Save Config</button>
        </div>
      </div>
      <div id="v42-cfg-msg" class="v42-status-msg"></div>
      <div id="v42-cfg-body" class="v42-bento">Loading config...</div>`;

    const bodyEl = host.querySelector("#v42-cfg-body");
    const msgEl = host.querySelector("#v42-cfg-msg");
    const saveBtn = host.querySelector("#v42-cfg-save");
    const discBtn = host.querySelector("#v42-cfg-discard");
    const unsavedPill = host.querySelector("#v42-cfg-unsaved-pill");

    let snap = {};

    function readForm() {
      const out = {};
      FIELD_SPECS.forEach(([key, kind]) => {
        const el = host.querySelector(`#v42-f-${key}`);
        if (!el) return;
        if (kind === "bool") out[key] = Boolean(el.checked);
        else if (kind === "number") out[key] = Number(el.value);
        else out[key] = el.value.trim();
      });
      return out;
    }

    function updateDirty() {
      const cur = readForm();
      const dirty = FIELD_SPECS.some(([key]) => cur[key] !== snap[key]);
      saveBtn.classList.toggle("v42-save-dirty", dirty);
      discBtn.classList.toggle("v42-hidden", !dirty);
      unsavedPill.classList.toggle("v42-hidden", !dirty);
    }

    async function loadScope(nextScope) {
      scope = nextScope;
      msgEl.textContent = "";
      try {
        const qs = scope === "global" ? "" : `?project=${encodeURIComponent(scope)}`;
        const [cfgRes, statRes] = await Promise.all([
          App.api(`/api/doc/config${qs}`),
          App.api("/api/doc/status").catch(() => ({ jobs: [], running: null, queued_count: 0, deferred_count: 0 })),
        ]);
        const target = scope === "global" ? (cfgRes.global || {}) : (cfgRes.override || cfgRes.effective || {});
        const eff = cfgRes.effective || cfgRes.global || {};
        snap = {};
        FIELD_SPECS.forEach(([key, kind]) => {
          const val = target[key] !== undefined ? target[key] : eff[key];
          snap[key] = kind === "bool" ? Boolean(val) : (kind === "number" ? Number(val) : String(val || ""));
        });

        const scopeOpts = [`<option value="global" ${scope === "global" ? "selected" : ""}>Global Defaults</option>`]
          .concat(st.projects.filter((p) => p.slug !== "all").map((p) =>
            `<option value="${App.esc(p.slug)}" ${scope === p.slug ? "selected" : ""}>Project: ${App.esc(p.slug)}</option>`
          )).join("");

        const jobs = statRes.jobs || [];
        const jobsHtml = jobs.map((j) => {
          const retryable = j.status === "failed" || j.status === "deferred";
          const errLine = j.last_error ? `<div class="v42-status-msg err">${App.esc(String(j.last_error).slice(0, 180))}</div>` : "";
          return `<div class="v42-queue-row">
            <div>
              <span>${App.esc(j.id || "")} · ${App.esc(j.project || "")} · ${App.esc(j.version || "V0.0.0")} · ${App.esc(j.mode || j.kind || "")} · ${App.esc(j.status || "")}</span>
              ${errLine}
            </div>
            ${retryable ? `<button type="button" class="v42-pill" data-retry-job="${App.esc(j.id)}">Retry</button>` : ""}
          </div>`;
        }).join("") || '<div class="v42-muted-sm">Queue idle.</div>';

        const runsHtml = (cfgRes.runs || []).slice(0, 6).map((r) => {
          const errLine = r.error ? `<div class="v42-status-msg err">${App.esc(String(r.error).slice(0, 180))}</div>` : "";
          return `<div class="v42-queue-row">
            <div>
              <span>${App.esc(r.project || "")} · ${App.esc(r.version || "V0.0.0")} · ${App.esc(r.mode || r.kind || "")} · ${App.esc(r.status || "")}</span>
              ${errLine}
            </div>
            <span class="v42-muted-sm">${App.esc(r.created_at || r.started_at || r.updated_at || "")}</span>
          </div>`;
        }).join("") || '<div class="v42-muted-sm">No recent doc runs.</div>';

        bodyEl.className = "";
        bodyEl.innerHTML = `
          <div class="v42-bento">
            <div class="v42-field">
              <label><span>Configuration Scope</span><span>Effective timeout: ${App.esc(eff.timeout_seconds)}s · Cluster: ${App.esc(eff.cluster_threshold)}</span></label>
              <select id="v42-cfg-scope">${scopeOpts}</select>
            </div>
          </div>
          <div class="v42-grid-2">
            <div class="v42-bento">
              <h3 class="v42-sec-title">Runner &amp; Models</h3>
              <div class="v42-field"><label><span>Primary Backend</span></label><input type="text" id="v42-f-primary_backend" value="${App.esc(snap.primary_backend)}" /></div>
              <div class="v42-field"><label><span>Primary Model</span></label><input type="text" id="v42-f-primary_model" value="${App.esc(snap.primary_model)}" /></div>
              <div class="v42-field"><label><span>Fallback Backend</span></label><input type="text" id="v42-f-fallback_backend" value="${App.esc(snap.fallback_backend)}" /></div>
              <div class="v42-field"><label><span>Fallback Model</span></label><input type="text" id="v42-f-fallback_model" value="${App.esc(snap.fallback_model)}" /></div>
              <div class="v42-field"><label><span>Fallback Reasoning Effort</span></label><input type="text" id="v42-f-fallback_reasoning_effort" value="${App.esc(snap.fallback_reasoning_effort)}" /></div>
              <div class="v42-field"><label><span>Timeout (seconds, 30–1800)</span><span>Default: 600s</span></label><input type="number" id="v42-f-timeout_seconds" min="30" max="1800" value="${App.esc(snap.timeout_seconds)}" /></div>
            </div>
            <div class="v42-bento">
              <h3 class="v42-sec-title">Version Thresholds &amp; Automation</h3>
              <div class="v42-field"><label><span>Cluster Threshold</span><span>Default: 5</span></label><input type="number" id="v42-f-cluster_threshold" min="2" max="100" value="${App.esc(snap.cluster_threshold)}" /></div>
              <div class="v42-field"><label><span>Total Threshold</span></label><input type="number" id="v42-f-total_threshold" min="0" max="200" value="${App.esc(snap.total_threshold)}" /></div>
              <div class="v42-field"><label><span>Snooze Delta</span></label><input type="number" id="v42-f-snooze_delta" min="1" max="50" value="${App.esc(snap.snooze_delta)}" /></div>
              <div class="v42-field"><label><span>Feedback Retention (days)</span></label><input type="number" id="v42-f-feedback_retention_days" min="7" max="3650" value="${App.esc(snap.feedback_retention_days)}" /></div>
              <label class="v42-checkbox-row"><input type="checkbox" id="v42-f-auto_tell_on_bump" ${snap.auto_tell_on_bump ? "checked" : ""} /> Auto-queue TELL when Version Bumps</label>
            </div>
          </div>
          <div class="v42-grid-2">
            <div class="v42-bento">
              <h3 class="v42-sec-title">Doc Queue (${statRes.queued_count || 0} queued · ${statRes.deferred_count || 0} deferred)</h3>
              ${jobsHtml}
            </div>
            <div class="v42-bento">
              <h3 class="v42-sec-title">Recent Runs</h3>
              ${runsHtml}
            </div>
          </div>`;

        bodyEl.querySelector("#v42-cfg-scope").addEventListener("change", (e) => loadScope(e.target.value));
        FIELD_SPECS.forEach(([key]) => {
          const el = bodyEl.querySelector(`#v42-f-${key}`);
          if (el) {
            el.addEventListener("input", updateDirty);
            el.addEventListener("change", updateDirty);
          }
        });
        bodyEl.querySelectorAll("[data-retry-job]").forEach((btn) => {
          btn.addEventListener("click", async () => {
            try {
              await App.api("/api/doc/queue/retry", {
                method: "POST",
                body: JSON.stringify({ job_id: btn.getAttribute("data-retry-job") }),
              });
              loadScope(scope);
            } catch (err) {
              msgEl.className = "v42-status-msg err";
              msgEl.textContent = err.message;
            }
          });
        });
        updateDirty();
      } catch (err) {
        bodyEl.innerHTML = `<div class="v42-status-msg err">${App.esc(err.message)}</div>`;
      }
    }

    const logsBtn = host.querySelector("#v42-cfg-open-logs");
    if (logsBtn) logsBtn.addEventListener("click", () => App.switchView("logs"));

    discBtn.addEventListener("click", () => loadScope(scope));
    saveBtn.addEventListener("click", async () => {
      const cfg = readForm();
      try {
        await App.api("/api/doc/config", {
          method: "POST",
          body: JSON.stringify({
            scope: scope === "global" ? "global" : "project",
            project: scope === "global" ? null : scope,
            config: cfg,
          }),
        });
        msgEl.className = "v42-status-msg";
        msgEl.textContent = "Configuration saved.";
        await loadScope(scope);
      } catch (err) {
        msgEl.className = "v42-status-msg err";
        msgEl.textContent = err.message;
      }
    });

    await loadScope("global");
  }

  App.renderConfigView = renderConfigView;
})(window);
