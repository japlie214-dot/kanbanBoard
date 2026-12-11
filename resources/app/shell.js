/* resources/app/shell.js — Strict-CSP v5.0.0 Layout Mount, 2-Strip Chrome, Control Reparenting & Router */
(function (global) {
  "use strict";

  const App = global.KBApp;
  const st = App.state;

  function syncTopbar() {
    const titleEl = document.getElementById("v42-board-title");
    const verBtn = document.getElementById("v42-topbar-ver");
    const epicsBtn = document.getElementById("v42-epics-top-btn");
    const docsBtn = document.getElementById("v42-docs-top-btn");
    const idBtn = document.getElementById("v42-identity-top-btn");

    const p = st.projects.find((x) => x.slug === st.activeProject);
    const label = p ? p.name : (st.activeProject === "all" ? "All Projects" : st.activeProject);
    if (titleEl) titleEl.textContent = label;

    const docSlug = st.activeProject !== "all"
      ? st.activeProject
      : ((st.projects.find((x) => x.slug !== "all") || {}).slug || "");
    const docHref = docSlug ? `/doc/${encodeURIComponent(docSlug)}` : "#";
    const idHref = docSlug ? `/identity/${encodeURIComponent(docSlug)}` : "#";

    if (st.activeProject === "all") {
      if (verBtn) verBtn.classList.add("v42-hidden");
      if (epicsBtn) epicsBtn.classList.add("v42-hidden");
      if (docsBtn) docsBtn.classList.add("v42-hidden");
      if (idBtn) idBtn.classList.add("v42-hidden");
    } else {
      const ver = (st.versionCache[st.activeProject] && st.versionCache[st.activeProject].version) || "V0.0.0";
      if (verBtn) {
        verBtn.textContent = ver;
        verBtn.classList.toggle("muted", !ver || ver === "V0.0.0");
        verBtn.classList.remove("v42-hidden");
      }
      if (epicsBtn) epicsBtn.classList.remove("v42-hidden");
      if (docsBtn) {
        docsBtn.setAttribute("href", docHref);
        docsBtn.classList.remove("v42-hidden");
      }
      if (idBtn) {
        idBtn.setAttribute("href", idHref);
        idBtn.classList.remove("v42-hidden");
      }
    }
  }

  function selectProject(slug) {
    const target = slug || "all";
    st.activeProject = target;
    window.dispatchEvent(new CustomEvent("kb:select-project", {
      detail: { project: target === "all" ? "" : target },
    }));
    App.renderProjects();
    syncTopbar();
  }

  function switchView(viewName) {
    st.activeView = viewName;
    const ws = document.querySelector("main.workspace");
    const bTop = document.getElementById("v42-board-topbar");
    const fBar = document.getElementById("v42-filter-bar");
    const cView = document.getElementById("v42-cases-view");
    const lView = document.getElementById("v42-logs-view");
    const gView = document.getElementById("v42-config-view");
    const hlBar = document.getElementById("v42-highlight-bar");

    if (ws) ws.classList.toggle("v42-hidden", viewName !== "board");
    if (bTop) bTop.classList.toggle("v42-hidden", viewName !== "board");
    if (fBar) fBar.classList.toggle("v42-hidden", viewName !== "board");
    if (cView) cView.classList.toggle("v42-hidden", viewName !== "cases");
    if (lView) lView.classList.toggle("v42-hidden", viewName !== "logs");
    if (gView) gView.classList.toggle("v42-hidden", viewName !== "config");
    if (hlBar && viewName !== "board") hlBar.classList.add("v42-hidden");
    if (viewName !== "logs" && App.stopLogsPoll) App.stopLogsPoll();

    const navBoard = document.getElementById("v42-nav-board");
    const navCases = document.getElementById("v42-nav-cases");
    const navLogs = document.getElementById("v42-nav-logs");
    const navConfig = document.getElementById("v42-nav-config");
    if (navBoard) navBoard.classList.toggle("active", viewName === "board");
    if (navCases) navCases.classList.toggle("active", viewName === "cases");
    if (navLogs) navLogs.classList.toggle("active", viewName === "logs");
    if (navConfig) navConfig.classList.toggle("active", viewName === "config");

    App.renderProjects();
    if (viewName === "cases" && App.renderCasesView) App.renderCasesView();
    if (viewName === "logs" && App.renderLogsView) App.renderLogsView();
    if (viewName === "config" && App.renderConfigView) App.renderConfigView();
  }

  function openTicketDetail(ref) {
    if (!ref) return;
    switchView("board");
    setTimeout(() => {
      window.dispatchEvent(new CustomEvent("kb:open-ticket", { detail: { ref } }));
    }, 30);
  }

  function mountShell() {
    if (document.getElementById("v42-sidebar")) return;
    const ws = document.querySelector("main.workspace");
    if (!ws) return;

    const sidebar = document.createElement("aside");
    sidebar.id = "v42-sidebar";
    sidebar.className = "v42-sidebar";
    sidebar.innerHTML = `
      <div class="v42-sb-head">
        <img src="/assets/logo.svg" alt="KanbanBoard" class="v52-brand-logo" width="28" height="28" />
        <span class="v42-brand-name v42-hide-mini">KanbanBoard</span>
        <button type="button" id="v42-collapse-btn" class="v42-collapse-btn" title="Collapse / expand sidebar" aria-label="Collapse or expand sidebar">⇄</button>
      </div>
      <nav class="v42-sb-menu" aria-label="Workspace navigation">
        <div class="v42-nav-row">
          <button type="button" id="v42-nav-board" class="v42-nav-btn active"><span>◫</span><span class="v42-hide-mini">Board</span></button>
          <button type="button" id="v42-tree-toggle" class="v42-tree-toggle v42-hide-mini" title="Expand / collapse project list">▾</button>
        </div>
        <div id="v42-proj-scroll" class="v42-proj-scroll"><div id="v42-proj-tree" class="v42-proj-tree"></div></div>
        <div class="v42-divider"></div>
        <button type="button" id="v42-nav-cases" class="v42-nav-btn"><span>⚑</span><span class="v42-hide-mini">Cases</span></button>
        <button type="button" id="v42-nav-logs" class="v42-nav-btn"><span>≡</span><span class="v42-hide-mini">Logs</span></button>
        <button type="button" id="v42-nav-config" class="v42-nav-btn"><span>⚙</span><span class="v42-hide-mini">Config</span></button>
      </nav>
      <div class="v42-sb-foot">
        <span class="v42-hide-mini">v5.5.7</span>
        <button type="button" id="v42-btn-theme" class="v42-theme-pill" title="Toggle theme (t)"><span>◐</span><span class="v42-hide-mini">Theme</span></button>
      </div>`;

    const mainWrap = document.createElement("div");
    mainWrap.className = "v42-main";

    const bTop = document.createElement("div");
    bTop.id = "v42-board-topbar";
    bTop.className = "v42-board-topbar";
    bTop.innerHTML = `
      <div class="v42-top-left">
        <span id="v42-board-title" class="v42-board-title">All Projects</span>
        <button type="button" id="v42-topbar-ver" class="v42-ver-trigger v42-hidden"></button>
      <button type="button" id="v42-epics-top-btn" class="v42-pill v42-hidden">Epics ▾</button>
        <a id="v42-docs-top-btn" class="v42-pill v42-hidden" href="#" target="_blank" rel="noopener">Docs ↗</a>
        <a id="v42-identity-top-btn" class="v42-pill v42-hidden" href="#" target="_blank" rel="noopener">Identity ↗</a>
      </div>
      <div id="v42-top-right" class="v42-top-right"></div>`;

    const fBar = document.createElement("div");
    fBar.id = "v42-filter-bar";
    fBar.className = "v42-filter-bar";
    fBar.innerHTML = `
      <div id="v42-filter-controls" class="v42-filter-controls"></div>
      <button type="button" id="v42-filter-reset" class="v42-pill v42-hidden">Clear filters</button>`;

    const hlBar = document.createElement("div");
    hlBar.id = "v42-highlight-bar";
    hlBar.className = "v42-highlight-bar v42-hidden";
    hlBar.innerHTML = `<span id="v42-highlight-label"></span><button type="button" id="v42-highlight-clear" class="v42-pill">Clear Highlight</button>`;

    const casesView = document.createElement("section");
    casesView.id = "v42-cases-view";
    casesView.className = "v42-full-page v42-hidden";

    const logsView = document.createElement("section");
    logsView.id = "v42-logs-view";
    logsView.className = "v42-full-page v42-hidden";

    const configView = document.createElement("section");
    configView.id = "v42-config-view";
    configView.className = "v42-full-page v42-hidden";

    const verDrawer = document.createElement("aside");
    verDrawer.id = "v42-ver-drawer";
    verDrawer.className = "v42-drawer v42-hidden";

    const hoverCard = document.createElement("div");
    hoverCard.id = "v42-hover-card";
    hoverCard.className = "v42-hover-card v42-hidden";

    // Preserve all existing board.js filter inputs, toggles, leases popover, live pill & buttons
    // Leave #btn-theme inside hidden origTopbar so board.js + hotkey 't' continue working without duplicate UI button
    const filterHost = fBar.querySelector("#v42-filter-controls");
    const statusHost = bTop.querySelector("#v42-top-right");
    const origTopbar = document.querySelector("body > header.topbar");
    if (origTopbar && filterHost && statusHost) {
      ["#f-q", "#f-epic"].forEach((sel) => {
        const el = origTopbar.querySelector(sel);
        if (el) filterHost.appendChild(el);
      });
      origTopbar.querySelectorAll("label.toggle-chip").forEach((el) => filterHost.appendChild(el));
      [".leases-wrap", "#f-count", "#conn-pill", "#btn-refresh"].forEach((sel) => {
        const el = origTopbar.querySelector(sel);
        if (el) statusHost.appendChild(el);
      });
    }

    const parent = ws.parentNode;
    parent.insertBefore(sidebar, ws);
    parent.insertBefore(mainWrap, ws);
    mainWrap.appendChild(bTop);
    mainWrap.appendChild(fBar);
    mainWrap.appendChild(hlBar);
    mainWrap.appendChild(ws);
    mainWrap.appendChild(casesView);
    mainWrap.appendChild(logsView);
    mainWrap.appendChild(configView);
    document.body.appendChild(verDrawer);
    document.body.appendChild(hoverCard);
    document.body.classList.add("v42-mounted");

    if (global.localStorage && global.localStorage.getItem("v42_sb_collapsed") === "1") {
      sidebar.classList.add("collapsed");
    }

    sidebar.querySelector("#v42-collapse-btn").addEventListener("click", () => {
      const next = sidebar.classList.toggle("collapsed");
      if (global.localStorage) global.localStorage.setItem("v42_sb_collapsed", next ? "1" : "0");
      App.hideHoverCard();
    });
    sidebar.querySelector("#v42-tree-toggle").addEventListener("click", () => {
      const sc = sidebar.querySelector("#v42-proj-scroll");
      const btn = sidebar.querySelector("#v42-tree-toggle");
      const compact = sc.classList.toggle("compact");
      btn.textContent = compact ? "▸" : "▾";
    });
    sidebar.querySelector("#v42-nav-board").addEventListener("click", () => switchView("board"));
    sidebar.querySelector("#v42-nav-cases").addEventListener("click", () => switchView("cases"));
    sidebar.querySelector("#v42-nav-logs").addEventListener("click", () => switchView("logs"));
    sidebar.querySelector("#v42-nav-config").addEventListener("click", () => switchView("config"));
    sidebar.querySelector("#v42-btn-theme").addEventListener("click", () => {
      const origThemeBtn = document.getElementById("btn-theme");
      if (origThemeBtn) origThemeBtn.click();
    });

    [
      ["#v42-collapse-btn", "Expand sidebar"],
      ["#v42-nav-board", "Board"],
      ["#v42-nav-cases", "Cases"],
      ["#v42-nav-logs", "Logs"],
      ["#v42-nav-config", "Config"],
      ["#v42-btn-theme", "Toggle theme (t)"],
    ].forEach(([sel, tip]) => {
      const el = sidebar.querySelector(sel);
      if (!el) return;
      const showTip = () => App.showHoverCard(el, `<strong>${App.esc(tip)}</strong>`);
      el.addEventListener("mouseenter", showTip);
      el.addEventListener("focus", showTip);
      el.addEventListener("mouseleave", App.hideHoverCard);
      el.addEventListener("blur", App.hideHoverCard);
    });
    sidebar.querySelectorAll(".v42-sb-menu, .v42-proj-scroll").forEach((sc) => {
      sc.addEventListener("scroll", App.hideHoverCard, { passive: true });
    });

    const fq = document.getElementById("f-q");
    const fe = document.getElementById("f-epic");
    const resetBtn = fBar.querySelector("#v42-filter-reset");
    function syncResetBtn() {
      if (!resetBtn) return;
      const active = Boolean((fq && fq.value.trim()) || (fe && fe.value));
      resetBtn.classList.toggle("v42-hidden", !active);
    }
    if (fq) fq.addEventListener("input", syncResetBtn);
    if (fe) fe.addEventListener("change", syncResetBtn);
    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        if (fq) { fq.value = ""; fq.dispatchEvent(new Event("input")); }
        if (fe) { fe.value = ""; fe.dispatchEvent(new Event("change")); }
        syncResetBtn();
      });
    }

    bTop.querySelector("#v42-topbar-ver").addEventListener("click", () => {
      if (st.activeProject !== "all") App.openVersionDrawer(st.activeProject);
    });
    hlBar.querySelector("#v42-highlight-clear").addEventListener("click", () => App.clearBoardHighlight());

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !verDrawer.classList.contains("v42-hidden")) {
        verDrawer.classList.add("v42-hidden");
      }
    });
    let wipTimer = null;
    async function syncDocWipStatus() {
      try {
        const q = await App.api("/api/doc/status");
        const running = Array.isArray(q.running) ? q.running : [];
        const queued = (Array.isArray(q.jobs) ? q.jobs : []).filter((j) => j.status === "queued");
        const activeAll = running.concat(queued);
        const navLogs = document.getElementById("v42-nav-logs");
        if (navLogs) {
          navLogs.classList.toggle("v42-nav-wip", activeAll.length > 0);
          let pill = navLogs.querySelector(".v42-nav-wip-pill");
          if (activeAll.length > 0) {
            if (!pill) {
              pill = document.createElement("span");
              pill.className = "v42-nav-wip-pill v42-hide-mini";
              navLogs.appendChild(pill);
            }
            pill.textContent = `${activeAll.length} WIP`;
          } else if (pill) {
            pill.remove();
          }
        }
        const docsBtn = document.getElementById("v42-docs-top-btn");
        if (docsBtn) {
          const projBusy = st.activeProject !== "all" && activeAll.some((j) => j.project === st.activeProject);
          docsBtn.classList.toggle("v42-docs-wip", projBusy);
          docsBtn.textContent = projBusy ? "Docs · WIP ↗" : "Docs ↗";
        }
        if (activeAll.length > 0 && !wipTimer) {
          wipTimer = setInterval(syncDocWipStatus, 3000);
        } else if (activeAll.length === 0 && wipTimer) {
          clearInterval(wipTimer);
          wipTimer = null;
        }
      } catch (_) {}
    }

    window.addEventListener("kb:board-refreshed", () => {
      App.loadProjects();
      syncResetBtn();
      syncDocWipStatus();
    });
    window.addEventListener("kb:select-project", () => {
      syncDocWipStatus();
    });
    App.loadProjects().then(() => {
      syncDocWipStatus();
      try {
        const sp = new URLSearchParams(window.location.search || "");
        const hash = (window.location.hash || "").replace(/^#/, "").toLowerCase();
        const viewArg = (sp.get("view") || hash || "").toLowerCase();
        const projArg = sp.get("project");
        if (projArg) {
          st.logsFilter = Object.assign(st.logsFilter || { status: "all", mode: "all", autoRefresh: true }, { project: projArg });
        }
        if (viewArg === "logs" || viewArg === "cases" || viewArg === "config") {
          switchView(viewArg);
        }
      } catch (_) {}
    });
  }

  App.syncTopbar = syncTopbar;
  App.selectProject = selectProject;
  App.switchView = switchView;
  App.openTicketDetail = openTicketDetail;

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mountShell);
  } else {
    mountShell();
  }
})(window);
