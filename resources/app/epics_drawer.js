/* resources/app/epics_drawer.js — Strict-CSP v5.1.0 First-Class Epics Drawer */
(function (global) {
  "use strict";

  const App = global.KBApp || (global.KBApp = {});

  function esc(str) {
    return typeof App.esc === "function"
      ? App.esc(str)
      : String(str || "")
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;")
          .replace(/'/g, "&#39;");
  }

  function ensureDrawer() {
    let el = document.getElementById("v51-epics-drawer");
    if (el) return el;
    el = document.createElement("aside");
    el.id = "v51-epics-drawer";
    el.className = "v51-drawer v42-hidden";
    el.innerHTML = `
      <div class="v51-drawer-head">
        <h2 class="v51-drawer-title" id="v51-epics-title">Epics</h2>
        <button type="button" id="v51-epics-close" class="v42-pill">Close</button>
      </div>
      <div class="v51-drawer-body" id="v51-epics-body"></div>`;
    document.body.appendChild(el);
    document.getElementById("v51-epics-close").addEventListener("click", () => {
      el.classList.add("v42-hidden");
    });
    return el;
  }

  function renderEpicCard(project, ep) {
    const c = ep.counts || { total: 0, done: 0, build: 0, verify: 0, blocked: 0 };
    const badgeCls = ep.state === "completed" ? "v51-badge-done" : "v51-badge-active";
    const readyBadge = ep.complete_candidate
      ? ' <span class="v51-badge v51-badge-ready">READY TO CLOSE</span>'
      : "";
    const nextState = ep.state === "completed" ? "active" : "completed";
    const toggleLabel = ep.state === "completed" ? "Reopen Epic" : "Complete Epic";
    const bodyBlock = ep.body
      ? `<div class="v51-epic-md">${esc(ep.body)}</div>`
      : `<div class="v51-epic-summary">No body written in <code>epic.md</code> yet.</div>`;

    return `
      <div class="v51-epic-card" data-epic="${esc(ep.slug)}">
        <div class="v51-epic-top" data-toggle-detail="${esc(ep.slug)}">
          <span class="v51-epic-slug">${esc(ep.slug)}</span>
          <span>
            <span class="v51-badge ${badgeCls}">${esc(ep.state.toUpperCase())}</span>${readyBadge}
          </span>
        </div>
        <div class="v51-epic-summary">${esc(ep.summary || "No outcome summary")}</div>
        <div class="v51-prog-row">
          <progress class="v51-prog" value="${c.done}" max="${Math.max(c.total, 1)}"></progress>
          <span>${c.done}/${c.total} done</span>
        </div>
        <div class="v51-epic-detail v42-hidden" data-detail-for="${esc(ep.slug)}">
          ${bodyBlock}
          <div class="v51-epic-actions">
            <button type="button" class="v42-pill" data-hl-epic="${esc(ep.slug)}">✦ Highlight on Board</button>
            <button type="button" class="v42-pill" data-state-epic="${esc(ep.slug)}" data-next-state="${esc(nextState)}">${esc(toggleLabel)}</button>
          </div>
        </div>
      </div>`;
  }

  async function loadEpics(project) {
    const drawer = ensureDrawer();
    const titleEl = document.getElementById("v51-epics-title");
    const bodyEl = document.getElementById("v51-epics-body");
    if (titleEl) titleEl.textContent = `Epics — ${project}`;
    bodyEl.innerHTML = `<div class="v51-epic-summary">Loading epics for ${esc(project)}...</div>`;
    drawer.classList.remove("v42-hidden");

    try {
      const data = await App.api(`/api/epics?project=${encodeURIComponent(project)}`);
      const epics = data.epics || [];
      if (!epics.length) {
        bodyEl.innerHTML = `<div class="v51-epic-summary">No epics yet for <strong>${esc(project)}</strong>.</div>`;
        return;
      }

      const active = epics.filter((e) => e.state === "active");
      const completed = epics.filter((e) => e.state === "completed");
      const html = [];
      if (active.length) {
        html.push(`<div class="v51-group-label">Active (${active.length})</div>`);
        html.push(active.map((e) => renderEpicCard(project, e)).join(""));
      }
      if (completed.length) {
        html.push(`<div class="v51-group-label">Completed (${completed.length})</div>`);
        html.push(completed.map((e) => renderEpicCard(project, e)).join(""));
      }
      bodyEl.innerHTML = html.join("");

      const bySlug = {};
      epics.forEach((e) => { bySlug[e.slug] = e; });

      bodyEl.querySelectorAll("[data-toggle-detail]").forEach((hdr) => {
        hdr.addEventListener("click", () => {
          const slug = hdr.getAttribute("data-toggle-detail");
          const det = bodyEl.querySelector(`[data-detail-for="${CSS.escape(slug)}"]`);
          if (det) det.classList.toggle("v42-hidden");
        });
      });

      bodyEl.querySelectorAll("[data-hl-epic]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const slug = btn.getAttribute("data-hl-epic");
          const ep = bySlug[slug];
          if (!ep) return;
          drawer.classList.add("v42-hidden");
          if (typeof App.highlightTicketsOnBoard === "function") {
            App.highlightTicketsOnBoard(ep.ticket_refs || [], `Epic ${slug}`, project);
          }
        });
      });

      bodyEl.querySelectorAll("[data-state-epic]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const slug = btn.getAttribute("data-state-epic");
          const nextState = btn.getAttribute("data-next-state");
          btn.disabled = true;
          try {
            await App.api("/api/epic/state", {
              method: "POST",
              body: JSON.stringify({ project, epic: slug, state: nextState }),
            });
            await loadEpics(project);
          } catch (err) {
            btn.disabled = false;
            bodyEl.insertAdjacentHTML("afterbegin", `<div class="v51-epic-summary">State update failed: ${esc(err.message)}</div>`);
          }
        });
      });
    } catch (err) {
      bodyEl.innerHTML = `<div class="v51-epic-summary">Failed to load epics: ${esc(err.message)}</div>`;
    }
  }

  function bindTopbarButton() {
    document.addEventListener("click", (ev) => {
      const btn = ev.target && ev.target.closest ? ev.target.closest("#v42-epics-top-btn") : null;
      if (!btn) return;
      const st = App.state || {};
      if (st.activeProject && st.activeProject !== "all") {
        loadEpics(st.activeProject);
      }
    });
    document.addEventListener("keydown", (e) => {
      const drawer = document.getElementById("v51-epics-drawer");
      if (e.key === "Escape" && drawer && !drawer.classList.contains("v42-hidden")) {
        drawer.classList.add("v42-hidden");
      }
    });
  }

  App.epicsDrawer = { open: loadEpics };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bindTopbarButton);
  } else {
    bindTopbarButton();
  }
})(window);
