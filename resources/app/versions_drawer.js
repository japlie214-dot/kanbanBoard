/* resources/app/versions_drawer.js — Project-scoped Version Drawer, SemVer Guard, History & Highlight */
(function (global) {
  "use strict";

  const App = global.KBApp;
  const st = App.state;

  async function openVersionDrawer(projectSlug) {
    if (!projectSlug || projectSlug === "all") return;
    const drawer = document.getElementById("v42-ver-drawer");
    if (!drawer) return;
    drawer.classList.remove("v42-hidden");
    drawer.innerHTML = `<div class="v42-bento">Loading version history for ${App.esc(projectSlug)}...</div>`;

    try {
      const vh = await App.api(`/api/version/history?project=${encodeURIComponent(projectSlug)}`);
      st.versionCache[projectSlug] = vh;
      const pending = vh.pending_next || {
        ticket_count: 0,
        largest_cluster_size: 0,
        cluster_threshold: 5,
        total_threshold: 12,
      };
      const history = vh.history || [];
      if (!st.expandedRelease && history.length) st.expandedRelease = history[0].version;

      const histHtml = history.map((h) => {
        const open = st.expandedRelease === h.version;
        const chips = (h.tickets || []).map((t) =>
          `<button type="button" class="v42-ticket-chip" data-open-ticket="${App.esc(t)}">${App.esc(t)}</button>`
        ).join("");
        return `<div class="v42-rel-card ${open ? "open" : ""}" data-rel="${App.esc(h.version)}">
          <div><strong>${App.esc(h.version)}</strong> · ${App.esc((h.bumped_at || "").slice(0, 10))} · ${App.esc(h.bumped_by || "")}</div>
          <div class="v42-muted-sm">${App.esc(h.note || "No release note")}</div>
          ${open ? `
            <div class="v42-rel-expand">
              <div class="v42-muted-sm">${App.esc(h.previous_version || "V0.0.0")} → ${App.esc(h.version)} · ${(h.tickets || []).length} ticket(s)</div>
              <div class="v42-chip-wrap">${chips || "No tickets attached"}</div>
              ${(h.tickets || []).length ? `<button type="button" class="v42-pill" data-hl-rel="${App.esc(h.version)}">✦ Highlight Tickets on Board</button>` : ""}
            </div>` : ""}
        </div>`;
      }).join("") || '<p class="v42-muted-sm">No releases yet.</p>';

      drawer.innerHTML = `
        <div class="v42-drawer-head">
          <h2>${App.esc(projectSlug)} · ${App.esc(vh.version)}</h2>
          <button type="button" id="v42-close-vd" class="v42-tree-toggle" aria-label="Close version drawer">✕</button>
        </div>
        <div class="v42-bento">
          <div class="v42-summary-line">
            Pending (V_next): <strong>${pending.largest_cluster_size} / ${pending.cluster_threshold}</strong> cluster ·
            <strong>${pending.ticket_count} / ${pending.total_threshold}</strong> total
          </div>
          <div class="v42-field">
            <label><span>Bump to Version</span><span>Numbers only · strictly &gt; ${App.esc(vh.version)}</span></label>
            <div class="v42-ver-group">
              <span class="v42-ver-prefix">V</span>
              <input type="text" id="v42-bump-num" placeholder="e.g. 4.0.2 (MAJOR.MINOR.PATCH)" maxlength="16" />
            </div>
            <div id="v42-ver-hint" class="v42-status-msg"></div>
          </div>
          <div class="v42-field">
            <label><span>Release Note</span><span id="v42-note-cnt">0 / 160</span></label>
            <textarea id="v42-bump-note" rows="3" maxlength="160" placeholder="Summarize what shipped & why (1-2 sentences, max 160 chars)."></textarea>
          </div>
          <button type="button" id="v42-btn-do-bump" class="v42-pill cta">Bump Version &amp; Queue TELL</button>
        </div>
        <div>
          <h3 class="v42-sec-title">Release History (click to inspect)</h3>
          ${histHtml}
        </div>`;

      drawer.querySelector("#v42-close-vd").addEventListener("click", () => drawer.classList.add("v42-hidden"));
      const numEl = drawer.querySelector("#v42-bump-num");
      const hintEl = drawer.querySelector("#v42-ver-hint");
      numEl.addEventListener("input", () => {
        const clean = numEl.value.replace(/^[vV]/, "");
        if (clean !== numEl.value) numEl.value = clean;
        const curT = App.parseSemver(vh.version);
        const nxtT = App.parseSemver(clean);
        if (!clean) { hintEl.textContent = ""; return; }
        if (!nxtT) {
          hintEl.className = "v42-status-msg err";
          hintEl.textContent = "Use MAJOR.MINOR.PATCH (e.g. 4.0.2).";
        } else if (!App.gtSemver(nxtT, curT)) {
          hintEl.className = "v42-status-msg err";
          hintEl.textContent = `V${clean} must exceed ${vh.version}.`;
        } else {
          hintEl.className = "v42-status-msg";
          hintEl.textContent = `Valid: ${vh.version} → V${clean}`;
        }
      });
      drawer.querySelector("#v42-bump-note").addEventListener("input", (e) => {
        drawer.querySelector("#v42-note-cnt").textContent = `${e.target.value.length} / 160`;
      });
      drawer.querySelector("#v42-btn-do-bump").addEventListener("click", async () => {
        const num = numEl.value.trim();
        const note = drawer.querySelector("#v42-bump-note").value.trim();
        try {
          await App.api("/api/version/bump", {
            method: "POST",
            body: JSON.stringify({ project: projectSlug, version: "V" + num, bumped_by: "Boss", note }),
          });
          await App.loadProjects();
          openVersionDrawer(projectSlug);
        } catch (err) {
          hintEl.className = "v42-status-msg err";
          hintEl.textContent = err.message;
        }
      });

      drawer.querySelectorAll(".v42-rel-card").forEach((card) => {
        card.addEventListener("click", (e) => {
          const tk = e.target.closest("[data-open-ticket]");
          if (tk) {
            e.stopPropagation();
            drawer.classList.add("v42-hidden");
            App.openTicketDetail(tk.getAttribute("data-open-ticket"));
            return;
          }
          const hl = e.target.closest("[data-hl-rel]");
          if (hl) {
            e.stopPropagation();
            const rel = history.find((x) => x.version === hl.getAttribute("data-hl-rel"));
            drawer.classList.add("v42-hidden");
            if (rel) App.highlightTicketsOnBoard(rel.tickets, rel.version, projectSlug);
            return;
          }
          const v = card.getAttribute("data-rel");
          st.expandedRelease = st.expandedRelease === v ? null : v;
          openVersionDrawer(projectSlug);
        });
      });
    } catch (err) {
      drawer.innerHTML = `<div class="v42-status-msg err">${App.esc(err.message)}</div>`;
    }
  }

  App.openVersionDrawer = openVersionDrawer;
})(window);
