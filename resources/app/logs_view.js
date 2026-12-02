/* resources/app/logs_view.js — Strict-CSP v5.2.0 Unified Live Wide-Event Logs & kb-doc Queue Monitor */
(function (global) {
  "use strict";

  const App = global.KBApp || (global.KBApp = {});
  const st = App.state || (App.state = {});
  let events = [];
  let buffered = [];
  let paused = false;
  let sse = null;
  let pollTimer = null;
  let latestSeq = 0;
  let activeTrace = "";
  let showDocRuns = false;

  function esc(str) {
    return App.esc
      ? App.esc(str)
      : String(str || "")
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;")
          .replace(/'/g, "&#39;");
  }

  function stopPoll() {
    if (pollTimer) {
      clearInterval(pollTimer);
      pollTimer = null;
    }
    if (sse) {
      try {
        sse.close();
      } catch (_) {}
      sse = null;
    }
  }

  function fmtTime(ts) {
    const m = String(ts || "").match(/T(\d{2}:\d{2}:\d{2})/);
    return m ? m[1] : String(ts || "").slice(0, 8);
  }

  function formatDuration(ms) {
    const n = Number(ms);
    if (!Number.isFinite(n) || n <= 0) return "";
    return n >= 1000 ? `${(n / 1000).toFixed(1)}s` : `${Math.round(n)}ms`;
  }

  function statusBadgeCls(status) {
    const s = String(status || "").toLowerCase();
    if (s === "done" || s === "ok") return "ok";
    if (s === "failed" || s === "error") return "err";
    if (s === "running" || s === "queued") return "run";
    return "warn";
  }

  function currentFilters() {
    const lvl = (document.getElementById("v52-f-level") || {}).value || "";
    const src = (document.getElementById("v52-f-source") || {}).value || "";
    const proj = (document.getElementById("v52-f-proj") || {}).value || "";
    const q = ((document.getElementById("v52-f-search") || {}).value || "").trim().toLowerCase();
    return { lvl, src, proj, q, trace: activeTrace };
  }

  function matches(ev, f) {
    if (f.lvl && String(ev.level || "").toLowerCase() !== f.lvl) return false;
    if (f.src && String(ev.source || "").toLowerCase() !== f.src) return false;
    if (f.proj && f.proj !== "all" && String(ev.project || "").toLowerCase() !== f.proj.toLowerCase()) return false;
    if (f.trace && String(ev.trace_id || "") !== f.trace) return false;
    if (f.q) {
      const hay = `${ev.event || ""} ${ev.summary || ""} ${ev.project || ""} ${ev.ref || ""} ${JSON.stringify(ev.error || "")} ${JSON.stringify(ev.detail || "")}`.toLowerCase();
      if (!hay.includes(f.q)) return false;
    }
    return true;
  }

  function renderRows() {
    const listEl = document.getElementById("v52-log-list");
    if (!listEl) return;
    const f = currentFilters();
    const visible = events.filter((e) => matches(e, f)).slice(0, 200);

    const traceBadge = document.getElementById("v52-trace-chip");
    if (traceBadge) {
      traceBadge.textContent = activeTrace ? `trace: ${activeTrace} ×` : "";
      traceBadge.classList.toggle("v42-hidden", !activeTrace);
    }

    if (!visible.length) {
      listEl.innerHTML = `<div class="v52-empty">No matching wide-event logs yet.</div>`;
      return;
    }

    listEl.innerHTML = visible.map((e, idx) => {
      const lvl = esc(e.level || "info");
      const refLabel = e.ref || e.project || "—";
      const ms = typeof e.duration_ms === "number" ? `${e.duration_ms}ms` : "—";
      const jsonPretty = JSON.stringify(e, null, 2);
      const traceBtn = e.trace_id
        ? `<button type="button" class="v42-pill" data-filter-trace="${esc(e.trace_id)}">Filter trace_id</button>`
        : "";
      return `
        <div class="v52-log-row">
          <div class="v52-log-main" data-expand-idx="${idx}">
            <span class="v52-ts">${esc(fmtTime(e.ts))}</span>
            <span class="v52-lvl v52-lvl-${lvl}">${lvl}</span>
            <span class="v52-src">${esc(e.source || "sys")}</span>
            <span>${esc(e.event || "")}</span>
            <span class="v52-ts">${esc(refLabel)}</span>
            <span class="v52-ms">${esc(ms)}</span>
            <span class="v52-summary">${esc(e.summary || (e.error && e.error.msg) || "")}</span>
          </div>
          <div class="v52-log-detail v42-hidden" data-detail-idx="${idx}">
            <pre class="v52-log-pre">${esc(jsonPretty)}</pre>
            <div class="v52-detail-actions">
              ${traceBtn}
              <button type="button" class="v42-pill" data-copy-one="${idx}">Copy JSON</button>
            </div>
          </div>
        </div>`;
    }).join("");

    listEl.querySelectorAll("[data-expand-idx]").forEach((row) => {
      row.addEventListener("click", () => {
        const i = row.getAttribute("data-expand-idx");
        const det = listEl.querySelector(`[data-detail-idx="${i}"]`);
        if (det) det.classList.toggle("v42-hidden");
      });
    });

    listEl.querySelectorAll("[data-filter-trace]").forEach((btn) => {
      btn.addEventListener("click", (ev) => {
        ev.stopPropagation();
        activeTrace = btn.getAttribute("data-filter-trace") || "";
        renderRows();
      });
    });

    listEl.querySelectorAll("[data-copy-one]").forEach((btn) => {
      btn.addEventListener("click", async (ev) => {
        ev.stopPropagation();
        const i = Number(btn.getAttribute("data-copy-one"));
        const item = visible[i];
        if (!item) return;
        try {
          await navigator.clipboard.writeText(JSON.stringify(item));
        } catch (_) {}
        btn.textContent = "Copied";
        window.setTimeout(() => {
          btn.textContent = "Copy JSON";
        }, 1200);
      });
    });
  }

  function updatePauseButton() {
    const btn = document.getElementById("v52-btn-pause");
    if (!btn) return;
    const dotCls = paused ? "v52-live-dot paused" : "v52-live-dot";
    const label = paused ? `Paused (${buffered.length} new)` : "Live";
    btn.innerHTML = `<span class="${dotCls}"></span>${esc(label)}`;
  }

  function renderAttempts(attempts) {
    if (!Array.isArray(attempts) || !attempts.length) return "";
    const rows = attempts.map((a) => {
      const tag = a.is_fallback ? "fallback" : "primary";
      const dur = formatDuration(a.duration_ms);
      const cls = a.error ? "err" : "ok";
      const msg = a.error ? ` — ${esc(a.error)}` : " — succeeded";
      return `<div class="v42-attempt-row ${cls}"><strong>${esc(a.backend || "")}</strong> (${esc(a.model || "")} · ${tag}${dur ? " · " + esc(dur) : ""})${msg}</div>`;
    }).join("");
    return `<div class="v42-attempts">${rows}</div>`;
  }

  async function retryJob(jobId) {
    const msgEl = document.getElementById("v42-logs-msg");
    try {
      await App.api("/api/doc/queue/retry", {
        method: "POST",
        body: JSON.stringify({ job_id: jobId }),
      });
      if (msgEl) {
        msgEl.className = "v42-status-msg";
        msgEl.textContent = `Re-queued job ${jobId}.`;
      }
      await loadQueueAndRuns();
    } catch (err) {
      if (msgEl) {
        msgEl.className = "v42-status-msg err";
        msgEl.textContent = err.message || "Retry failed";
      }
    }
  }

  async function loadQueueAndRuns() {
    const strip = document.getElementById("v52-queue-strip");
    const runsBox = document.getElementById("v52-doc-runs-box");
    const triggerBtn = document.getElementById("v42-logs-trigger-tell");
    if (!strip) return;

    const projEl = document.getElementById("v52-f-proj");
    const projFilter = (projEl && projEl.value) ? projEl.value.trim() : "";
    const qsProj = projFilter && projFilter !== "all" ? `project=${encodeURIComponent(projFilter)}&limit=40` : "limit=40";

    if (triggerBtn) {
      const targetProj = projFilter || (st.activeProject && st.activeProject !== "all" ? st.activeProject : "");
      const ver = targetProj && st.versionCache && st.versionCache[targetProj] ? st.versionCache[targetProj].version : "V0.0.0";
      const canTrigger = Boolean(targetProj && ver && ver !== "V0.0.0");
      triggerBtn.classList.toggle("v42-hidden", !canTrigger);
      if (canTrigger) {
        triggerBtn.setAttribute("data-tell-proj", targetProj);
        triggerBtn.textContent = `↻ Run TELL (${targetProj} ${ver})`;
      }
    }

    try {
      const data = await App.api(`/api/doc/logs?${qsProj}`);
      const q = data.queue || {};
      const jobsAll = Array.isArray(q.jobs) ? q.jobs : [];
      const runsAll = Array.isArray(data.runs) ? data.runs : [];
      const activeJobs = jobsAll.filter((j) => j.status === "queued" || j.status === "running" || j.status === "failed" || j.status === "deferred");
      const runCount = Array.isArray(q.running) ? q.running.length : 0;
      const summary = `Doc Queue: ${runCount} running · ${q.queued_count || 0} queued · ${q.deferred_count || 0} deferred · ${q.failed_count || 0} failed`;
      const itemsHtml = activeJobs.slice(0, 6).map((j) => {
        const jid = j.id || j.job_id || "";
        const retry = (j.status === "failed" || j.status === "deferred")
          ? ` <button type="button" class="v42-pill" data-retry-job="${esc(jid)}">Retry</button>`
          : "";
        return `<span><code>${esc(j.project)}</code> ${esc(j.version || "")} (${esc(j.status)})${retry}</span>`;
      }).join("");
      const toggleTxt = showDocRuns ? "Hide kb-doc History" : `kb-doc History (${jobsAll.length} jobs · ${runsAll.length} runs)`;
      strip.innerHTML = `<strong>${esc(summary)}</strong><div class="v52-queue-items">${itemsHtml || "<span>Idle</span>"}<button type="button" id="v52-toggle-runs" class="v42-pill">${esc(toggleTxt)}</button></div>`;

      strip.querySelectorAll("[data-retry-job]").forEach((btn) => {
        btn.addEventListener("click", () => {
          btn.disabled = true;
          retryJob(btn.getAttribute("data-retry-job"));
        });
      });

      const toggleBtn = strip.querySelector("#v52-toggle-runs");
      if (toggleBtn && runsBox) {
        toggleBtn.addEventListener("click", () => {
          showDocRuns = !showDocRuns;
          runsBox.classList.toggle("v42-hidden", !showDocRuns);
          toggleBtn.textContent = showDocRuns ? "Hide kb-doc History" : `kb-doc History (${jobsAll.length} jobs · ${runsAll.length} runs)`;
        });
      }

      if (runsBox) {
        const jobsHtml = jobsAll.slice(0, 20).map((j) => {
          const jid = j.id || j.job_id || "";
          const retryable = j.status === "failed" || j.status === "deferred";
          const resMeta = j.result || {};
          const backendTxt = resMeta.backend_used ? ` · ${resMeta.backend_used}${resMeta.fallback_used ? " (fallback)" : ""}` : "";
          const durTxt = formatDuration(resMeta.duration_ms);
          const errHtml = j.last_error ? `<pre class="v42-log-err">${esc(j.last_error)}</pre>` : "";
          return `<div class="v42-log-card">
            <div class="v42-log-head">
              <div>
                <span class="v42-badge ${statusBadgeCls(j.status)}">${esc(String(j.status || "").toUpperCase())}</span>
                <strong>${esc(j.project || "")}</strong>
                <span class="v42-p-ver">${esc(j.version || "V0.0.0")}</span>
                <span class="v42-muted-sm">${esc(String(j.mode || "").toUpperCase())}${j.slug ? " · " + esc(j.slug) : ""} · ${esc(jid)}${esc(backendTxt)}${durTxt ? " · " + esc(durTxt) : ""}</span>
              </div>
              <div class="v42-board-controls">
                ${retryable ? `<button type="button" class="v42-pill cta" data-retry-job="${esc(jid)}">Retry Now</button>` : ""}
                <a class="v42-pill" href="/doc/${encodeURIComponent(j.project || "")}" target="_blank" rel="noopener">Docs ↗</a>
              </div>
            </div>
            ${renderAttempts(j.attempts)}
            ${errHtml}
          </div>`;
        }).join("") || '<div class="v42-muted-sm">No matching queue jobs.</div>';

        const runsHtml = runsAll.slice(0, 20).map((r) => {
          const durTxt = formatDuration(r.duration_ms);
          const backendTxt = r.backend_used ? ` · ${r.backend_used}${r.fallback_used ? " (fallback)" : ""}` : "";
          const errHtml = r.error ? `<pre class="v42-log-err">${esc(r.error)}</pre>` : "";
          return `<div class="v42-log-card">
            <div class="v42-log-head">
              <div>
                <span class="v42-badge ${statusBadgeCls(r.status)}">${esc(String(r.status || "").toUpperCase())}</span>
                <strong>${esc(r.project || "")}</strong>
                <span class="v42-p-ver">${esc(r.version || "V0.0.0")}</span>
                <span class="v42-muted-sm">${esc(String(r.mode || "").toUpperCase())}${r.section ? " · " + esc(r.section) : ""} · ${esc(r.run_id || "")}${esc(backendTxt)}${durTxt ? " · " + esc(durTxt) : ""}</span>
              </div>
              <span class="v42-muted-sm">${esc(r.created_at || "")}</span>
            </div>
            ${renderAttempts(r.attempts)}
            ${errHtml}
          </div>`;
        }).join("") || '<div class="v42-muted-sm">No recorded kb-doc runs yet.</div>';

        runsBox.innerHTML = `
          <div class="v52-doc-history-grid">
            <div class="v42-bento"><h3 class="v42-sec-title">kb-doc Queue Jobs (${jobsAll.length})</h3>${jobsHtml}</div>
            <div class="v42-bento"><h3 class="v42-sec-title">kb-doc Execution Runs (${runsAll.length})</h3>${runsHtml}</div>
          </div>`;
        runsBox.classList.toggle("v42-hidden", !showDocRuns);
        runsBox.querySelectorAll("[data-retry-job]").forEach((btn) => {
          btn.addEventListener("click", () => {
            btn.disabled = true;
            retryJob(btn.getAttribute("data-retry-job"));
          });
        });
      }
    } catch (_) {}
  }

  function connectStream() {
    if (sse) {
      try {
        sse.close();
      } catch (_) {}
      sse = null;
    }
    if (typeof EventSource === "undefined") return;
    sse = new EventSource(`/api/logs/stream?after_seq=${encodeURIComponent(String(latestSeq))}`);
    sse.onmessage = (ev) => {
      if (st.activeView && st.activeView !== "logs") {
        stopPoll();
        return;
      }
      try {
        const rec = JSON.parse(ev.data);
        if (!rec || !rec.ts) return;
        if (rec.seq && rec.seq > latestSeq) latestSeq = rec.seq;
        if (paused) {
          buffered.unshift(rec);
          updatePauseButton();
        } else {
          events.unshift(rec);
          if (events.length > 400) events.length = 400;
          renderRows();
        }
      } catch (_) {}
    };
  }

  async function fetchHistory() {
    try {
      const data = await App.api("/api/logs?limit=150");
      events = data.events || [];
      latestSeq = data.latest_seq || 0;
      renderRows();
    } catch (_) {}
  }

  async function renderLogsView(container) {
    const host = container || document.getElementById("v42-logs-view");
    if (!host) return;
    stopPoll();
    const initialProj = (st.activeProject && st.activeProject !== "all") ? st.activeProject : "";

    host.innerHTML = `
      <div class="v52-logs-wrap">
        <div class="v52-logs-head">
          <h1 class="v52-logs-title">Live Logs &amp; Queue</h1>
          <div class="v52-logs-controls">
            <button type="button" id="v42-logs-trigger-tell" class="v42-pill cta v42-hidden">↻ Run TELL</button>
            <button type="button" id="v52-btn-pause" class="v42-pill"><span class="v52-live-dot"></span>Live</button>
            <button type="button" id="v52-btn-digest" class="v42-pill">Copy LLM Digest</button>
            <button type="button" id="v52-btn-refresh" class="v42-pill">Refresh</button>
          </div>
        </div>
        <div id="v42-logs-msg" class="v42-status-msg"></div>
        <div id="v52-queue-strip" class="v52-queue-strip">Loading Doc Queue...</div>
        <div id="v52-doc-runs-box" class="v42-hidden"></div>
        <div class="v52-filter-bar">
          <select id="v52-f-level" class="v52-select" aria-label="Filter by level">
            <option value="">All Levels</option>
            <option value="error">error</option>
            <option value="warn">warn</option>
            <option value="info">info</option>
          </select>
          <select id="v52-f-source" class="v52-select" aria-label="Filter by source">
            <option value="">All Sources</option>
            <option value="mcp">mcp</option>
            <option value="hook">hook</option>
            <option value="doc">doc</option>
            <option value="viewer">viewer</option>
          </select>
          <input type="text" id="v52-f-proj" class="v52-select" placeholder="project..." value="${esc(initialProj)}" />
          <input type="search" id="v52-f-search" class="v52-search" placeholder="Filter event, ref, summary, error..." />
          <button type="button" id="v52-trace-chip" class="v42-pill v42-hidden"></button>
        </div>
        <div id="v52-log-list" class="v52-log-table"><div class="v52-empty">Loading logs...</div></div>
      </div>`;

    ["v52-f-level", "v52-f-source", "v52-f-proj", "v52-f-search"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) {
        el.addEventListener("input", () => {
          renderRows();
          if (id === "v52-f-proj") loadQueueAndRuns();
        });
      }
    });

    document.getElementById("v52-trace-chip").addEventListener("click", () => {
      activeTrace = "";
      renderRows();
    });

    document.getElementById("v52-btn-pause").addEventListener("click", () => {
      paused = !paused;
      if (!paused && buffered.length) {
        events = buffered.concat(events).slice(0, 400);
        buffered = [];
        renderRows();
      }
      updatePauseButton();
    });

    document.getElementById("v52-btn-digest").addEventListener("click", async () => {
      const btn = document.getElementById("v52-btn-digest");
      const f = currentFilters();
      const digest = events
        .filter((e) => matches(e, f))
        .slice(0, 60)
        .map((e) => JSON.stringify({
          ts: e.ts, level: e.level, source: e.source, event: e.event,
          ok: e.ok, ms: e.duration_ms, project: e.project || undefined,
          ref: e.ref || undefined, trace_id: e.trace_id || undefined,
          summary: e.summary, error: e.error || undefined,
        }))
        .join("\n");
      try {
        await navigator.clipboard.writeText(digest);
      } catch (_) {}
      btn.textContent = "Copied Digest";
      window.setTimeout(() => {
        btn.textContent = "Copy LLM Digest";
      }, 1400);
    });

    document.getElementById("v52-btn-refresh").addEventListener("click", () => {
      fetchHistory();
      loadQueueAndRuns();
    });

    const triggerBtn = document.getElementById("v42-logs-trigger-tell");
    if (triggerBtn) {
      triggerBtn.addEventListener("click", async () => {
        const targetProj = triggerBtn.getAttribute("data-tell-proj") || "";
        const msgEl = document.getElementById("v42-logs-msg");
        if (!targetProj) return;
        triggerBtn.disabled = true;
        try {
          await App.api("/api/doc/tell/refresh", {
            method: "POST",
            body: JSON.stringify({ project: targetProj }),
          });
          if (msgEl) {
            msgEl.className = "v42-status-msg";
            msgEl.textContent = `Queued TELL refresh for ${targetProj}.`;
          }
          await loadQueueAndRuns();
        } catch (err) {
          if (msgEl) {
            msgEl.className = "v42-status-msg err";
            msgEl.textContent = err.message;
          }
        } finally {
          triggerBtn.disabled = false;
        }
      });
    }

    await Promise.all([fetchHistory(), loadQueueAndRuns()]);
    connectStream();
    pollTimer = window.setInterval(() => {
      if (st.activeView && st.activeView !== "logs") {
        stopPoll();
        return;
      }
      loadQueueAndRuns();
    }, 4000);
  }

  App.renderLogsView = renderLogsView;
  App.stopLogsPoll = stopPoll;
  App.logsView = { mount: renderLogsView, render: renderLogsView, refresh: fetchHistory };
})(window);
