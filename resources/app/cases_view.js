/* resources/app/cases_view.js — Full-page Cases Inbox & Boss Reply Workspace */
(function (global) {
  "use strict";

  const App = global.KBApp;
  const st = App.state;

  async function renderCasesView() {
    const host = document.getElementById("v42-cases-view");
    if (!host) return;
    host.innerHTML = `<div class="v42-page-head">
      <div><h1>Cases</h1><div class="v42-muted-sm">Review discovery notes, QA audit flags, linked tickets, and reply directly as Boss.</div></div>
      <button type="button" id="v42-cases-refresh" class="v42-pill">↻ Refresh</button>
    </div><div id="v42-cases-body" class="v42-bento">Loading cases...</div>`;

    const refBtn = host.querySelector("#v42-cases-refresh");
    if (refBtn) refBtn.addEventListener("click", renderCasesView);

    try {
      const data = await App.api("/api/cases");
      const cases = data.items || data.cases || [];
      const wrap = host.querySelector("#v42-cases-body");
      if (!cases.length) {
        wrap.textContent = "No cases filed yet.";
        return;
      }
      if (!st.activeCaseId || !cases.some((x) => x.id === st.activeCaseId)) {
        st.activeCaseId = cases[0].id;
      }

      wrap.className = "v42-cases-split";
      wrap.innerHTML = `<div class="v42-bento" id="v42-case-list"></div><div class="v42-bento" id="v42-case-detail">Select a case...</div>`;

      const listEl = wrap.querySelector("#v42-case-list");
      listEl.innerHTML = cases.map((c) => {
        const stLabel = c.status || (c.archived ? "archived" : "open");
        return `
        <button type="button" class="v42-case-row ${c.id === st.activeCaseId ? "active" : ""}" data-case-id="${App.esc(c.id)}">
          <div><strong>${App.esc(c.id)}</strong> · ${App.esc(c.kind || "discovery")} · ${App.esc(stLabel)}</div>
          <div>${App.esc(c.title || "")}</div>
          <div class="v42-muted-sm">${App.esc(c.author || "")} · ${App.esc((c.updated_at || "").slice(0, 10))}</div>
        </button>`;
      }).join("");

      async function loadDetail(cid) {
        st.activeCaseId = cid;
        listEl.querySelectorAll(".v42-case-row").forEach((r) => {
          r.classList.toggle("active", r.getAttribute("data-case-id") === cid);
        });
        const detEl = wrap.querySelector("#v42-case-detail");
        detEl.textContent = `Loading ${cid}...`;
        try {
          const c = await App.api(`/api/case?id=${encodeURIComponent(cid)}`);
          const detStatus = c.status || (c.archived ? "archived" : "open");
          const linked = Array.isArray(c.linked_tickets) ? c.linked_tickets : [];
          const refsHtml = linked.map((item) => {
            const ref = typeof item === "string" ? item : (item.ref || "");
            const deleted = typeof item === "object" && (item.deleted || item.tombstone);
            if (deleted) {
              return `<span class="v42-tombstone">${App.esc(ref)} [DELETED]</span>`;
            }
            const statusSuffix = typeof item === "object" && item.status ? ` (${item.status})` : "";
            return `<button type="button" class="v42-ticket-chip" data-open-ticket="${App.esc(ref)}">${App.esc(ref + statusSuffix)}</button>`;
          }).join("");

          const attachHtml = (c.attachments || []).map((a) =>
            `<span class="v42-p-ver">${App.esc(typeof a === "string" ? a : (a.name || a.path || "attachment"))}</span>`
          ).join(" ");

          const replies = Array.isArray(c.replies) ? c.replies : [];
          const repliesHtml = replies.map((r) => `
            <div class="v42-reply-row">
              <strong>${App.esc(r.author || "Boss")}</strong>
              <span class="v42-muted-sm">${App.esc(r.created_at || "")}</span>
              <div class="v42-case-body">${App.esc(r.body || "")}</div>
            </div>`).join("");

          detEl.innerHTML = `
            <div class="v42-drawer-head">
              <h2>${App.esc(c.id)} — ${App.esc(c.title || "")}</h2>
              <span class="v42-p-ver">${App.esc(c.kind || "discovery")} · ${App.esc(detStatus)}</span>
            </div>
            <div class="v42-muted-sm">By ${App.esc(c.author || "unknown")} · Updated ${App.esc(c.updated_at || "")}</div>
            ${refsHtml ? `<div class="v42-chip-wrap">${refsHtml}</div>` : ""}
            ${attachHtml ? `<div class="v42-chip-wrap">${attachHtml}</div>` : ""}
            <div class="v42-case-body">${App.esc(c.body || "")}</div>
            ${repliesHtml ? `<div><h3 class="v42-sec-title">Replies (${replies.length})</h3>${repliesHtml}</div>` : ""}
            <div class="v42-field">
              <label><span>Reply as Boss</span></label>
              <textarea id="v42-case-reply-txt" rows="3" placeholder="Post follow-up comment or guidance..."></textarea>
            </div>
            <button type="button" id="v42-case-reply-btn" class="v42-pill cta">Send Reply</button>
            <div id="v42-case-reply-msg" class="v42-status-msg"></div>`;

          detEl.querySelectorAll("[data-open-ticket]").forEach((btn) => {
            btn.addEventListener("click", () => App.openTicketDetail(btn.getAttribute("data-open-ticket")));
          });
          detEl.querySelector("#v42-case-reply-btn").addEventListener("click", async () => {
            const txt = detEl.querySelector("#v42-case-reply-txt").value.trim();
            const msg = detEl.querySelector("#v42-case-reply-msg");
            if (!txt) {
              msg.className = "v42-status-msg err";
              msg.textContent = "Reply cannot be empty.";
              return;
            }
            try {
              await App.api("/api/case/reply", {
                method: "POST",
                body: JSON.stringify({ id: c.id, author: "Boss", body: txt }),
              });
              loadDetail(c.id);
            } catch (err) {
              msg.className = "v42-status-msg err";
              msg.textContent = err.message;
            }
          });
        } catch (err) {
          detEl.innerHTML = `<div class="v42-status-msg err">${App.esc(err.message)}</div>`;
        }
      }

      listEl.querySelectorAll(".v42-case-row").forEach((r) => {
        r.addEventListener("click", () => loadDetail(r.getAttribute("data-case-id")));
      });
      loadDetail(st.activeCaseId);
    } catch (err) {
      host.innerHTML = `<div class="v42-status-msg err">${App.esc(err.message)}</div>`;
    }
  }

  App.renderCasesView = renderCasesView;
})(window);
