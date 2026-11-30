// Trailer overlay: the top-bar "Trailer" button, and ?trailer in the page address (used by the README link), open
// the one-minute fly-through over the map. Closing it (×, Esc, the button, or a click outside) returns to the atlas.
(() => {
  const box = document.getElementById("trailer");
  const video = document.getElementById("trailer-video");
  const btn = document.getElementById("btn-trailer");
  if (!box || !video) return;
  const open = () => {
    box.hidden = false;
    video.currentTime = 0;
    video.play().catch(() => {}); // autoplay may need a tap on some phones; the controls are there
    // GoatCounter event (does nothing if the counter is blocked or not loaded yet)
    try { window.goatcounter?.count?.({ path: "trailer-open", title: "Trailer opened", event: true }); } catch (e) {}
  };
  const close = () => {
    video.pause();
    box.hidden = true;
    const url = new URL(location.href);
    if (url.searchParams.has("trailer")) {
      url.searchParams.delete("trailer");
      history.replaceState(null, "", url.pathname + url.search + url.hash);
    }
  };
  btn?.addEventListener("click", open);
  box.querySelector(".trailer-close").addEventListener("click", close);
  box.querySelector(".trailer-go").addEventListener("click", close);
  box.addEventListener("click", (e) => { if (e.target === box) close(); });
  video.addEventListener("ended", () => box.querySelector(".trailer-go").focus());
  addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !box.hidden) { e.stopPropagation(); close(); }
  }, true);
  if (new URLSearchParams(location.search).has("trailer")) open();
})();
