// Trending Topics tab: one column per channel (last 10 each). Add, inline edit, delete,
// Generate Script (-> new channel row with RUN=START -> watcher.py).
const Topics = (() => {
  const NAMES = { health: "Health Decode", dark: "The Dark World", zumba: "Zumba Fitness" };
  const lists = {};
  const box = document.getElementById("topic-cols");

  box.innerHTML = Object.entries(NAMES).map(([ch, name]) => `
    <div class="panel topic-col" data-ch="${ch}">
      <div class="panel-head"><h2>${name} <span class="muted">(Last 10)</span></h2></div>
      <form class="topic-form">
        <input name="topic" placeholder="New topic" required aria-label="Topic for ${name}" lang="te">
        <input name="notes" placeholder="Notes (optional)" aria-label="Notes" lang="te">
        <button class="btn primary">Add</button>
      </form>
      <ul class="topic-list"></ul>
    </div>`).join("");

  const ul = ch => box.querySelector(`[data-ch="${ch}"] .topic-list`);

  async function loadOne(ch) {
    ul(ch).innerHTML = `<li class="empty">Loading…</li>`;
    await busy(null, async () => { lists[ch] = await api("GET", `/api/topics?ch=${ch}`); render(ch); });
  }

  async function load() {
    for (const ch of Object.keys(NAMES)) await loadOne(ch);  // one by one: the server is single-threaded
  }

  function render(ch) {
    const list = lists[ch] || [];
    ul(ch).innerHTML = list.length ? list.map(t => `
      <li data-row="${t.row}">
        <div class="t">${esc(t.topic)}</div>
        ${t.notes ? `<div class="n">${esc(t.notes)}</div>` : ""}
        <div class="row">
          <span class="sent">${t.sent ? `Sent → ${esc(t.sent)}` : ""}</span>
          <button class="btn sm primary" data-act="gen">Generate Script</button>
          <button class="btn sm" data-act="edit">Edit</button>
          <button class="btn sm danger" data-act="del">Delete</button>
        </div></li>`).join("") : `<li class="empty">No topics yet</li>`;
  }

  function editRow(li, t) {
    li.innerHTML = `<input name="topic" value="${esc(t.topic)}" aria-label="Topic" lang="te">
      <input name="notes" value="${esc(t.notes)}" placeholder="Notes" aria-label="Notes" lang="te">
      <div class="row"><span class="sent"></span>
        <button class="btn sm primary" data-act="save">Save</button>
        <button class="btn sm" data-act="cancel">Cancel</button></div>`;
    li.querySelector("input").focus();
  }

  box.addEventListener("click", async e => {
    const act = e.target.dataset.act, li = e.target.closest("li");
    if (!act || !li) return;
    const ch = e.target.closest(".topic-col").dataset.ch;
    const t = lists[ch].find(x => x.row == li.dataset.row);
    if (act === "edit") return editRow(li, t);
    if (act === "cancel") return render(ch);
    await busy(e.target, async () => {
      if (act === "save") {
        await api("PUT", "/api/topics", { row: t.row, old_topic: t.topic,
          topic: li.querySelector("[name=topic]").value, notes: li.querySelector("[name=notes]").value });
        toast("Topic saved");
      } else if (act === "del") {
        if (!confirm(`Delete topic "${t.topic}"?`)) return;
        await api("DELETE", "/api/topics", { row: t.row, topic: t.topic });
        toast("Topic deleted");
      } else if (act === "gen") {
        if (!confirm(t.sent ? `Already sent as ${t.sent}. Generate again as a new row?` : `Generate a ${NAMES[ch]} script for:\n${t.topic}`)) return;
        const r = await api("POST", "/api/topics/generate", { ch, row: t.row, topic: t.topic, notes: t.notes });
        toast(`Queued as ${r.id} in ${NAMES[ch]} (RUN=START)`);
      }
      await load();
    });
  });

  box.addEventListener("submit", async e => {
    e.preventDefault();
    const form = e.target, ch = form.closest(".topic-col").dataset.ch;
    await busy(form.querySelector("button"), async () => {
      await api("POST", "/api/topics", { ch, topic: form.topic.value, notes: form.notes.value });
      form.reset(); toast("Topic added"); await loadOne(ch);
    });
  });

  return { load };
})();
