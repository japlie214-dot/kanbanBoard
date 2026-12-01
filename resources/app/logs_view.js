/* resources/app/logs_view.js — Full-page kb-doc Logs, Queue Inspector, Attempt Trace & Live Refresh */
(function (global) {
  "use strict";

  const App = global.KBApp;
  const st = App.state;
  let pollTimer = null;

  function stopPoll() {
    if (pollTimer) {
      clearInterval(pollTimer);
      pollTimer = null;
    }
  }

  function statusBadgeCls(status) {
    const s = String(status || "").toLowerCase();
    if (s === "done" || s === "ok") return "ok";
    if (s === "failed" || s === "error") return "err";
    if (s === "running" || s === "queued") return "run";
    return "warn";
  }

  function formatDuration(ms) {
    const n = Number(ms);
    if (!Number.isFinite(n) || n <= 0) return "";
    return n >= 1000 ? `${(n / 1000).toFixed(1)}s` : `${Math.round(n)}ms`;
  }

  function renderAttempts(attempts) {
    if (!Array.isArray(attempts) || !attempts.length) return "";
    const rows = attempts.map((a) => {
      const tag = a.is_fallback ? "fallback" : "primary";
      const dur = formatDuration(a.duration_ms);
      const cls = a.error ? "err" : "ok";
      const msg = a.error ? ` — ${App.esc(a.error)}` : " — succeeded";
      return `<div class="v42-attempt-row ${cls}">
        <strong>${App.esc(a.backend || "")}</strong> (${App.esc(a.model || "")} · ${tag}${dur ? " · " + App.esc(dur) : ""})${msg}
      </div>`;
    }).join("");
    return `<div class="v42-attempts">${rows}</div>`;
  }

  async function renderLogsView() {
    const host = document.getElementById("v42-logs-view");
    if (!host) return;
    stopPoll();

    if (!st.logsFilter) {
      st.logsFilter = {
        project: st.activeProject && st.activeProject !== "all" ? st.activeProject : "all",
        status: "all",
        mode: "all",
        autoRefresh: true,
      };
    }

    host.innerHTML = `
      <div class="v42-page-head">
        <div>
          <h1>kb-doc Logs &amp; Queue</h1>
          <div class="v42-muted-sm">Inspect background TELL/SHOW queue jobs, backend fallback attempts, failures, and run outputs.</div>
        </div>
        <div class="v42-board-controls">
          <button type="button" id="v42-logs-trigger-tell" class="v42-pill cta v42-hidden">↻ Run TELL</button>
          <button type="button" id="v42-logs-refresh" class="v42-pill">↻ Refresh</button>
        </div>
      </div>
      <div id="v42-logs-msg" class="v42-status-msg"></div>
      <div id="v42-logs-body" class="v42-bento">Loading logs...</div>`;

    const msgEl = host.querySelector("#v42-logs-msg");
    const bodyEl = host.querySelector("#v42-logs-body");
    const triggerBtn = host.querySelector("#v42-logs-trigger-tell");
    const refreshBtn = host.querySelector("#v42-logs-refresh");

    async function fetchAndRender() {
      if (st.activeView !== "logs") {
        stopPoll();
        return;
      }
      const f = st.logsFilter;
      const qs = f.project !== "all" ? `?project=${encodeURIComponent(f.project)}&limit=80` : "?limit=80";
      try {
        const data = await App.api(`/api/doc/logs${qs}`);
        const q = data.queue || {};
        const jobsAll = Array.isArray(q.jobs) ? q.jobs : [];
        const runsAll = Array.isArray(data.runs) ? data.runs : [];

        const jobs = jobsAll.filter((j) => {
          if (f.status !== "all" && String(j.status || "").toLowerCase() !== f.status) return false;
          if (f.mode !== "all" && String(j.mode || "").toLowerCase() !== f.mode) return false;
          return true;
        });

        const runs = runsAll.filter((r) => {
          if (f.mode !== "all" && String(r.mode || "").toLowerCase() !== f.mode) return false;
          if (f.status === "failed" && r.status !== "error") return false;
          if (f.status === "done" && r.status !== "ok") return false;
          if (f.status === "running" || f.status === "queued" || f.status === "deferred") return false;
          return true;
        });

        const selectedVer = f.project !== "all" && st.versionCache[f.project] ? st.versionCache[f.project].version : "V0.0.0";
        if (triggerBtn) {
          const canTrigger = f.project !== "all" && selectedVer && selectedVer !== "V0.0.0";
          triggerBtn.classList.toggle("v42-hidden", !canTrigger);
          if (canTrigger) triggerBtn.textContent = `↻ Run TELL (${f.project} ${selectedVer})`;
        }

        const projOpts = [`<option value="all" ${f.project === "all" ? "selected" : ""}>All Projects</option>`]
          .concat(st.projects.filter((p) => p.slug !== "all").map((p) => {
            const v = (st.versionCache[p.slug] && st.versionCache[p.slug].version) || "V0.0.0";
            return `<option value="${App.esc(p.slug)}" ${f.project === p.slug ? "selected" : ""}>${App.esc(p.slug)} (${App.esc(v)})</option>`;
          })).join("");

        const jobsHtml = jobs.map((j) => {
          const retryable = j.status === "failed" || j.status === "deferred";
          const resMeta = j.result || {};
          const backendTxt = resMeta.backend_used ? ` · ${resMeta.backend_used}${resMeta.fallback_used ? " (fallback)" : ""}` : "";
          const durTxt = formatDuration(resMeta.duration_ms);
          const ticketCount = Array.isArray(j.shipped_tickets) ? j.shipped_tickets.length : 0;
          const upsertedTxt = Array.isArray(resMeta.upserted) && resMeta.upserted.length
            ? ` · sections: ${resMeta.upserted.join(", ")}`
            : "";
          const errHtml = j.last_error ? `<pre class="v42-log-err">${App.esc(j.last_error)}</pre>` : "";
          return `<div class="v42-log-card">
            <div class="v42-log-head">
              <div>
                <span class="v42-badge ${statusBadgeCls(j.status)}">${App.esc(String(j.status || "").toUpperCase())}</span>
                <strong>${App.esc(j.project || "")}</strong>
                <span class="v42-p-ver">${App.esc(j.version || "V0.0.0")}</span>
                <span class="v42-muted-sm">${App.esc(String(j.mode || "").toUpperCase())}${j.slug ? " · " + App.esc(j.slug) : ""} · ${App.esc(j.id || "")}${App.esc(backendTxt)}${durTxt ? " · " + App.esc(durTxt) : ""}</span>
              </div>
              <div class="v42-board-controls">
                ${retryable ? `<button type="button" class="v42-pill cta" data-retry-job="${App.esc(j.id)}">Retry Now</button>` : ""}
                <a class="v42-pill" href="/doc/${encodeURIComponent(j.project || "")}" target="_blank" rel="noopener">Docs ↗</a>
              </div>
            </div>
            <div class="v42-muted-sm">Reason: ${App.esc(j.reason || "manual")} · Tickets: ${ticketCount}${App.esc(upsertedTxt)} · Updated: ${App.esc(j.updated_at || j.created_at || "")}</div>
            ${renderAttempts(j.attempts)}
            ${errHtml}
          </div>`;
        }).join("") || '<div class="v42-muted-sm">No matching queue jobs.</div>';

        const runsHtml = runs.map((r) => {
          const durTxt = formatDuration(r.duration_ms);
          const upserted = Array.isArray(r.upserted) && r.upserted.length
            ? `<div class="v42-muted-sm">Upserted sections: ${App.esc(r.upserted.join(", "))}</div>`
            : "";
          const errHtml = r.error ? `<pre class="v42-log-err">${App.esc(r.error)}</pre>` : "";
          const backendTxt = r.backend_used ? ` · ${r.backend_used}${r.fallback_used ? " (fallback)" : ""}` : "";
          return `<div class="v42-log-card">
            <div class="v42-log-head">
              <div>
                <span class="v42-badge ${statusBadgeCls(r.status)}">${App.esc(String(r.status || "").toUpperCase())}</span>
                <strong>${App.esc(r.project || "")}</strong>
                <span class="v42-p-ver">${App.esc(r.version || "V0.0.0")}</span>
                <span class="v42-muted-sm">${App.esc(String(r.mode || "").toUpperCase())}${r.section ? " · " + App.esc(r.section) : ""} · ${App.esc(r.run_id || "")}${App.esc(backendTxt)}${durTxt ? " · " + App.esc(durTxt) : ""}</span>
              </div>
              <span class="v42-muted-sm">${App.esc(r.created_at || "")}</span>
            </div>
            ${upserted}
            ${renderAttempts(r.attempts)}
            ${errHtml}
          </div>`;
        }).join("") || '<div class="v42-muted-sm">No recorded kb-doc runs yet.</div>';

        bodyEl.className = "";
        bodyEl.innerHTML = `
          <div class="v42-kpi-grid">
            <div class="v42-bento v42-kpi"><span class="v42-muted-sm">Running</span><strong>${(q.running || []).length}</strong></div>
            <div class="v42-bento v42-kpi"><span class="v42-muted-sm">Queued</span><strong>${q.queued_count || 0}</strong></div>
            <div class="v42-bento v42-kpi"><span class="v42-muted-sm">Deferred</span><strong>${q.deferred_count || 0}</strong></div>
            <div class="v42-bento v42-kpi"><span class="v42-muted-sm">Failed</span><strong>${q.failed_count || 0}</strong></div>
            <div class="v42-bento v42-kpi"><span class="v42-muted-sm">Succeeded</span><strong>${q.done_count || 0}</strong></div>
          </div>
          <div class="v42-bento v42-logs-toolbar">
            <select id="v42-logs-proj" aria-label="Filter logs by project">${projOpts}</select>
            <select id="v42-logs-status" aria-label="Filter logs by status">
              <option value="all" ${f.status === "all" ? "selected" : ""}>All statuses</option>
              <option value="running" ${f.status === "running" ? "selected" : ""}>Running</option>
              <option value="queued" ${f.status === "queued" ? "selected" : ""}>Queued</option>
              <option value="deferred" ${f.status === "deferred" ? "selected" : ""}>Deferred</option>
              <option value="failed" ${f.status === "failed" ? "selected" : ""}>Failed / Error</option>
              <option value="done" ${f.status === "done" ? "selected" : ""}>Done / OK</option>
            </select>
            <select id="v42-logs-mode" aria-label="Filter logs by mode">
              <option value="all" ${f.mode === "all" ? "selected" : ""}>All modes</option>
              <option value="tell" ${f.mode === "tell" ? "selected" : ""}>TELL</option>
              <option value="show" ${f.mode === "show" ? "selected" : ""}>SHOW</option>
            </select>
            <label class="v42-checkbox-row"><input type="checkbox" id="v42-logs-auto" ${f.autoRefresh ? "checked" : ""} /> Auto-refresh (3s)</label>
          </div>
          <div class="v42-bento">
            <h3 class="v42-sec-title">Queue Jobs (${jobs.length})</h3>
            ${jobsHtml}
          </div>
          <div class="v42-bento">
            <h3 class="v42-sec-title">Execution Run History (${runs.length})</h3>
            ${runsHtml}
          </div>`;

        bodyEl.querySelector("#v42-logs-proj").addEventListener("change", (e) => {
          st.logsFilter.project = e.target.value;
          fetchAndRender();
        });
        bodyEl.querySelector("#v42-logs-status").addEventListener("change", (e) => {
          st.logsFilter.status = e.target.value;
          fetchAndRender();
        });
        bodyEl.querySelector("#v42-logs-mode").addEventListener("change", (e) => {
          st.logsFilter.mode = e.target.value;
          fetchAndRender();
        });
        bodyEl.querySelector("#v42-logs-auto").addEventListener("change", (e) => {
          st.logsFilter.autoRefresh = Boolean(e.target.checked);
          syncPoll();
        });
        bodyEl.querySelectorAll("[data-retry-job]").forEach((btn) => {
          btn.addEventListener("click", async () => {
            btn.disabled = true;
            try {
              await App.api("/api/doc/queue/retry", {
                method: "POST",
                body: JSON.stringify({ job_id: btn.getAttribute("data-retry-job") }),
              });
              msgEl.className = "v42-status-msg";
              msgEl.textContent = "Re-queued job immediately.";
              await fetchAndRender();
            } catch (err) {
              btn.disabled = false;
              msgEl.className = "v42-status-msg err";
              msgEl.textContent = err.message;
            }
          });
        });

        syncPoll();
      } catch (err) {
        bodyEl.innerHTML = `<div class="v42-status-msg err">${App.esc(err.message)}</div>`;
      }
    }

    function syncPoll() {
      stopPoll();
      if (st.activeView === "logs" && st.logsFilter && st.logsFilter.autoRefresh) {
        pollTimer = setInterval(fetchAndRender, 3000);
      }
    }

    if (refreshBtn) refreshBtn.addEventListener("click", fetchAndRender);
    if (triggerBtn) {
      triggerBtn.addEventListener("click", async () => {
        const proj = st.logsFilter.project;
        if (!proj || proj === "all") return;
        triggerBtn.disabled = true;
        try {
          await App.api("/api/doc/tell/refresh", {
            method: "POST",
            body: JSON.stringify({ project: proj }),
          });
          msgEl.className = "v42-status-msg";
          msgEl.textContent = `Queued TELL refresh for ${proj}.`;
          await fetchAndRender();
        } catch (err) {
          msgEl.className = "v42-status-msg err";
          msgEl.textContent = err.message;
        } finally {
          triggerBtn.disabled = false;
        }
      });
    }

    await fetchAndRender();
  }

  App.renderLogsView = renderLogsView;
  App.stopLogsPoll = stopPoll;
})(window);
