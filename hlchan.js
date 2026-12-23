// Event pages streamed by another channel ("stream_src" in data/events.json): that channel's uploads for the event,
// from /api/highlights, added below any clips already on the page (Tom, 23 December 2026)
(function () {
  const es = (x) => String(x).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  document.querySelectorAll(".hl-chan").forEach(async (d) => {
    try {
      const j = await fetch(`/api/highlights?src=${encodeURIComponent(d.dataset.hlSrc)}&q=${encodeURIComponent(d.dataset.hlQ)}`).then((r) => r.json());
      const have = (d.dataset.hlHave || "").split(" ").filter(Boolean);
      const vs = (j.videos || []).filter((v) => v.id && !have.includes(v.id)).slice(0, 12);
      if (!vs.length) return;
      const items = vs.map((v) => {
        const t = v.title.split("|").slice(0, 2).map((x) => x.trim()).join(", ");
        return `<figure class="video"><button type="button" class="yt" data-yt="${es(v.id)}" aria-label="Play video: ${es(t)}"><img src="https://i.ytimg.com/vi/${es(v.id)}/hqdefault.jpg" alt="" loading="lazy" width="480" height="360"><span class="yt-play" aria-hidden="true"></span></button><figcaption>${es(t)}<span>Video: ${es(v.channel)}</span></figcaption></figure>`;
      }).join("");
      d.innerHTML = `<section class="videos"><h2>${have.length ? "More from " : "Highlights from "}${es(vs[0].channel)}</h2><div class="video-grid">${items}</div></section>`;
      const sec = d.closest("#watch");
      if (sec) sec.hidden = false;
    } catch (e) { /* nothing to add */ }
  });
})();
