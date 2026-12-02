// tintColumns(table, on, first): a column whose flag is on gets "coltint" on every cell, header to the last row - flags in
// the order of the columns from the visual column "first" on (default 2: after Line / Description). Cells spanning several
// columns (section titles) are left alone. Display only (Schedule E, Schedule C - Lady, 2026-11-25).
window.tintColumns = function (table, on, first = 2) {
  table.querySelectorAll('tr').forEach(tr => {
    let vis = 0;
    [...tr.cells].forEach(td => {
      const i = vis - first;
      if (td.colSpan === 1 && i >= 0 && i < on.length) td.classList.toggle('coltint', !!on[i]);
      vis += td.colSpan;
    });
  });
};

// Buttons inside the boxes (Calculate, Add P&L, Clear Amounts, Export Template ...): all the same width on a page = the width of the
// longest label. Small buttons (Browse…, ✕, banner buttons), + and tabs keep their own size. Re-run when a box draws new buttons.
(function () {
  const SEL = '.card .cardbody :is(button, a.btn):not(.small):not(.plus):not(.tabbtn):not(.fvreset)';
  const cv = document.createElement('canvas').getContext('2d');
  let busy = false;
  function size() {
    if (busy) return;
    busy = true;
    const bs = [...document.querySelectorAll(SEL)];
    let w = 0;
    bs.forEach(b => {                                      // measured from the text, so buttons in closed boxes count too
      const cs = getComputedStyle(b);
      cv.font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
      const pad = parseFloat(cs.paddingLeft) + parseFloat(cs.paddingRight) + parseFloat(cs.borderLeftWidth) + parseFloat(cs.borderRightWidth);
      w = Math.max(w, Math.ceil(cv.measureText(b.textContent.trim()).width + pad + 2));
    });
    bs.forEach(b => { if (b.style.width !== w + 'px') b.style.width = w + 'px'; });
    busy = false;
  }
  let t;
  new MutationObserver(() => { clearTimeout(t); t = setTimeout(size, 30); }).observe(document.body, {childList: true, subtree: true});
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', size); else size();
})();
