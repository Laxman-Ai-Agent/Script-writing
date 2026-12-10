// Top tabs: one per channel sheet tab + "Trending Topics". A new tool = one more entry here + its own view.
(async () => {
  const nav = document.getElementById("tabs");
  const chans = await api("GET", "/api/channels").catch(e => (toast(e.message, true), {}));
  const tabs = { ...chans, topics: "Trending Topics" };

  function select(k) {
    App.ch = k;
    location.hash = k;
    nav.querySelectorAll(".tab").forEach(b => b.setAttribute("aria-selected", b.dataset.ch === k));
    const isTopics = k === "topics";
    document.getElementById("grid-view").hidden = isTopics;
    document.getElementById("topics-view").hidden = !isTopics;
    isTopics ? Topics.load() : Grid.load();
  }

  nav.innerHTML = Object.entries(tabs).map(([k, name]) =>
    `<button class="tab${k === "topics" ? " tab-topics" : ""}" role="tab" data-ch="${k}">${esc(name)}</button>`).join("");
  nav.addEventListener("click", e => e.target.dataset.ch && select(e.target.dataset.ch));
  document.getElementById("refresh").addEventListener("click", () => select(App.ch));
  const keys = Object.keys(tabs), want = location.hash.slice(1);
  if (Object.keys(chans).length) select(keys.includes(want) ? want : keys[0]);
})();
