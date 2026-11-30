/* KanbanBoard v5.0.0 — Strict-CSP Project Identity Viewer (/identity/<project>) */
(function () {
  "use strict";

  function esc(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function safeColor(val) {
    const s = String(val || "").trim();
    if (/^#[0-9A-Fa-f]{3,8}$/.test(s)) return s;
    if (/^(?:rgba?|hsla?)\([0-9.,%\s/]+\)$/.test(s)) return s;
    return "#3B82F6";
  }

  function inlineMd(escaped) {
    return escaped
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/\*([^*]+)\*/g, "<em>$1</em>");
  }

  function renderMd(md) {
    if (!md) return "";
    const lines = String(md).replace(/\r\n/g, "\n").split("\n");
    const out = [];
    let inUl = false;
    let inOl = false;

    function closeLists() {
      if (inUl) { out.push("</ul>"); inUl = false; }
      if (inOl) { out.push("</ol>"); inOl = false; }
    }

    for (const raw of lines) {
      const line = raw.trimEnd();
      if (!line.trim()) {
        closeLists();
        continue;
      }
      const h3 = line.match(/^###\s+(.+)/);
      if (h3) { closeLists(); out.push(`<h3>${inlineMd(esc(h3[1]))}</h3>`); continue; }
      const h2 = line.match(/^##\s+(.+)/);
      if (h2) { closeLists(); out.push(`<h2>${inlineMd(esc(h2[1]))}</h2>`); continue; }
      const h1 = line.match(/^#\s+(.+)/);
      if (h1) { closeLists(); out.push(`<h1>${inlineMd(esc(h1[1]))}</h1>`); continue; }

      const bq = line.match(/^>\s*(.+)/);
      if (bq) { closeLists(); out.push(`<blockquote>${inlineMd(esc(bq[1]))}</blockquote>`); continue; }

      const ul = line.match(/^[-*]\s+(.+)/);
      if (ul) {
        if (inOl) { out.push("</ol>"); inOl = false; }
        if (!inUl) { out.push("<ul>"); inUl = true; }
        out.push(`<li>${inlineMd(esc(ul[1]))}</li>`);
        continue;
      }
      const ol = line.match(/^\d+\.\s+(.+)/);
      if (ol) {
        if (inUl) { out.push("</ul>"); inUl = false; }
        if (!inOl) { out.push("<ol>"); inOl = true; }
        out.push(`<li>${inlineMd(esc(ol[1]))}</li>`);
        continue;
      }
      closeLists();
      out.push(`<p>${inlineMd(esc(line))}</p>`);
    }
    closeLists();
    return out.join("\n");
  }

  function toast(msg) {
    const el = document.getElementById("v5-toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.remove("v5-hidden");
    window.setTimeout(() => el.classList.add("v5-hidden"), 1800);
  }

  function projectFromPath() {
    const m = window.location.pathname.match(/^\/identity\/([^/?#]+)/);
    return m ? decodeURIComponent(m[1]) : "";
  }

  function buildUiPane(project, ui) {
    const parts = [];
    parts.push(`
      <div class="v5-hero">
        <div>
          <div class="v5-kicker">Layer 3 · Visual Philosophy &amp; Living Specimen Sheet</div>
          <h1>${esc(project)} — UI</h1>
        </div>
        <span class="v5-chip">board/${esc(project)}/identity/ui/</span>
      </div>
    `);

    if (ui.ui_md) {
      parts.push(`
        <div class="v5-card">
          <div class="v5-card-head">
            <h2 class="v5-card-title">Visual Philosophy</h2>
            <span class="v5-chip">ui/UI.md</span>
          </div>
          <div class="v5-md">${renderMd(ui.ui_md)}</div>
        </div>
      `);
    }

    if (ui.colors && ui.colors.length) {
      const swatches = ui.colors.map((c) => {
        const fill = safeColor(c.value);
        return `
          <button type="button" class="v5-swatch" data-copy="${esc(c.value)}">
            <svg class="v5-swatch-svg" viewBox="0 0 120 46" preserveAspectRatio="none" aria-hidden="true">
              <rect width="120" height="46" fill="${esc(fill)}"></rect>
            </svg>
            <div class="v5-swatch-meta">
              <div>${esc(c.name)}</div>
              <div class="v5-swatch-val">${esc(c.token)} · ${esc(c.value)}</div>
            </div>
          </button>`;
      }).join("");
      parts.push(`
        <div class="v5-card">
          <div class="v5-card-head">
            <h2 class="v5-card-title">Color Schema (Click to copy)</h2>
            <span class="v5-chip">ui/colors.css</span>
          </div>
          <div class="v5-swatch-grid">${swatches}</div>
        </div>
      `);
    }

    if (ui.typography_css) {
      parts.push(`
        <div class="v5-card">
          <div class="v5-card-head">
            <h2 class="v5-card-title">Typography Tokens</h2>
            <span class="v5-chip">ui/typography.css</span>
          </div>
          <pre class="v5-tui">${esc(ui.typography_css)}</pre>
        </div>
      `);
    }

    if (ui.components && ui.components.length) {
      const cards = ui.components.map((comp) => {
        const body = comp.kind === "html"
          ? `<div class="v5-specimen-stage">${comp.content}</div>`
          : `<div class="v5-specimen-stage"><pre class="v5-tui">${esc(comp.content)}</pre></div>`;
        return `
          <div class="v5-card">
            <div class="v5-card-head">
              <h2 class="v5-card-title">${esc(comp.name)}</h2>
              <span class="v5-chip">${esc(comp.rel_path)}</span>
            </div>
            ${body}
          </div>`;
      }).join("");
      parts.push(`<div class="v5-grid-2">${cards}</div>`);
    }

    return parts.join("\n");
  }

  function renderIdentity(data) {
    const tabsEl = document.getElementById("v5-tabs");
    const mainEl = document.getElementById("v5-main");
    const crumbEl = document.getElementById("v5-crumb-proj");
    if (crumbEl) crumbEl.textContent = data.project || "project";

    if (!data.expressed) {
      tabsEl.innerHTML = "";
      mainEl.innerHTML = `
        <div class="v5-empty">
          <h2>No Project Identity Expressed Yet</h2>
          <p><code>board/${esc(data.project)}/identity/</code> is optional. KanbanBoard runs cleanly without it.</p>
          <p>When you're ready to give <strong>${esc(data.project)}</strong> its own character, invoke the <code>project-identity</code> skill with Boss to sculpt any combination of <code>SOUL.md</code>, <code>CRAFT.md</code>, <code>ui/</code>, and <code>voice/</code>.</p>
        </div>`;
      return;
    }

    const tabs = [];
    const panes = [];

    if (data.soul_md) {
      tabs.push({ id: "soul", label: "SOUL" });
      panes.push(`
        <section class="v5-pane" data-pane="soul">
          <div class="v5-hero">
            <div><div class="v5-kicker">Layer 1 · Character &amp; Conviction</div><h1>${esc(data.project)} — SOUL</h1></div>
            <span class="v5-chip">board/${esc(data.project)}/identity/SOUL.md</span>
          </div>
          <div class="v5-card v5-md">${renderMd(data.soul_md)}</div>
        </section>`);
    }

    if (data.craft_md) {
      tabs.push({ id: "craft", label: "CRAFT" });
      panes.push(`
        <section class="v5-pane" data-pane="craft">
          <div class="v5-hero">
            <div><div class="v5-kicker">Layer 2 · The Maker's Hand</div><h1>${esc(data.project)} — CRAFT</h1></div>
            <span class="v5-chip">board/${esc(data.project)}/identity/CRAFT.md</span>
          </div>
          <div class="v5-card v5-md">${renderMd(data.craft_md)}</div>
        </section>`);
    }

    if (data.ui) {
      tabs.push({ id: "ui", label: "UI" });
      panes.push(`<section class="v5-pane" data-pane="ui">${buildUiPane(data.project, data.ui)}</section>`);
    }

    if (data.voice) {
      tabs.push({ id: "voice", label: "Voice" });
      const glos = data.voice.glossary_md
        ? `<div class="v5-card"><div class="v5-card-head"><h2 class="v5-card-title">Shared Vocabulary</h2><span class="v5-chip">voice/glossary.md</span></div><div class="v5-md">${renderMd(data.voice.glossary_md)}</div></div>`
        : "";
      panes.push(`
        <section class="v5-pane" data-pane="voice">
          <div class="v5-hero">
            <div><div class="v5-kicker">Layer 4 · Voice &amp; Register</div><h1>${esc(data.project)} — Voice</h1></div>
            <span class="v5-chip">board/${esc(data.project)}/identity/voice/</span>
          </div>
          <div class="v5-card v5-md">${renderMd(data.voice.voice_md || "")}</div>
          ${glos}
        </section>`);
    }

    for (const cl of (data.custom_layers || [])) {
      const cid = "custom-" + cl.name;
      tabs.push({ id: cid, label: cl.name });
      const cards = (cl.files || []).map((f) => `
        <div class="v5-card">
          <div class="v5-card-head"><h2 class="v5-card-title">${esc(f.rel_path)}</h2><span class="v5-chip">${esc(f.rel_path)}</span></div>
          <div class="v5-md">${renderMd(f.content)}</div>
        </div>`).join("");
      panes.push(`
        <section class="v5-pane" data-pane="${esc(cid)}">
          <div class="v5-hero">
            <div><div class="v5-kicker">Custom Identity Layer</div><h1>${esc(data.project)} — ${esc(cl.name)}</h1></div>
            <span class="v5-chip">board/${esc(data.project)}/identity/${esc(cl.name)}/</span>
          </div>
          ${cards}
        </section>`);
    }

    tabsEl.innerHTML = tabs.map((t, idx) =>
      `<button type="button" class="v5-tab${idx === 0 ? " active" : ""}" data-tab="${esc(t.id)}">${esc(t.label)}</button>`
    ).join("");
    mainEl.innerHTML = panes.join("\n");

    const paneEls = Array.from(mainEl.querySelectorAll(".v5-pane"));
    paneEls.forEach((p, idx) => p.classList.toggle("v5-hidden", idx !== 0));

    tabsEl.querySelectorAll(".v5-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.getAttribute("data-tab");
        tabsEl.querySelectorAll(".v5-tab").forEach((b) => b.classList.toggle("active", b === btn));
        paneEls.forEach((p) => p.classList.toggle("v5-hidden", p.getAttribute("data-pane") !== target));
      });
    });

    mainEl.querySelectorAll(".v5-swatch").forEach((sw) => {
      sw.addEventListener("click", async () => {
        const val = sw.getAttribute("data-copy") || "";
        try { await navigator.clipboard.writeText(val); } catch (_) {}
        toast("Copied " + val);
      });
    });
  }

  async function init() {
    const r = document.documentElement;
    try {
      const savedTheme = window.localStorage && window.localStorage.getItem("kb-theme");
      if (savedTheme === "light" || savedTheme === "dark") {
        r.setAttribute("data-theme", savedTheme);
      }
    } catch (_) {}

    const themeBtn = document.getElementById("v5-btn-theme");
    if (themeBtn) {
      themeBtn.addEventListener("click", () => {
        const next = r.getAttribute("data-theme") === "dark" ? "light" : "dark";
        r.setAttribute("data-theme", next);
        try {
          if (window.localStorage) window.localStorage.setItem("kb-theme", next);
        } catch (_) {}
      });
    }

    const project = projectFromPath();
    if (!project) {
      document.getElementById("v5-main").innerHTML = `<div class="v5-empty"><h2>Missing Project Slug</h2><p>Open <code>/identity/&lt;project&gt;</code> from the KanbanBoard header.</p></div>`;
      return;
    }

    try {
      const res = await fetch(`/api/identity?project=${encodeURIComponent(project)}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      renderIdentity(data);
    } catch (err) {
      document.getElementById("v5-main").innerHTML = `<div class="v5-empty"><h2>Unable to Load Identity</h2><p>${esc(err.message)}</p></div>`;
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
