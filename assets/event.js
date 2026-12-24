// /event#<id>: an event approved since the last daily build.
// Once the build has made its own page, send the visitor there instead.
import { db, esc, fmtDay } from "./app.js";
import { doc, getDoc } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";

const box = document.getElementById("evbox");
const id = decodeURIComponent(location.hash.replace(/^#/, ""));
const built = await fetch("/data/built.json", { cache: "no-store" }).then((r) => r.json()).catch(() => ({}));
if (id && built.slugs && built.slugs[id]) location.replace("/e/" + built.slugs[id]);
else if (!id) box.innerHTML = `<p class="empty">No event chosen. See <a href="/">all upcoming events</a>.</p>`;
else {
  try {
    const s = await getDoc(doc(db, "events", id));
    if (!s.exists() || s.data().status !== "approved") throw 0;
    const ev = s.data();
    const colleges = await fetch("/data/colleges.json").then((r) => r.json());
    const c = colleges.find((x) => x.id === ev.college) || {};
    document.title = `${ev.title} — ${c.name || ""} | KTU Events`;
    document.querySelector(".hero h1").textContent = ev.title;
    document.querySelector(".hero p").textContent = `${ev.kind} · ${c.name || ""}`;
    const when = ev.end && ev.end !== ev.start ? `${fmtDay(ev.start)} – ${fmtDay(ev.end)}` : fmtDay(ev.start);
    box.innerHTML = `<div class="tags"><span class="tag">${esc(ev.kind)}</span><span class="tag code">${esc(ev.mode)}</span></div>
      <dl class="facts"><dt>When</dt><dd>${when}</dd>
      <dt>College</dt><dd><a href="https://campus.ktunotes.in/${esc(ev.college)}">${esc(c.name || "")}</a>${c.place ? ", " + esc(c.place) : ""}</dd>
      ${ev.venue ? `<dt>Venue</dt><dd>${esc(ev.venue)}</dd>` : ""}<dt>District</dt><dd>${esc(c.district || "")}</dd></dl>
      <div class="ev-desc">${(ev.desc || "").split(/\n+/).filter(Boolean).map((p) => `<p>${esc(p)}</p>`).join("")}</div>
      ${ev.link ? `<p><a class="btn" href="${esc(ev.link)}" target="_blank" rel="noopener nofollow ugc">Details / register on the organiser's page ↗</a></p>` : ""}
      <p class="meta">Dates and fees can change — always check the organiser's page before you go.</p>`;
  } catch (e) { box.innerHTML = `<p class="empty">This event isn't available. See <a href="/">all upcoming events</a>.</p>`; }
}
