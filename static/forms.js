// Form tabs of the Document inventory: "Summary" (the inventory table) first, then W2 and one tab per form type, every form of that
// type side by side (one column per form), built from the form definition (core/formview.py DEFS) - 6 columns per tab, always
// (W2, W2_2 ...), the Total column = every form of that type. A form type the program can't read (1099-G, 1099-K, 5498) lists
// its documents only; under every table, the documents of that type with no column (not read, excluded). The value read stays as read; a correction is kept
// apart (FV.edits[form], saved to /formview/<form>) and goes to the income / deduction summary after a refresh.
// Ticks = marks "fv|<tab>|<row>".
// Needs: TOKEN, FV, MARKS (marks.js saves the row ticks).
(function () {
  const pick = document.getElementById('fvPick'), pane = document.getElementById('fvPane'), summ = document.getElementById('invSummary');
  if (!pick) return;
  const TABS = [{key: 'summary', label: 'Summary', form: 'summary', cols: []}].concat(FV.tabs);
  const E = FV.edits, extra = new Set();                     // extra = rows added with + (until a value is typed)
  const MAN = FV.manual || {forms: [], dups: [], replace: [], sections: {}};      // documents typed by hand (core/manual.py)
  const more = new Set();                                    // "see statement" lines whose + was clicked: "<column>|<line>"
  const byId = Object.fromEntries(FV.cols.map(c => [c.id, c]));
  const defOf = t => t.defn ? FV.defs[t.defn] : null;
  const allOf = form => FV.cols.filter(c => c.form === form);     // the Total column: every form of that type
  let cur = null;
  const changed = new Set();                                    // forms changed since the page loaded (refresh banner)
  try { cur = sessionStorage.getItem('fvTab:' + TOKEN); } catch (e) {}
  if (!TABS.some(t => t.key === cur)) cur = 'summary';
  const tab = () => TABS.find(t => t.key === cur);
  const colsOf = t => t.cols.map(id => byId[id]);
  const slots = t => { const cs = colsOf(t); while (cs.length < FV.per) cs.push(null); return cs; };   // always 6 columns
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  const mk = (t, k) => `fv|${t.key}|${k}`;
  const parsedOf = (c, k) => c.parsed[k] === undefined ? null : c.parsed[k];
  const ed = c => (E[c.form] = E[c.form] || {});
  const edited = (c, k) => !!ed(c)[c.id] && k in ed(c)[c.id];
  const eff = (c, k) => edited(c, k) ? ed(c)[c.id][k] : parsedOf(c, k);
  const empty = v => v === null || v === undefined || v === '' || v === 0 || v === false;
  const n0 = v => typeof v === 'number' ? v : 0;
  const whole = v => v === null || v === undefined || v === '' ? '' : (+v).toLocaleString('en-US', {maximumFractionDigits: 0});
  const cents = v => v === null || v === undefined || v === '' ? '(blank)' : (+v).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2});
  const num = v => { v = String(v || '').replace(/[,$\s]/g, ''); if (/^\(.*\)$/.test(v)) v = '-' + v.slice(1, -1); return v === '' ? null : isNaN(+v) ? NaN : +v; };
  const same = (a, b, t) => t === 'check' ? !!a === !!b : t === 'pct' ? (a ?? null) === (b ?? null) || (a !== null && b !== null && Math.abs(a - b) < 1e-9) : t === 'money' ? Math.abs((a ?? 0) - (b ?? 0)) < 0.005 && (a === null) === (b === null) : (a || null) === (b || null);
  const feeds = c => new RegExp(FV.defs[c.defn].feeds);          // what the income / deduction summary reads from the form

  // ---- the column header: person (W-2 box e / 1098 borrower) · first word of the payer (employer / lender); the file name until
  //      both are read
  function head(c) {
    if (!c) return {name: '', errs: [], title: ''};
    const H = FV.defs[c.defn].head;
    if (H.k1) {                                                          // a K-1: the partnership's name, else the file
      const nm = (eff(c, 'name') || c.name || '').trim();
      const name = (nm || c.file.replace(/\.[^.]+$/, '')) + (c.of > 1 ? ` (${c.num})` : '');
      return {name, errs: nm ? [] : ['Partnership name not read'], title: [c.ein && 'EIN: ' + c.ein, 'File: ' + c.file + ' (' + c.num + ', PDF page ' + c.page + ')',
        c.copy_of && 'A copy of another K-1 here (same partnership, same amounts) — counted once'].filter(Boolean).join('\n')};
    }
    if (H.doc) {                                                         // no names read on the form: the issuer, else the file
      const name = (c.issuer || c.file.replace(/\.[^.]+$/, '')) + (c.of > 1 ? ` (${c.num})` : '');
      return {name, errs: [], title: [c.issuer && 'Issuer: ' + c.issuer, 'File: ' + c.file + ' (' + c.num + ')'].filter(Boolean).join('\n')};
    }
    const ee = (eff(c, H.who) || '').trim(), er = (eff(c, H.payer) || '').trim();
    const w = er.split(/\s+/).filter(Boolean), first = (w[0] || '').toLowerCase() === 'the' && w.length > 1 ? w[1] : w[0] || '';
    const errs = [];
    if (!ee) errs.push(H.who_miss);
    if (!er) errs.push(H.payer_miss);
    const name = ee && er ? `${ee} · ${first.replace(/[,.]$/, '')}` : c.file.replace(/\.[^.]+$/, '');
    const title = [er && H.payer_lbl + ': ' + er, eff(c, H.id) && H.id_lbl + ': ' + eff(c, H.id), 'File: ' + c.file + ' (' + c.num + ')'].filter(Boolean).join('\n');
    return {name, errs, title};
  }

  // ---- rows: boxes a-f, 1-11 and 13 always; box 12 / 14 lines only when they have an amount (a "none" line otherwise);
  //      state 15-17 / local 18-19 lines per state / locality (blank lines when none). + adds a box 12 code, box 14 label, state, locality.
  const TERM = {st: 'Short-term', lt: 'Long-term', und: 'Term unknown'};
  // a typed document's lines (core/manual.py: the first boxes and the ones chosen with "+ line") show even while empty
  const listed = (c, k) => !!(c && c.lines && c.lines.includes(k));
  const has = (cols, k) => cols.some(c => c && (!empty(eff(c, k)) || listed(c, k)));
  // sections / rows marked opt (the 1099 layout) show only when a form in the tab has a value there; a term's rows (grp) together
  const present = (cols, k) => cols.some(c => c && (k in c.parsed || k in (ed(c)[c.id] || {})));
  function shownOf(sec, rows, cols) {
    rows = rows.filter(r => !r.optkey || present(cols, r.k));
    if (!sec.opt && !rows.some(r => r.opt)) return rows;
    const on = r => r.grp ? rows.some(x => x.grp === r.grp && has(cols, x.k)) : has(cols, r.k);
    if (sec.opt && !rows.some(on)) return [];
    return rows.filter(r => !r.opt || on(r));
  }
  function rowsOf(sec, cols) { return shownOf(sec, rowsAll(sec, cols), cols); }
  function rowsAll(sec, cols) {
    if (!sec.dyn) return sec.rows;
    if (sec.kind === 'k1lines') return k1Lines(sec, cols);
    const keys = new Set();
    cols.forEach(c => { Object.keys(c.parsed).concat(Object.keys(ed(c)[c.id] || {})).forEach(k => {
      if (k.startsWith(sec.dyn) && !empty(eff(c, k))) keys.add(k); }); });
    extra.forEach(k => { if (k.startsWith(sec.dyn)) keys.add(k); });
    cols.forEach(c => (c && c.lines || []).forEach(k => { if (k.startsWith(sec.dyn)) keys.add(k); }));
    if (sec.pair) {                                                     // st:NJ:15 / 16 / 17 together
      let groups = [...new Set([...keys].map(k => k.split(':')[1]))].sort();
      if (!groups.length) groups = ['-'];
      return groups.flatMap(g => Object.keys(sec.pair).map(b => ({k: `${sec.dyn}${g}:${b}`, box: b, t: (sec.ptype || {})[b] || sec.t,
        label: sec.pair[b], tip: g === '-' ? '' : (sec.kind === 'state' ? 'State: ' : 'Locality (box 20): ') + g})));
    }
    if (!keys.size) return sec.hide_none ? [] : [{k: sec.dyn + '*', box: sec.box, t: 'none', label: sec.none || 'None'}];
    if (sec.kind === 'b8949') {                // b8949:st:A:proceeds ... -> a group per box: its name, then its five numbers
      const ord = {st: 0, lt: 1, und: 2};
      const boxes = [...new Set([...keys].map(k => k.split(':').slice(1, 3).join(':')))]
        .sort((a, b) => { const [ta, xa] = a.split(':'), [tb, xb] = b.split(':'); return (ord[ta] - ord[tb]) || (xa < xb ? -1 : 1); });
      return boxes.flatMap(tb => { const [t, bx] = tb.split(':');
        return [{t: 'head', label: `Box ${bx} — ${FV.boxnames[bx] || 'Form 8949 box'} (${(TERM[t] || t).toLowerCase()})`}]
          .concat(Object.keys(FV.blabels).map(f => ({k: `b8949:${tb}:${f}`, box: bx, t: sec.t, label: FV.blabels[f]}))); });
    }
    return [...keys].sort().map(k => {
      const c = k.slice(sec.dyn.length);
      return {k, box: sec.box, t: sec.t, html: sec.kind === 'code12',
              label: sec.kind === 'code12' ? `<b>${esc(c)}</b> ${esc(FV.codes[c] || 'Unknown code — check the document')}` : c};
    });
  }
  // ---- the K-1 tab's box lines (core/k1tab.py row keys): read (l:), "see statement" (s:), added (a:), the 11 S term (s11:);
  //      a line shows when any K-1 on the tab has it, in box order, the term right under its 11 S line
  const K1PRE = ['s11:', 'l:', 's:', 'a:'];
  const k1Box = bc => { const m = /^(\d+[a-c]?)(.*)$/.exec(bc) || [bc, bc, '']; return [m[1], m[2]]; };
  const k1Desc = (form, box, code) => { const K = FV.k1.codes[form] || {codes: {}, boxes: {}};
    const hit = (K.codes[box] || []).find(x => x[0] === code); return hit ? hit[1] : code ? 'Code not on the list — check the K-1' : (K.boxes[box] || 'Box ' + box); };
  function k1Lines(sec, cols) {
    const keys = new Set(), form = (cols.find(c => c) || {}).form || 'k1065';
    cols.forEach(c => { if (!c) return; Object.keys(c.parsed).concat(Object.keys(ed(c)[c.id] || {})).forEach(k => {
      if (K1PRE.some(p => k.startsWith(p)) && (!k.startsWith('a:') || !empty(eff(c, k)))) keys.add(k); }); });
    extra.forEach(k => { if (k.startsWith('a:')) keys.add(k); });
    if (!keys.size) return [{k: 'k1:*', box: '', t: 'none', label: sec.none}];
    const pre = k => K1PRE.find(p => k.startsWith(p)), body = k => k.slice(pre(k).length), bc = k => body(k).split('|')[0];
    const ob = b => { const i = FV.k1.order.indexOf(b); return i < 0 ? 999 : i; };
    const rank = k => { const [b, c] = k1Box(bc(k)); return [ob(b), c, body(k).split('|')[1] || 'z', {'l:': 0, 's:': 0, 's11:': 1, 'a:': 2}[pre(k)]]; };
    const cmp = (x, y) => { const a = rank(x), b = rank(y); for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] < b[i] ? -1 : 1; return 0; };
    return [...keys].sort(cmp).map(k => {
      const [box, code0] = k1Box(bc(k)), code = code0.replace(/~\d+$/, ''), p = pre(k), d = `<b>${esc(code)}</b> ${esc(k1Desc(form, box, code))}`;
      if (p === 's:') return {k, box, code, t: 'stmt', html: true, label: d};
      if (p === 's11:') return {k, box, t: 'choice', label: `${esc(code)} term — short-term or long-term`, html: true,
                                options: [['', 'not chosen'], ['ST', 'Short-term'], ['LT', 'Long-term']]};
      if (p === 'a:') return {k, box, t: 'money', html: true, label: d + ' <span class="fvdim">(added)</span>', added: true};
      return {k, box, t: FV.k1.checks.includes(box) ? 'check' : 'money', html: true, label: d};
    });
  }
  // "Add a line": a box / code dropdown (every box / code) + amount. A "see statement" line: its code is printed on the line,
  // so no dropdown - the code as text + an amount box (Lady, 2026-11-26). The line is made when the amount box is left
  // (forms.js 'change' below).
  function k1Opts(form, box) {
    const K = FV.k1.codes[form] || {codes: {}, boxes: {}};
    if (box) return (K.codes[box] || []).map(([cd, ds]) => [box + cd, `${cd} — ${ds}`]);
    const out = [];
    FV.k1.order.forEach(b => { if ((K.codes[b] || []).length) K.codes[b].forEach(([cd, ds]) => out.push([b + cd, `${b} ${cd} — ${ds}`]));
                               else if (K.boxes[b]) out.push([b, `${b} — ${K.boxes[b]}`]); });
    return out;
  }
  function k1Pair(c, box, code, line) {
    if (box && code)
      return `<span class="k1pair k1fixedpair" data-col="${esc(c.id)}" data-line="${esc(line || '')}" data-code="${esc(box + code)}">` +
        `<span class="k1fixed">${esc(box)} ${esc(code)}</span><input class="k1amt" placeholder="Amount" title="The line is made when you leave this box"></span>`;
    const opts = k1Opts(c.form, box), pick = box && code ? box + code : '';
    return `<span class="k1pair" data-col="${esc(c.id)}" data-line="${esc(line || '')}">` +
      `<select class="k1code" title="${box ? 'Code' : 'Box and code'}"><option value="">${box ? '— code —' : '— box / code —'}</option>` +
      opts.map(([v, l]) => `<option value="${esc(v)}"${v === pick ? ' selected' : ''}>${esc(l)}</option>`).join('') + '</select>' +
      `<input class="k1amt" placeholder="Amount" title="The line is made when you leave this box"><span class="k1pick">Pick a code</span></span>`;
  }
  const lineKeys = t => defOf(t).sections.flatMap(sec => rowsOf(sec, colsOf(t)).filter(r => r.t !== 'head').map(r => r.k));

  // ---- tabs
  function progress(t) {
    if (defOf(t).colok) { const cs = colsOf(t); return {done: cs.filter(c => FV.k1.ver[c.id]).length, n: cs.length, cols: true}; }
    const keys = lineKeys(t), done = keys.filter(k => MARKS[mk(t, k)]).length; return {done, n: keys.length};
  }
  function drawTabs() {
    pick.innerHTML = TABS.map(t => `<button type="button" class="tabbtn${t.key === cur ? ' on' : ''}${!t.defn && t.key !== 'summary' && !t.n ? ' soon' : ''}" data-tab="${esc(t.key)}">` +
      `${esc(t.label)}${t.n ? ` (${t.n})` : ''}</button>`).join('');
  }
  pick.addEventListener('click', e => {
    const b = e.target.closest('[data-tab]'); if (!b) return;
    cur = b.dataset.tab; try { sessionStorage.setItem('fvTab:' + TOKEN, cur); } catch (x) {}
    render();
  });

  // ---- the table
  const boxKeys = (c, pre) => [...new Set(Object.keys(c.parsed).concat(Object.keys(ed(c)[c.id] || {})))].filter(k => k.startsWith(pre));
  const locked = (c, r) => !!r.sumof && boxKeys(c, r.sumof[0]).length > 0;
  const val = (c, r) => locked(c, r) ? boxKeys(c, r.sumof[0]).filter(k => k.endsWith(':' + r.sumof[1])).reduce((s, k) => s + n0(eff(c, k)), 0) : eff(c, r.k);
  function cell(c, r) {
    if (!c || r.t === 'none') return '<td class="fvc"></td>';
    // a K-1 that doesn't have this line / decision: an empty cell (only an added line can be typed into any column)
    if ((r.optkey || (c.defn === 'k1' && !r.added && /^(l|s|s11):/.test(r.k))) && !present([c], r.k)) return '<td class="fvc"></td>';
    if (r.t === 'stmt') {
      // "see statement" (Lady, 2026-11-26): the code is printed on the line - an amount box under it until the first amount is
      // added, then a + for more amounts with the same code. No code printed: nothing here - the preparer uses Add a line.
      const line = r.k.slice(2), mine = Object.entries((E[c.form] || {})[c.id] || {}).some(([k, v]) => k.startsWith('au:') && v === line && !empty(eff(c, 'a:' + k.slice(3))));
      if (!r.code) return `<td class="fvc fvstmt"><span class="k1see" title="No code printed — use Add a line at the end">See statement</span></td>`;
      const open = !mine || more.has(c.id + '|' + line);
      const plus = mine && !open ? `<button type="button" class="plus k1more" data-col="${esc(c.id)}" data-line="${esc(line)}" title="Add another amount (${esc(r.box)} ${esc(r.code)})">+</button>` : '';
      return `<td class="fvc fvstmt"><span class="k1seerow"><span class="k1see">See statement</span>${plus}</span>${open ? k1Pair(c, r.box, r.code, line) : ''}</td>`;
    }
    if (r.t === 'choice') {
      const v = eff(c, r.k) || '';
      return `<td class="fvc${edited(c, r.k) ? ' edited' : ''}"><select class="fvsel" data-col="${esc(c.id)}" data-k="${esc(r.k)}" data-t="choice">` +
             r.options.map(([o, l]) => `<option value="${esc(o)}"${o === v ? ' selected' : ''}>${esc(l)}</option>`).join('') + '</select></td>';
    }
    if (locked(c, r))
      return `<td class="fvc fvlock" data-col="${esc(c.id)}" data-k="${esc(r.k)}" title="The sum of this term's Form 8949 boxes below — correct those">${whole(val(c, r))}</td>`;
    const v = eff(c, r.k), p = parsedOf(c, r.k), ed = edited(c, r.k);
    const pv = r.t === 'check' ? (p === null ? 'not read' : p ? 'checked' : 'not checked') : r.t === 'money' ? cents(p) : (p ?? '(blank)');
    const inp = r.t === 'check'
      ? `<input type="checkbox" class="fvchk" data-col="${esc(c.id)}" data-k="${esc(r.k)}" data-t="check" ${v ? 'checked' : ''}>`
      : `<input class="fvin${r.t === 'text' ? ' txt' : ''}" data-col="${esc(c.id)}" data-k="${esc(r.k)}" data-t="${r.t}"
           data-v="${v ?? ''}" data-shown="${esc(r.t === 'money' ? whole(v) : v ?? '')}" value="${esc(r.t === 'money' ? whole(v) : v ?? '')}" spellcheck="false">`;
    return `<td class="fvc${ed ? ' edited' : ''}" title="Read by the program: ${esc(pv)}"><span class="fvcw">${inp}` +
           (r.added ? `<button type="button" class="fvreset fvdel" data-col="${esc(c.id)}" data-k="${esc(r.k)}" title="Remove this line">×</button>`
                    : `<button type="button" class="fvreset" data-col="${esc(c.id)}" data-k="${esc(r.k)}" title="Back to the value read">↺</button>`) + '</span></td>';
  }
  function total(r, t) {                                             // every form of that type, not only this tab's
    if (r.t !== 'money') return '';
    const vs = allOf(t.form).map(c => val(c, r));
    return vs.every(empty) ? '' : whole(vs.reduce((s, v) => s + n0(v), 0));
  }
  function render() {
    drawTabs();
    const t = tab();
    if (summ) summ.style.display = t.key === 'summary' ? '' : 'none';
    pane.style.display = t.key === 'summary' ? 'none' : '';
    if (t.key === 'summary') return;
    const def = defOf(t);
    if (!def) {                                  // no reader / box list yet (1099-G, 1099-K, 5498): the band, then its documents
      const band = `<thead><tr><th class="fvs1">Box</th><th class="fvs2">Description</th>` + slots(t).map(() => '<th class="fvdoc"></th>').join('') +
                   '<th class="fvtot">Total</th></tr></thead>';
      const none = t.others.length ? `The program has no reader for the ${esc(t.label)} yet — the documents are listed only.` : `No ${esc(t.label)} documents.`;
      pane.innerHTML = `<div class="fvwrap"><table class="fvt">${band}</table></div><p class="note fvsoon">${none}</p>` + othersHtml(t);
      return;
    }
    const all = allOf(t.form), cols = slots(t), keys = lineKeys(t), allOk = keys.length && keys.every(k => MARKS[mk(t, k)]);
    // the ✓ sits just left of the table (span.fvck, placed from the row) - no column of its own
    let h = `<thead><tr><th class="fvs1">${def.colok ? '' : `<span class="fvck"><input type="checkbox" id="okAll" title="Tick every line" ${allOk ? 'checked' : ''}></span>`}Box</th>
      <th class="fvs2">Description</th>`;
    const typeable = MAN.forms.some(f => f[0] === t.form), slot = typeable ? cols.indexOf(null) : -1;
    const plusBtn = `<button type="button" class="plus fvaddcol noprint" data-form="${esc(t.form)}" title="Add a ${esc(t.label.split('_')[0])} typed by hand (no file)">+</button>`;
    cols.forEach((c, i) => { const x = head(c);
      if (!c && i === slot) { h += `<th class="fvdoc fvaddslot">${plusBtn}</th>`; return; }
      h += `<th class="fvdoc" data-col="${esc(c ? c.id : '')}" title="${esc(x.title)}"><span class="fvname">${esc(x.name)}</span>` +
           mdel(c) +
           x.errs.map(m => `<span class="fverr">${esc(m)}</span>`).join('') + '</th>'; });
    h += `<th class="fvtot">${typeable && slot < 0 ? plusBtn + ' ' : ''}Total${all.length > t.cols.length ? `<span class="fvsub">all ${all.length} ${esc(def.label)}s</span>` : ''}</th></tr></thead><tbody>`;
    if (cols.some(c => c && c.manual))                                 // a typed document: its issuer / EIN typed here
      h += `<tr class="fvmeta"><td class="fvs1"></td><td class="fvs2">Issuer / EIN</td>` + cols.map(c => `<td class="fvc">${!c ? '' :
        c.manual ? mIn(c, 'issuer', 'Issuer (payer / employer / lender)') + mIn(c, 'ein', 'EIN') : esc(c.issuer || '') + (c.ein ? '<br>' + esc(c.ein) : '')}</td>`).join('') +
        '<td class="fvtot"></td></tr>';
    h += `<tr class="fvmeta"><td class="fvs1"></td><td class="fvs2">SSN / Name</td>` + cols.map(c => `<td class="fvc">${!c ? '' :
      c.manual ? mIn(c, 'who', 'Recipient name') + mIn(c, 'ssn4', 'SSN last 4') :
      c.ssn.length ? c.ssn.map(esc).join('<br>') : '<span class="fvdim">SSN not read</span>'}</td>`).join('') + '<td class="fvtot"></td></tr>';
    h += `<tr class="fvmeta"><td class="fvs1"></td><td class="fvs2">Document</td>` + cols.map(c => `<td class="fvc">${c ? docLink(c) : ''}</td>`).join('') +
         '<td class="fvtot"></td></tr>';
    if (def.colok)                                                     // K-1: one Verified tick per K-1, against the document
      h += `<tr class="fvmeta fvver"><td class="fvs1"></td><td class="fvs2">Verified (against the K-1)</td>` + cols.map(c => !c ? '<td class="fvc"></td>' :
        `<td class="fvc${FV.k1.ver[c.id] ? ' done' : ''}"><input type="checkbox" class="k1ver" data-col="${esc(c.id)}" ${FV.k1.ver[c.id] ? 'checked' : ''} title="This K-1 is verified against the document"></td>`).join('') +
        '<td class="fvtot"></td></tr>';
    def.sections.forEach((sec, si) => {
      const rows = rowsOf(sec, colsOf(t));
      if (!rows.length) return;                                        // a section no form in the tab has (opt)
      if (sec.title && sec.head !== false)
        h += `<tr class="fvsec"><td class="fvs1"></td><td class="fvs2">${esc(sec.title)}</td><td colspan="${cols.length + 1}"></td></tr>`;
      rows.forEach((r, i) => {
        if (r.t === 'head') {                                          // a Form 8949 box's name over its five numbers
          h += `<tr class="fvboxhead"><td class="fvs1"></td><td class="fvs2">${esc(r.label)}</td><td colspan="${cols.length + 1}"></td></tr>`;
          return;
        }
        const ok = !!MARKS[mk(t, r.k)], add = sec.dyn && i === rows.length - 1;
        h += `<tr class="mk${ok ? ' done' : ''}${r.t === 'none' ? ' fvnone' : ''}" data-mk="${esc(mk(t, r.k))}">
          <td class="fvs1">${def.colok ? '' : `<span class="fvck"><input type="checkbox" class="fvok" data-mk="${esc(mk(t, r.k))}" ${ok ? 'checked' : ''} title="Line verified"></span>`}${esc(r.box)}</td><td class="fvs2"${r.tip ? ` title="${esc(r.tip)}"` : ''}>${r.html ? r.label : esc(r.label)}` +
          (add && sec.add ? ` <button type="button" class="plus fvadd" data-sec="${si}" title="Add: ${esc(sec.add)}">+</button>` : '') + '</td>';
        cols.forEach(c => { h += cell(c, r); });
        h += `<td class="fvtot" data-k="${esc(r.k)}">${total(r, t)}</td></tr>`;
      });
      if (sec.kind === 'k1lines')                                      // + : a line the K-1 face doesn't show, on any K-1
        h += `<tr class="k1addrow"><td class="fvs1"><span class="plus k1plusicon" title="Add a line">+</span></td><td class="fvs2">Add a line (box / code, amount)</td>` +
             cols.map(c => c ? `<td class="fvc">${k1Pair(c, '', '', '')}</td>` : '<td class="fvc"></td>').join('') + '<td class="fvtot"></td></tr>';
    });
    const k1bar = !def.colok || !t.cols.length ? '' : `<div class="btnrow noprint k1bar">` +
      (t.form === 'k1065' ? `<a class="btn" href="/k1v/prep/${esc(FV.k1.token)}">K-1 UT</a>` : `<span class="btn soon" title="Not built yet for 1120-S">K-1 UT — not built yet</span>`) +
      ` <a class="btn" href="/k1v/k1/${esc(FV.k1.token)}?form=${t.form === 'k1065' ? '1065' : '1120-S'}">K-1 Detail</a>` +
      (t.form === 'k1120s' ? ' <span class="note">1120-S K-1s are not added to the Income Summary yet (no routing rules).</span>' : '') + '</div>';
    // Export for UT data entry (core/formexport.py): every form of this type, with the corrections - not the K-1 tabs (K-1 UT
    // has their export)
    // (no export on 1099-DA: Koinly's report carries digital assets - Lady, 2026-12-01)
    const xbar = def.colok || !t.cols.length || t.form === '1099da' ? '' : `<div class="btnrow noprint k1bar"><a class="btn" href="/formview/${esc(TOKEN)}/${encodeURIComponent(t.form)}/export.csv"
      onclick="return fvExport(this, '${esc(t.form)}')" title="The CSV the UT Data Entry app reads: every ${esc(t.label.split('_')[0])} form, corrected amounts included">Export for UT data entry</a></div>`;
    setTimeout(focusNew, 0);
    pane.innerHTML = `<div id="fvBanners"></div><div class="fvwrap"><table class="fvt" id="fvGrid">${h}</tbody></table></div>${k1bar}${xbar}
      <p class="note" id="fvStatus"></p>` + othersHtml(t);
    refresh();
  }
  // the column's document: its name (first 16 letters, no .pdf), opening the PDF at the form's page like the Income Summary
  function docLink(c) {
    if (c.manual) return `<span class="fvdocname fvmanual" title="Typed by hand — there is no file">Manual · no file</span>`;
    const stem = c.file.replace(/\.[^.]+$/, ''), short = stem.length > 16 ? stem.slice(0, 16) + '…' : stem;
    if (!/\.pdf$/i.test(c.path)) return `<span class="fvdocname" title="${esc(c.file)}">${esc(short)}</span>`;
    return `<a class="doclink fvdocname" href="/open?path=${encodeURIComponent(c.path)}${c.page ? '&page=' + c.page : ''}"
              title="${esc(c.file)}${c.page ? ' — page ' + c.page : ''}">${esc(short)}</a>`;
  }

  // ---- documents typed by hand (core/manual.py): × on the column header (removes the document and its values)
  const mdel = c => c && c.manual ? `<button type="button" class="plus fvmdel noprint" data-col="${esc(c.id)}" title="Remove this typed document (its amounts go too)">×</button>` : '';
  const post2 = (what, body) => fetch(`/manual/${TOKEN}/${what}`, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)}).then(r => r.json());
  // the details at the top of a typed column (issuer, EIN, recipient name, SSN last 4): saved as typed, no page redraw
  const mIn = (c, f, ph) => `<input class="fvminfo" data-col="${esc(c.id)}" data-f="${f}" value="${esc((c.minfo || {})[f] || '')}" placeholder="${esc(ph)}" spellcheck="false">`;
  // a W-2's details are its own boxes c / b / e / a, a 1098's its lender / borrower (core/manual.py _head): kept in the
  // column's values too, so the header shows them and the tab's next save sends them back as they are
  const HEADK = {w2: {issuer: 'er', ein: 'ein', who: 'ee', ssn4: 'ssn'}, '1098': {issuer: 'ln', who: 'br'}};
  async function setInfo(el) {
    const c = byId[el.dataset.col], f = el.dataset.f;
    let v = el.value.trim();
    if (f === 'ssn4') { v = v.replace(/\D/g, '').slice(-4); el.value = v; }
    c.minfo = Object.assign({}, c.minfo, {[f]: v});
    if (f === 'issuer') { c.issuer = v; if (c.defn === 'k1') c.name = v; }   // a typed K-1 is headed with its partnership
    if (f === 'ein') c.ein = v;
    const hk = (HEADK[c.form] || {})[f];
    if (hk) {
      const m = ed(c), hv = f === 'ssn4' && v ? 'XXX-XX-' + v : v;
      m[c.id] = m[c.id] || {};
      if (hv) m[c.id][hk] = hv; else delete m[c.id][hk];
      if (!Object.keys(m[c.id]).length) delete m[c.id];
    }
    changed.add(c.form);                                              // the Summary shows the new name after a refresh
    await post2('info', {id: c.id, field: f, value: v});
    refresh();
  }
  function focusNew() {
    let id = null;
    try { id = sessionStorage.getItem('fvFocus:' + TOKEN); sessionStorage.removeItem('fvFocus:' + TOKEN); } catch (x) {}
    const el = id && pane.querySelector(`input.fvminfo[data-col="${CSS.escape(id)}"][data-f="issuer"]`);
    if (el) { el.scrollIntoView({block: 'center'}); el.focus(); }
  }
  // possible duplicates and the "replace the typed one" offers, above the tabs (every tab)
  if (MAN.dups.length || MAN.replace.length) {
    const box = document.createElement('div'); box.className = 'fvdups noprint';
    box.innerHTML = MAN.replace.map(([mid, mname, rid, rname]) => `<div class="banner">The document <b>${esc(rname)}</b> looks like the typed one <b>${esc(mname)}</b> (same form, same payer). ` +
        `<button type="button" class="light small fvmrep" data-col="${esc(mid)}">Replace the typed one</button> <button type="button" class="light small fvmkeep" data-col="${esc(mid)}" data-other="${esc(rid)}">Keep both</button></div>`).join('') +
      MAN.dups.map(m => `<div class="banner">${esc(m)}</div>`).join('');
    pick.insertAdjacentElement('beforebegin', box);
    box.addEventListener('click', async e => {
      const rep = e.target.closest('.fvmrep'), keep = e.target.closest('.fvmkeep');
      if (rep) { await post2('remove', {id: rep.dataset.col}); reloadPage(); }
      if (keep) { await post2('keep', {id: keep.dataset.col, other: keep.dataset.other}); reloadPage(); }
    });
  }

  // the documents of this type with no column (not read, excluded, no reader): the name opens the document
  function othersHtml(t) {
    if (!t.others || !t.others.length) return '';
    return `<div class="fvothers"><p class="note"><b>${t.cols.length ? 'Not in the table' : 'Documents'}:</b></p><ul>` +
      t.others.map(o => `<li><a class="doclink" href="/open?path=${encodeURIComponent(o.path)}" title="Open the document">${esc(o.file)}</a>` +
                        ` — ${esc(o.why)}</li>`).join('') + '</ul></div>';
  }

  // banners, totals, progress (without redrawing the table)
  function refresh() {
    const t = tab(), G = document.getElementById('fvGrid'); if (!G) return;
    const def = defOf(t), all = allOf(t.form), rows = {};
    def.sections.forEach(sec => rowsOf(sec, colsOf(t)).forEach(r => { rows[r.k] = r; }));
    G.querySelectorAll('td.fvtot[data-k]').forEach(td => { if (rows[td.dataset.k]) td.textContent = total(rows[td.dataset.k], t); });
    G.querySelectorAll('td.fvlock').forEach(td => { const c = byId[td.dataset.col], r = rows[td.dataset.k]; if (c && r) td.textContent = whole(val(c, r)); });
    G.querySelectorAll('th.fvdoc:not(.fvaddslot)').forEach(th => { const x = head(byId[th.dataset.col] || null);   // (the + slot stays) th.title = x.title;
      th.innerHTML = `<span class="fvname">${esc(x.name)}</span>` + mdel(byId[th.dataset.col]) + x.errs.map(m => `<span class="fverr">${esc(m)}</span>`).join(''); });
    // a verified K-1 column: every cell light green, header to the last row (not the Total column) - display only
    if (def.colok) colsOf(t).forEach((c, i) => { const on = !!FV.k1.ver[c.id];
      G.querySelectorAll('tr').forEach(tr => { if (tr.cells.length === slots(t).length + 3) tr.cells[i + 2].classList.toggle('coltint', on); }); });
    const g = progress(t);
    const ne = colsOf(t).reduce((s, c) => s + Object.keys(ed(c)[c.id] || {}).filter(k => !k.startsWith('au:')).length, 0);   // (au: = where an added line sits, not a change of its own)
    document.getElementById('fvStatus').innerHTML = `<b>${g.done} of ${g.n}</b> ${g.cols ? 'K-1s' : 'lines'} verified · <b>${ne}</b> ${g.cols ? 'line' + (ne === 1 ? '' : 's') : 'box' + (ne === 1 ? '' : 'es')} changed by you · the values read by the program are never overwritten`;
    const a = document.getElementById('okAll'); if (a) a.checked = g.n > 0 && g.done === g.n;
    const out = [];
    if (changed.has(t.form))
      out.push(`${esc(def.label === '1099' ? t.label.split('_')[0] : def.label)} amounts changed — the ${def.summary} shows them after a refresh. <button type="button" class="light small" id="fvRefresh">Refresh the ${def.summary}</button>`);
    // excess Social Security: W-2s grouped by the employee name read from box e
    const groups = {}, noname = [];
    (t.form === 'w2' ? all : []).forEach(c => { const n = (eff(c, 'ee') || '').trim().toLowerCase().replace(/\s+/g, ' ');
      if (n) (groups[n] = groups[n] || []).push(c); else noname.push(c); });
    Object.values(groups).filter(cs => cs.length > 1).forEach(cs => {
      if (!FV.base) { out.push(`No Social Security wage base on file for ${FV.year || 'this year'} — the excess Social Security check is skipped.`); return; }
      const w = cs.reduce((s, c) => s + n0(eff(c, 'b3')), 0), tx = cs.reduce((s, c) => s + n0(eff(c, 'b4')), 0), max = FV.base * FV.rate, ex = tx - max;
      if (w > FV.base && ex > 0.005)
        out.push(`${esc(eff(cs[0], 'ee'))}: Social Security wages ${whole(w)} on ${cs.length} W-2s, above the ${FV.year} wage base of ${whole(FV.base)}. ` +
                 `SS tax withheld ${cents(tx)} vs max ${cents(max)} → possible excess SS tax credit ${cents(ex)} (Schedule 3, line 11).`);
    });
    if (noname.length && all.length > 1 && t.form === 'w2')
      out.push(`Left out of the excess Social Security check (employee name not read): ${noname.map(c => esc(c.file)).join('; ')}.`);
    const seen = new Set();
    colsOf(t).forEach(c => {
      const xs = (FV.typed[t.form] || {})[c.file]; if (!xs || seen.has(c.file)) return; seen.add(c.file);
      const what = xs.map(x => `${esc(x.what)} ${whole(x.cy)}` + (x.fit !== null && x.fit !== undefined ? `, withholding ${whole(x.fit)}` : '')).join('; ');
      out.push(`${esc(c.file)}: the ${def.summary} has an amount typed over (${what}) — it wins over this page.`);
    });
    document.getElementById('fvBanners').innerHTML = out.map(m => `<div class="banner">${m}</div>`).join('');
    drawTabs();
  }

  // ---- edits
  let timer = null;
  const post = form => fetch(`/formview/${TOKEN}/${encodeURIComponent(form)}`, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(E[form] || {})});
  const save = form => { clearTimeout(timer); timer = setTimeout(() => post(form), 200); };
  function unset(c, k) { const m = ed(c); if (m[c.id]) { delete m[c.id][k]; if (!Object.keys(m[c.id]).length) delete m[c.id]; } }
  function setEdit(c, k, v, t) {
    if (same(parsedOf(c, k), v, t)) unset(c, k);
    else (ed(c)[c.id] = ed(c)[c.id] || {})[k] = v;
    if (feeds(c).test(k)) changed.add(c.form);
    save(c.form);
  }
  function sync(el) {
    const c = byId[el.dataset.col], k = el.dataset.k, t = el.dataset.t, v = eff(c, k);
    if (t === 'check') el.checked = !!v;
    else { el.dataset.v = v ?? ''; el.value = t === 'money' ? whole(v) : v ?? ''; el.dataset.shown = el.value; }
    el.closest('td').classList.toggle('edited', edited(c, k));
  }
  pane.addEventListener('change', async e => {
    if (e.target.classList.contains('fvminfo')) { await setInfo(e.target); return; }   // a typed document's issuer / EIN / recipient
    const el = e.target;
    if (el.id === 'okAll') {
      const o = {};
      pane.querySelectorAll('input.fvok').forEach(b => { b.checked = el.checked; b.closest('tr').classList.toggle('done', el.checked); o[b.dataset.mk] = el.checked;
        if (el.checked) MARKS[b.dataset.mk] = true; else delete MARKS[b.dataset.mk]; });
      fetch(`/marks/${TOKEN}`, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(o)});
      refresh(); return;
    }
    if (el.classList.contains('fvok')) {                                     // marks.js saves the tick (it runs after this)
      if (el.checked) MARKS[el.dataset.mk] = true; else delete MARKS[el.dataset.mk];
      refresh(); return;
    }
    if (el.classList.contains('k1ver')) {                                      // K-1 Verified (a mark: k1ver|<column>)
      FV.k1.ver[el.dataset.col] = el.checked; el.closest('td').classList.toggle('done', el.checked);
      fetch(`/marks/${TOKEN}`, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({['k1ver|' + el.dataset.col]: el.checked})});
      refresh(); return;
    }
    if (el.classList.contains('k1code')) { el.closest('.k1pair').classList.remove('bad'); return; }
    if (el.classList.contains('k1amt')) { k1Commit(el.closest('.k1pair')); return; }
    if (!el.dataset.col) return;
    const c = byId[el.dataset.col], t = el.dataset.t;
    let v;
    if (t === 'choice') { setEdit(c, el.dataset.k, el.value, t); el.closest('td').classList.toggle('edited', edited(c, el.dataset.k)); refresh(); return; }
    if (t === 'pct') {
      v = num(el.value);
      if (Number.isNaN(v)) { el.classList.add('bad'); el.title = 'Not a number'; return; }
      el.classList.remove('bad'); setEdit(c, el.dataset.k, v, t); sync(el); refresh(); return;
    }
    if (t === 'check') v = el.checked;
    else if (t === 'money') {
      if (el.value === el.dataset.shown) return;                              // unchanged: the exact amount stays
      v = num(el.value);
      if (Number.isNaN(v)) { el.classList.add('bad'); el.title = 'Not a number'; return; }
    } else v = el.value.trim() || null;
    el.classList.remove('bad');
    setEdit(c, el.dataset.k, v, t); sync(el); refresh();
  });
  pane.addEventListener('click', async e => {
    const ad = e.target.closest('.fvaddcol');                         // the + in the band: a new typed column, every box open
    if (ad) {
      const j = await post2('add', {family: ad.dataset.form});
      if (j.ok) { try { sessionStorage.setItem('fvFocus:' + TOKEN, j.id); } catch (x) {} reloadPage(); }
      return;
    }
    const md = e.target.closest('.fvmdel');
    if (md) {
      const c = byId[md.dataset.col];
      if (confirm(`Remove the typed document "${head(c).name}"? Its amounts go too.`)) { await post2('remove', {id: md.dataset.col}); reloadPage(); }
      return;
    }
    if (e.target.id === 'fvRefresh') {                                       // the Form view stays open after the reload
      try { sessionStorage.setItem('scrollY', scrollY); } catch (x) {}
      clearTimeout(timer);
      post(tab().form).then(() => reloadPage());
      return;
    }
    const mo = e.target.closest('.k1more');                                  // + on a "see statement" line: one more amount
    if (mo) {
      more.add(mo.dataset.col + '|' + mo.dataset.line);
      render();
      const a = pane.querySelector(`.k1pair[data-col="${CSS.escape(mo.dataset.col)}"][data-line="${CSS.escape(mo.dataset.line)}"] .k1amt`);
      if (a) a.focus();
      return;
    }
    const rs = e.target.closest('.fvreset');
    if (rs) {
      const c = byId[rs.dataset.col];
      unset(c, rs.dataset.k);
      if (rs.dataset.k.startsWith('a:')) unset(c, 'au:' + rs.dataset.k.slice(2));      // an added line goes with its place
      if (feeds(c).test(rs.dataset.k)) changed.add(c.form);
      save(c.form); sync(rs.parentElement.querySelector('input')); refresh(); return;
    }
    const add = e.target.closest('.fvadd');
    if (add) {
      const sec = defOf(tab()).sections[+add.dataset.sec];
      let code = (prompt(sec.add + ':') || '').trim(); if (!code) return;
      if (sec.kind === 'code12' || sec.kind === 'state') code = code.toUpperCase();
      if (sec.kind === 'k1lines') {                 // "+ Add line": a box + code the K-1 face doesn't show, e.g. 13W / 9a
        const m = /^(\d+)([a-cA-C]?)([A-Za-z]*)$/.exec(code.replace(/\s+/g, ''));
        if (!m) { alert('Type the box and the code, e.g. 13W or 9a'); return; }
        const small = /^(4|6|9)$/.test(m[1]) && m[2];          // 4a-4c, 6a-6c, 9a-9c: the letter is part of the box
        extra.add('a:' + (small ? m[1] + m[2].toLowerCase() + m[3].toUpperCase() : m[1] + (m[2] + m[3]).toUpperCase())); render(); return;
      }
      if (sec.pair) Object.keys(sec.pair).forEach(b => extra.add(`${sec.dyn}${code}:${b}`)); else extra.add(sec.dyn + code);
      render();
    }
  });
  // an amount box left with an amount: the line is made (counted at once, like any input). Add a line: a new empty pair shows;
  // an amount with no code there: no line - the code box is outlined red, "Pick a code". A "see statement" line: its + shows.
  function k1Commit(pair) {
    const c = byId[pair.dataset.col], a = pair.querySelector('.k1amt'), v = num(a.value);
    const bc = pair.dataset.code || pair.querySelector('.k1code').value;
    if (a.value.trim() === '') { pair.classList.remove('bad'); return; }
    if (v === null || Number.isNaN(v)) { a.classList.add('bad'); a.title = 'Not a number'; return; }
    if (!bc) { pair.classList.add('bad'); return; }
    const have = k => (k in c.parsed) || k in ((E[c.form] || {})[c.id] || {});
    let key = bc, n = 1;
    while (have('a:' + key)) key = bc + '~' + (++n);                   // a second line with the same code: 20Z~2
    setEdit(c, 'a:' + key, v, 'money');
    if (pair.dataset.line) setEdit(c, 'au:' + key, pair.dataset.line, 'text');
    more.delete(c.id + '|' + pair.dataset.line);
    render();
  }
  pane.addEventListener('focusin', e => { if (e.target.matches('input.fvin')) e.target.select(); });
  pane.addEventListener('keydown', e => {                                     // Enter = next box down in the same column
    if (e.key === 'Enter' && e.target.matches('input.k1amt')) { e.preventDefault(); e.target.blur(); return; }   // Enter = leave the box
    if (e.key !== 'Enter' || !e.target.matches('input.fvin')) return;
    e.preventDefault();
    const col = [...pane.querySelectorAll(`input.fvin[data-col="${CSS.escape(e.target.dataset.col)}"]`)];
    const nx = col[col.indexOf(e.target) + 1];
    e.target.blur(); if (nx) nx.focus();
  });

  // the Summary's lock warning: "Open it" = this document's column on its form tab (col = a column id, or "<document id>#"
  // = the document's first column) - the Document inventory opens, the tab shows, the column flashes
  // the export: what was just typed is saved first, then the CSV is downloaded
  window.fvExport = (a, form) => { clearTimeout(timer); post(form).then(() => goTo(a.href)); return false; };

  window.fvOpenCol = col => {
    const c = FV.cols.find(x => x.id === col) || FV.cols.find(x => col.endsWith('#') && x.id.startsWith(col));
    const t = c && TABS.find(x => x.cols.includes(c.id));
    if (!t) return;
    cur = t.key; try { sessionStorage.setItem('fvTab:' + TOKEN, cur); } catch (x) {}
    const box = pick.closest('details'); if (box) box.open = true;
    render();
    const th = pane.querySelector(`th.fvdoc[data-col="${CSS.escape(c.id)}"]`);
    if (th) { th.scrollIntoView({block: 'center', inline: 'center'}); th.classList.add('flash'); setTimeout(() => th.classList.remove('flash'), 2500); }
  };

  render();
})();
