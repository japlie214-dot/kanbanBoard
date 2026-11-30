/* resources/app/highlight.js — Board ticket highlight glow controller (survives SSE re-renders) */
(function (global) {
  "use strict";

  const App = global.KBApp;
  const st = App.state;

  function applyHighlightClasses() {
    if (!st.highlightedRefs.size) return;
    document.body.classList.add("v42-highlighting");
    let firstEl = null;
    document.querySelectorAll("#board-canvas [data-ref]").forEach((el) => {
      const ref = el.getAttribute("data-ref") || "";
      const matched = st.highlightedRefs.has(ref);
      el.classList.toggle("v42-glow-card", matched);
      if (matched && !firstEl) firstEl = el;
    });
    return firstEl;
  }

  function clearBoardHighlight() {
    st.highlightedRefs.clear();
    st.highlightLabel = "";
    document.body.classList.remove("v42-highlighting");
    document.querySelectorAll(".v42-glow-card").forEach((el) => el.classList.remove("v42-glow-card"));
    const bar = document.getElementById("v42-highlight-bar");
    if (bar) bar.classList.add("v42-hidden");
  }

  function highlightTicketsOnBoard(refs, label, projectSlug) {
    const refList = (refs || []).filter(Boolean);
    if (!refList.length) return;
    if (projectSlug) {
      App.selectProject(projectSlug);
    }
    App.switchView("board");
    const hideDone = document.getElementById("f-hidedone");
    if (hideDone && hideDone.checked) {
      hideDone.checked = false;
      hideDone.dispatchEvent(new Event("change"));
    }
    st.highlightedRefs = new Set(refList);
    st.highlightLabel = label || "Tickets";

    const firstEl = applyHighlightClasses();
    if (firstEl) firstEl.scrollIntoView({ behavior: "smooth", block: "center", inline: "center" });

    const bar = document.getElementById("v42-highlight-bar");
    const lbl = document.getElementById("v42-highlight-label");
    if (bar && lbl) {
      lbl.textContent = `Highlighting ${st.highlightLabel} (${refList.length} attached ticket${refList.length === 1 ? "" : "s"})`;
      bar.classList.remove("v42-hidden");
    }
  }

  window.addEventListener("kb:board-rendered", () => {
    if (st.highlightedRefs.size) applyHighlightClasses();
  });

  App.highlightTicketsOnBoard = highlightTicketsOnBoard;
  App.clearBoardHighlight = clearBoardHighlight;
})(window);
