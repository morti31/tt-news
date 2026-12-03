// Reader comments under news and analysis (the worker's comments.js holds them). Comments appear once approved.
(function () {
  const box = document.getElementById("comments");
  if (!box) return;
  const page = location.pathname, list = box.querySelector(".cm-list"), form = box.querySelector("form"), note = box.querySelector(".cm-note");
  const when = (s) => new Date(s).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
  fetch("/api/comments?page=" + encodeURIComponent(page)).then((r) => r.json()).then((d) => {
    const cs = d.comments || [];
    box.querySelector(".cm-count").textContent = cs.length ? `(${cs.length})` : "";
    if (!cs.length) { list.innerHTML = '<p class="small">No comments yet. Be the first.</p>'; return; }
    list.innerHTML = "";
    cs.forEach((c) => {
      const li = document.createElement("li");
      const h = document.createElement("p"); h.className = "cm-who";
      const b = document.createElement("b"); b.textContent = c.name; h.append(b, " · " + when(c.at));
      const p = document.createElement("p"); p.className = "cm-text"; p.textContent = c.text;
      li.append(h, p); list.append(li);
    });
  }).catch(() => { list.innerHTML = '<p class="small">Comments could not be loaded.</p>'; });
  form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const btn = form.querySelector("button"); btn.disabled = true; note.textContent = "Sending…";
    const body = { page, name: form.name.value, text: form.text.value, email_confirm: form.email_confirm.value };
    try {
      const d = await (await fetch("/api/comments", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })).json();
      if (d.ok) { form.text.value = ""; note.textContent = "Thanks. Your comment will appear once it has been checked."; }
      else note.textContent = d.error || "Your comment could not be sent.";
    } catch (e) { note.textContent = "Your comment could not be sent. Please try again."; }
    btn.disabled = false;
  });
})();
