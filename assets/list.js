// List pages: filters, hide events that have ended, and add events approved
// since the last daily build (fetched live, linked to /event#<id>).
import { db, esc, todayISO } from "./app.js";
import { collection, query, where, getDocs } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";

const $ = (id) => document.getElementById(id);
const list = $("elist");
if (list) {
  const lockKind = list.dataset.kind || "", lockDist = list.dataset.dist || "";
  const t = todayISO();
  const fmt = (iso, o) => new Date(iso + "T00:00:00").toLocaleDateString("en-IN", o);
  const range = (s, e) => (e && e !== s ? `${fmt(s, { weekday: "short", day: "numeric", month: "short" })} – ${fmt(e, { weekday: "short", day: "numeric", month: "short", year: "numeric" })}` : fmt(s, { weekday: "short", day: "numeric", month: "short", year: "numeric" }));

  function apply() {
    const k = ($("ekind") || {}).value || "", d = ($("edist") || {}).value || "";
    let n = 0;
    list.querySelectorAll(".ev").forEach((el) => {
      const show = el.dataset.end >= t && (!k || el.dataset.kind === k) && (!d || el.dataset.dist === d);
      el.style.display = show ? "" : "none";
      if (show) n++;
    });
    // One message: the built-in one when nothing is listed at all, else a filter message.
    const built = list.querySelector("p.empty:not(.empty-live)");
    let live = list.querySelector(".empty-live");
    if (!live) { live = document.createElement("p"); live.className = "empty empty-live"; list.appendChild(live); }
    const anyCards = !!list.querySelector(".ev");
    if (built) built.style.display = !n && !anyCards ? "" : "none";
    live.textContent = k || d ? "No upcoming events for this filter." : "No upcoming events listed right now.";
    live.style.display = !n && anyCards ? "" : "none";
    $("ecount").textContent = `${n} upcoming event${n === 1 ? "" : "s"}`;
  }
  ["ekind", "edist"].forEach((id) => $(id) && ($(id).onchange = apply));
  apply();

  // Events approved after the last build.
  try {
    const [built, colleges] = await Promise.all([
      fetch("/data/built.json", { cache: "no-store" }).then((r) => r.json()).catch(() => ({ ids: [] })),
      fetch("/data/colleges.json").then((r) => r.json()),
    ]);
    const byId = Object.fromEntries(colleges.map((c) => [c.id, c]));
    const have = new Set(built.ids || []);
    const s = await getDocs(query(collection(db, "events"), where("status", "==", "approved")));
    const fresh = s.docs.map((d) => ({ id: d.id, ...d.data() }))
      .filter((ev) => !have.has(ev.id) && (ev.end || ev.start) >= t)
      .filter((ev) => !lockKind || ev.kind === lockKind)
      .filter((ev) => !lockDist || (byId[ev.college] || {}).district === lockDist);
    for (const ev of fresh) {
      const c = byId[ev.college] || {};
      const d = new Date(ev.start + "T00:00:00");
      const el = document.createElement("article");
      el.className = "ev";
      Object.assign(el.dataset, { end: ev.end || ev.start, kind: ev.kind, dist: c.district || "" });
      el.innerHTML = `<div class="ev-date"><b>${d.getDate()}</b><span>${d.toLocaleDateString("en-IN", { month: "short" })}</span></div>
        <div class="ev-main"><div class="tags"><span class="tag">${esc(ev.kind)}</span><span class="tag code">${esc(ev.mode)}</span><span class="badge">New</span></div>
        <h3><a href="/event#${esc(ev.id)}">${esc(ev.title)}</a></h3>
        <div class="meta">${range(ev.start, ev.end)}${c.name ? ` · <a href="https://campus.ktunotes.in/${esc(ev.college)}">${esc(c.name)}</a>` : ""}${ev.venue ? " · " + esc(ev.venue) : ""}${c.district ? " · " + esc(c.district) : ""}</div>
        <p>${esc((ev.desc || "").slice(0, 220))}</p>
        ${ev.link ? `<a class="btn btn-sm" href="${esc(ev.link)}" target="_blank" rel="noopener nofollow ugc">Details / register ↗</a>` : ""}</div>`;
      const after = [...list.querySelectorAll(".ev")].find((x) => x.querySelector(".ev-date") && x.dataset.end >= t && x.dataset.end > (ev.end || ev.start));
      list.insertBefore(el, after || list.querySelector(".empty, .empty-live"));
    }
    if (fresh.length) apply();
  } catch (e) { /* the built list is still there */ }
}
