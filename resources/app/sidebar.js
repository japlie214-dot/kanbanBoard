/* resources/app/sidebar.js — Atlassian-style collapsible left rail & nested project switcher */
(function (global) {
  "use strict";

  const App = global.KBApp;
  const st = App.state;

  function renderProjects() {
    const host = document.getElementById("v42-proj-tree");
    const sb = document.getElementById("v42-sidebar");
    const hc = document.getElementById("v42-hover-card");
    if (!host) return;

    host.innerHTML = st.projects.map((p) => {
      const ver = p.slug !== "all" ? ((st.versionCache[p.slug] && st.versionCache[p.slug].version) || "V0.0.0") : null;
      const toneCls = p.tone >= 0 ? `v42-tone-${p.tone}` : "";
      const activeCls = st.activeView === "board" && p.slug === st.activeProject ? "active" : "";
      return `<div class="v42-proj-row ${activeCls}" data-proj="${App.esc(p.slug)}" role="button" tabindex="0">
        <span class="v42-mono-badge ${toneCls}">${App.esc(App.abbrFor(p.slug))}</span>
        <span class="v42-p-name v42-hide-mini">${App.esc(p.name)}</span>
        ${ver ? `<button type="button" class="v42-p-ver v42-hide-mini" data-ver-proj="${App.esc(p.slug)}">${App.esc(ver)}</button>` : ""}
        <span class="v42-p-cnt v42-hide-mini">${p.count}</span>
      </div>`;
    }).join("");

    host.querySelectorAll(".v42-proj-row").forEach((row) => {
      const slug = row.getAttribute("data-proj");
      const p = st.projects.find((x) => x.slug === slug);
      row.addEventListener("click", (e) => {
        const vb = e.target.closest("[data-ver-proj]");
        if (vb) {
          e.stopPropagation();
          App.openVersionDrawer(vb.getAttribute("data-ver-proj"));
          return;
        }
        App.selectProject(slug);
        App.switchView("board");
      });
      row.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          row.click();
        }
      });
      row.addEventListener("mouseenter", () => {
        if (!sb || !sb.classList.contains("collapsed") || !p || !hc) return;
        const ver = slug !== "all" && st.versionCache[slug] ? st.versionCache[slug].version + " · " : "";
        hc.innerHTML = `<strong>${App.esc(p.name)}</strong><div>${App.esc(ver)}${p.count} tickets</div>`;
        hc.classList.remove("v42-hidden");
      });
      row.addEventListener("mouseleave", () => {
        if (hc) hc.classList.add("v42-hidden");
      });
    });
  }

  async function loadProjects() {
    try {
      const data = await App.api("/api/board?summary=1");
      const counts = {};
      (data.tickets || []).forEach((t) => {
        if (t.project) counts[t.project] = (counts[t.project] || 0) + 1;
      });
      let rawList = Array.isArray(data.projects) ? data.projects : [];
      if (!rawList.length) {
        rawList = Object.keys(counts).sort().map((slug) => ({ slug, name: slug, count: counts[slug] }));
      }
      const list = rawList.map((p, idx) => {
        const slug = typeof p === "string" ? p : (p.slug || p.name);
        const count = typeof p === "object" && p.count != null ? p.count : (counts[slug] || 0);
        return { slug, name: slug, count, tone: idx % 6 };
      });
      const total = data.total != null ? data.total : list.reduce((a, b) => a + b.count, 0);
      st.projects = [{ slug: "all", name: "All Projects", count: total, tone: -1 }].concat(list);

      await Promise.all(list.map(async (p) => {
        try {
          st.versionCache[p.slug] = await App.api(`/api/version/history?project=${encodeURIComponent(p.slug)}`);
        } catch (_) {}
      }));
      renderProjects();
      App.syncTopbar();
    } catch (_) {}
  }

  App.renderProjects = renderProjects;
  App.loadProjects = loadProjects;
})(window);
