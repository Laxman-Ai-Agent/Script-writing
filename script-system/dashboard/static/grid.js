// Channel tab shown like the Google Sheet: same columns, same dropdowns. Short cells edit inline,
// long text cells open the Telugu editor (editor.js). Every change is written to the sheet at once.
const Grid = (() => {
  let data = null, timer = null;
  const ACTIVE = /^(START|RUNNING|FIX|FIX ALL)$/;
  const $ = id => document.getElementById(id);
  const table = $("grid");
  const LONG = /VIDEO|TEMPLATES|Extra/i;

  // quiet = background refresh: no "Loading…", scroll position kept
  async function load(quiet = false) {
    if (!quiet) table.innerHTML = `<tr><td class="empty">Loading…</td></tr>`;
    const ch = App.ch, wrap = table.parentElement, top = wrap.scrollTop;
    await busy(null, async () => {
      const r = await api("GET", `/api/grid?ch=${ch}`);
      if (ch === App.ch) { data = r; render(); if (quiet) wrap.scrollTop = top; }
    });
  }

  // While a row waits for / runs in watcher.py (checks the sheet every 60 s), re-read the sheet every 20 s
  // so START turns into RUNNING / DONE here without pressing Refresh. Skipped while you are editing.
  function autoRefresh(active) {
    clearTimeout(timer);
    if (!active) return;
    const ch = App.ch;
    timer = setTimeout(() => {
      const editing = document.getElementById("drawer").open || table.querySelector("input.inline");
      if (ch !== App.ch) return;
      if (editing || document.hidden) return autoRefresh(true);
      load(true);
    }, 20000);
  }

  // relative column weights -> % of the screen width, so every column fits without sideways scrolling
  const weight = (col, head) => data.dropdowns[col] ? 6 : col === "A" ? 4.5 : /Topic/i.test(head) ? 16 : 10;
  const widths = () => {
    const w = data.cols.map((c, i) => weight(c, data.headers[i])), sum = w.reduce((a, b) => a + b, 0);
    return w.map(x => (100 * x / sum).toFixed(2) + "%");
  };
  const isLong = (col, v) => LONG.test(data.headers[data.cols.indexOf(col)]) || v.length > 60;

  function cellHtml(r, i) {
    const col = data.cols[i], v = r.cells[i];
    const opts = data.dropdowns[col];
    if (opts) {
      const all = v && !opts.includes(v) ? [v, ...opts] : opts;
      return `<td class="dd st-${esc(v.replace(/\s/g, "_"))}"><select data-col="${col}" aria-label="${esc(data.headers[i] || col)}">
        <option value=""></option>${all.map(o => `<option${o === v ? " selected" : ""}>${esc(o)}</option>`).join("")}</select></td>`;
    }
    return `<td class="c${col === "A" ? " id" : ""}" data-col="${col}" title="${esc(v.slice(0, 300))}">${esc(v)}</td>`;
  }

  function render() {
    $("grid-title").textContent = data.tab;
    const q = $("search").value.trim().toLowerCase();
    const rows = data.rows.filter(r => !q || r.cells.join(" ").toLowerCase().includes(q));
    const active = data.rows.filter(r => r.cells.some((v, i) => data.dropdowns[data.cols[i]] && ACTIVE.test(v))).length;
    $("count").textContent = `(${rows.length} rows)` + (active ? ` · ⏳ ${active} running, auto-refresh on` : "");
    autoRefresh(active > 0);
    table.innerHTML = `<colgroup><col class="rn-col">${widths().map(w => `<col style="width:${w}">`).join("")}</colgroup>
      <thead><tr><th class="rn"></th>${data.cols.map((c, i) =>
      `<th title="${esc(data.headers[i])}"><span class="letter">${c}</span>${esc(data.headers[i])}</th>`).join("")}</tr></thead>
      <tbody>${rows.map(r => `<tr data-row="${r.row}"><td class="rn">${r.row}<button class="del" title="Delete row" aria-label="Delete row ${r.row}">✕</button></td>${r.cells.map((_, i) => cellHtml(r, i)).join("")}</tr>`).join("")
      || `<tr><td class="empty" colspan="${data.cols.length + 1}">No rows</td></tr>`}</tbody>`;
  }

  const rowOf = n => data.rows.find(r => r.row == n);

  async function save(row, col, value) {
    const r = rowOf(row), i = data.cols.indexOf(col);
    if (r.cells[i] === value) return true;
    await api("PUT", "/api/cell", { ch: App.ch, row, id: r.cells[0], col, value });
    r.cells[i] = value;
    if (ACTIVE.test(value) && data.dropdowns[col]) toast(`${value} set: the watcher starts it within a minute, this page updates by itself`);
    else toast("Saved ✓");
    return true;
  }

  function inline(td, r, col) {
    const i = data.cols.indexOf(col), old = r.cells[i];
    td.innerHTML = `<input class="inline" lang="te" spellcheck="false" value="${esc(old)}">`;
    const inp = td.firstChild;
    let done = false;
    const finish = async keep => {
      if (done) return;
      done = true;
      if (keep && inp.value !== old) await busy(null, () => save(r.row, col, inp.value));
      render();
    };
    inp.addEventListener("keydown", e => {
      if (e.key === "Enter") finish(true);
      if (e.key === "Escape") finish(false);
    });
    inp.addEventListener("blur", () => finish(true));
    inp.focus(); inp.select();
  }

  table.addEventListener("click", async e => {
    const tr = e.target.closest("tr[data-row]");
    if (!tr) return;
    const r = rowOf(tr.dataset.row);
    if (e.target.classList.contains("del")) {
      if (!confirm(`Delete row ${r.row} (${r.cells[0]} ${r.cells[1] || ""}) from the sheet?\nA backup is saved first; the local script folder stays.`)) return;
      return busy(e.target, async () => { await api("DELETE", "/api/row", { ch: App.ch, row: r.row, id: r.cells[0] }); toast("Row deleted"); await load(); });
    }
    const td = e.target.closest("td.c");
    if (!td || td.querySelector("input")) return;
    const col = td.dataset.col, v = r.cells[data.cols.indexOf(col)];
    if (isLong(col, v)) Editor.open({ row: r.row, id: r.cells[0], col, header: data.headers[data.cols.indexOf(col)] || col, value: v });
    else inline(td, r, col);
  });

  table.addEventListener("change", async e => {
    const sel = e.target.closest("select");
    if (!sel) return;
    const row = sel.closest("tr").dataset.row;
    const ok = await busy(sel, () => save(row, sel.dataset.col, sel.value));
    if (!ok) sel.value = rowOf(row).cells[data.cols.indexOf(sel.dataset.col)];
    render();
  });

  $("search").addEventListener("input", () => data && render());
  $("add-row").addEventListener("click", e => busy(e.target, async () => {
    const r = await api("POST", "/api/row", { ch: App.ch });
    toast(`Row ${r.row} added as ${r.id}: fill Topic, then set RUN = START`);
    $("search").value = "";
    await load();
    const td = table.querySelector(`tr[data-row="${r.row}"] td[data-col="B"]`);
    if (td) { td.scrollIntoView({ block: "center" }); td.click(); }
  }));

  return { load, save };
})();
