// Cell editor drawer for long Telugu text: draft autosave, Ctrl+S, find/replace, rule check, live count.
const Editor = (() => {
  const $ = id => document.getElementById(id);
  const drawer = $("drawer"), text = $("d-text");
  let c = null, base = "";

  const draftKey = () => `draft:${App.ch}:${c.id}:${c.col}`;
  const dirty = () => text.value !== base;
  const sentences = t => t.split(/(?<=[.!?…])\s+|\n+/).filter(x => x.trim()).length;

  function open(cell) {
    c = cell; base = c.value; text.value = c.value;
    $("d-id").textContent = `${c.id} · row ${c.row} · column ${c.col}`;
    $("d-col").textContent = c.header;
    $("d-problems").hidden = true;
    const d = localStorage.getItem(draftKey());
    $("d-draft").hidden = d === null || d === base;
    meta(); drawer.showModal(); text.focus(); text.setSelectionRange(0, 0); text.scrollTop = 0;
  }

  function meta() {
    const t = text.value.trim(), w = t ? t.split(/\s+/).length : 0;
    $("d-meta").textContent = `${w} words · ~${(w / 150).toFixed(1)} min · ${sentences(t)} sentences` + (dirty() ? " · unsaved" : "");
  }

  function tryClose() {
    if (!dirty() || confirm("Close without saving? (A draft stays saved in this browser.)")) drawer.close();
  }

  async function save(btn) {
    if (!dirty()) return drawer.close();
    const ok = await busy(btn, () => Grid.save(c.row, c.col, text.value));
    if (ok) { localStorage.removeItem(draftKey()); base = text.value; drawer.close(); Grid.load(); }
  }

  async function check(btn) {
    await busy(btn, async () => {
      const r = await api("POST", "/api/check", { ch: App.ch, text: text.value });
      const ul = $("d-problems");
      ul.hidden = false;
      ul.innerHTML = r.problems.length
        ? r.problems.map(p => `<li data-find="${esc(p.split(": ").slice(1).join(": ").replace(/\.\.\.$/, ""))}">${esc(p)}</li>`).join("")
        : `<li class="ok">No rule problems ✓ · ${r.words} words · ~${r.minutes} min</li>`;
    });
  }

  function replaceAll() {
    const f = $("d-find").value;
    if (!f) return;
    const n = text.value.split(f).length - 1;
    if (!n) return toast("Not found", true);
    text.value = text.value.split(f).join($("d-repl").value);
    text.dispatchEvent(new Event("input"));
    toast(`${n} replaced`);
  }

  function selectInText(needle) {
    const i = needle ? text.value.indexOf(needle) : -1;
    if (i < 0) return;
    text.focus(); text.setSelectionRange(i, i + needle.length);
    text.scrollTop = Math.max(0, text.value.slice(0, i).split("\n").length - 3) * parseFloat(getComputedStyle(text).lineHeight);
  }

  text.addEventListener("input", () => { localStorage.setItem(draftKey(), text.value); meta(); });
  $("d-draft-use").addEventListener("click", () => { text.value = localStorage.getItem(draftKey()) || text.value; $("d-draft").hidden = true; meta(); });
  $("d-draft-drop").addEventListener("click", () => { localStorage.removeItem(draftKey()); $("d-draft").hidden = true; });
  $("d-save").addEventListener("click", e => save(e.target));
  $("d-check").addEventListener("click", e => check(e.target));
  $("d-repl-go").addEventListener("click", replaceAll);
  $("d-copy").addEventListener("click", e => busy(e.target, async () => { await navigator.clipboard.writeText(text.value); toast("Copied"); }));
  $("d-problems").addEventListener("click", e => selectInText(e.target.dataset.find));
  drawer.addEventListener("keydown", e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") { e.preventDefault(); save($("d-save")); }
  });
  drawer.addEventListener("cancel", e => { e.preventDefault(); tryClose(); });  // Esc
  drawer.addEventListener("click", e => { if (e.target === drawer || e.target.closest("[data-close]")) tryClose(); });

  return { open };
})();
