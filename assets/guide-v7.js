(() => {
  const tabs = Array.from(document.querySelectorAll(".view-tabs [role=tab]"));
  if (!tabs.length) return;
  const guide = document.getElementById("guide-view");
  const tiles = document.getElementById("gallery-view");
  const gallery = tiles.querySelector(".gallery");
  const photoCard = guide.querySelector(".guide-photo-card");
  let selected = "guide";
  let schedule = () => {};

  function select(view) {
    selected = view;
    for (const tab of tabs) {
      const active = tab.id === "tab-" + view;
      tab.setAttribute("aria-selected", String(active));
      tab.tabIndex = active ? 0 : -1;
    }
    guide.hidden = view !== "guide";
    tiles.hidden = view !== "gallery";
    if (!tiles.hidden) gallery.dispatchEvent(new Event("guide:gallery-visible"));
    schedule();
    document.dispatchEvent(new Event("guide:layout-change"));
  }

  function hashView() {
    // Preserve any legacy landmark that points into the photo panel.
    let id;
    try { id = decodeURIComponent(location.hash.slice(1)); }
    catch (_) { return "guide"; }
    const target = document.getElementById(id);
    return id === "観察写真" || tiles.contains(target) ? "gallery" : "guide";
  }
  function navigate(tab) {
    const view = tab.id.slice(4);
    if (view !== selected) history.pushState(null, "", "#" + view + "-view");
    select(view);
  }
  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => navigate(tab));
    tab.addEventListener("keydown", event => {
      const j = {ArrowLeft: 1 - i, ArrowRight: 1 - i, Home: 0, End: 1}[event.key];
      if (j === undefined) return;
      event.preventDefault();
      navigate(tabs[j]);
      tabs[j].focus();
    });
  });
  window.addEventListener("popstate", () => select(hashView()));
  window.addEventListener("hashchange", () => select(hashView()));
  select(hashView());
  if (!photoCard) return;

  const hero = photoCard.querySelector(".guide-photo-hero");
  const date = photoCard.querySelector("time");
  const region = photoCard.querySelector(".capture-region");
  const regionNote = photoCard.querySelector(".capture-region-note");
  const row = photoCard.querySelector(".guide-thumb-row");
  const thumbs = Array.from(row.querySelectorAll(".guide-thumb-btn"));
  const play = photoCard.querySelector(".guide-play");
  const playIcon = play.querySelector("path");
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  let current = Math.floor(Math.random() * thumbs.length);
  let paused = motion.matches, onscreen = false, hover = false, focused = false, overlay = false;
  let timer, revision = 0;
  const failed = new Set();

  function updatePlay() {
    play.querySelector("span").textContent = paused ? "再生" : "一時停止";
    play.setAttribute("aria-label", paused ? "写真の自動再生を開始" : "写真の自動再生を停止");
    playIcon.setAttribute("d", paused ? "m8 5 12 7-12 7Z" : "M9 5v14M15 5v14");
  }
  schedule = () => {
    clearTimeout(timer);
    if (!paused && !hover && !focused && !overlay && onscreen && !document.hidden
        && selected === "guide" && thumbs.length - failed.size > 1) {
      timer = setTimeout(() => step(1, false), 8000);
    }
  };
  function step(delta, manual = true) {
    for (let n = 1; n <= thumbs.length; n++) {
      const candidate = (current + delta * n + thumbs.length) % thumbs.length;
      if (!failed.has(candidate) || manual) { show(candidate, manual); return; }
    }
    schedule();
  }
  function show(i, manual) {
    if (manual) paused = true;
    current = i;
    const ticket = ++revision;
    const button = thumbs[i];
    const data = button.dataset;
    hero.href = data.src;
    date.textContent = data.label;
    date.dateTime = data.date;
    region.textContent = data.region;
    region.title = data.regionBasis;
    regionNote.textContent = data.regionNote || "";
    regionNote.hidden = !data.regionNote;
    thumbs.forEach((t, j) => {
      t.setAttribute("aria-pressed", String(i === j));
      t.classList.toggle("is-active", i === j);
    });
    row.scrollTo({left: row.scrollLeft + button.getBoundingClientRect().left
      - row.getBoundingClientRect().left - (row.clientWidth - button.offsetWidth) / 2,
      behavior: motion.matches ? "instant" : "smooth"});
    const image = new Image();
    image.alt = hero.getAttribute("aria-label").replace("の代表写真を拡大", "の観察写真");
    image.onload = () => {
      if (ticket !== revision) return;
      failed.delete(i);
      const old = hero.querySelector("img:not(.outgoing)");
      hero.replaceChildren(image);
      if (old?.naturalWidth && !motion.matches) {
        old.classList.add("outgoing");
        old.alt = "";
        hero.append(old);
        old.animate([{opacity: 1}, {opacity: 0}], {duration: 700, fill: "forwards"})
          .finished.then(() => old.remove(), () => old.remove());
      }
      schedule();
    };
    image.onerror = () => {
      if (ticket !== revision) return;
      failed.add(i);
      if (!manual && failed.size < thumbs.length) {
        step(1, false);
        return;
      }
      const label = document.createElement("span");
      label.textContent = "画像を読み込めません。元画像を開く";
      hero.replaceChildren(label);
      schedule();
    };
    image.src = data.src;
    updatePlay();
    schedule();
  }
  play.addEventListener("click", () => { paused = !paused; updatePlay(); schedule(); });
  thumbs.forEach((button, i) => button.addEventListener("click", () => show(i, true)));
  photoCard.querySelectorAll("[data-step]").forEach(button =>
    button.addEventListener("click", () => step(Number(button.dataset.step))));
  row.addEventListener("touchstart", () => { paused = true; updatePlay(); schedule(); }, {passive:true});
  photoCard.addEventListener("mouseenter", () => { hover = true; schedule(); });
  photoCard.addEventListener("mouseleave", () => { hover = false; schedule(); });
  hero.addEventListener("focusin", () => { focused = true; schedule(); });
  hero.addEventListener("focusout", () => { focused = false; schedule(); });
  hero.addEventListener("click", event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || failed.has(current)) return;
    paused = true;
    updatePlay();
    schedule();
    if (!gallery.dispatchEvent(new CustomEvent("guide:open-photo", {cancelable:true,
      detail:{observationId:thumbs[current].dataset.id, trigger:hero}}))) event.preventDefault();
  });
  gallery.addEventListener("lgBeforeOpen", () => { overlay = true; schedule(); });
  gallery.addEventListener("lgAfterClose", () => {
    overlay = false;
    if (selected === "guide") hero.focus({preventScroll:true});
    schedule();
  });
  document.addEventListener("visibilitychange", schedule);
  motion.addEventListener("change", () => { if (motion.matches) paused = true; updatePlay(); schedule(); });
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(([entry]) => { onscreen = entry.isIntersecting; schedule(); },
      {threshold:0.25}).observe(hero);
  }
  guide.addEventListener("toggle", () => document.dispatchEvent(new Event("guide:layout-change")), true);
  show(current, false);
})();
