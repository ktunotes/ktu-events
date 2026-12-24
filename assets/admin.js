// /admin: approve students' events, and add events found by the admins.
import { db, esc, toast, signIn, onUser, isAdmin, todayISO, EVENT_KINDS, fmtDay } from "./app.js";
import { collection, query, where, getDocs, addDoc, updateDoc, doc, serverTimestamp } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";

const $ = (id) => document.getElementById(id);
const colleges = await fetch("/data/colleges.json").then((r) => r.json());
const nameOf = (id) => (colleges.find((c) => c.id === id) || {}).name || id;
$("akind").innerHTML = EVENT_KINDS.map((k) => `<option>${k}</option>`).join("");
$("acollege").innerHTML = `<option value="">Choose…</option>` + colleges.slice().sort((a, b) => a.name.localeCompare(b.name)).map((c) => `<option value="${esc(c.id)}">${esc(c.name)}</option>`).join("");
let me = null;

const row = (id, ev, btns) => `<div class="arow" data-id="${esc(id)}"><div><b>${esc(ev.title)}</b> · ${esc(ev.kind)} · ${esc(ev.mode)}<br>
  <span class="meta">${fmtDay(ev.start)}${ev.end && ev.end !== ev.start ? " – " + fmtDay(ev.end) : ""} · ${esc(nameOf(ev.college))}${ev.venue ? " · " + esc(ev.venue) : ""}</span>
  <p>${esc(ev.desc)}</p>${ev.link ? `<a href="${esc(ev.link)}" target="_blank" rel="noopener">${esc(ev.link)}</a>` : ""}</div><div class="row">${btns}</div></div>`;

async function load() {
  const [p, a] = await Promise.all([
    getDocs(query(collection(db, "events"), where("status", "==", "pending"))),
    getDocs(query(collection(db, "events"), where("status", "==", "approved"))),
  ]);
  $("aqueue").innerHTML = p.size ? p.docs.map((d) => row(d.id, d.data(), `<button class="btn btn-sm" data-act="approved">Approve</button><button class="btn btn-sm btn-light" data-act="rejected">Reject</button>`)).join("") : `<p class="meta">Nothing waiting.</p>`;
  const t = todayISO();
  const pub = a.docs.map((d) => ({ id: d.id, ...d.data() })).filter((x) => (x.end || x.start) >= t).sort((x, y) => x.start.localeCompare(y.start));
  $("alist").innerHTML = pub.length ? pub.map((x) => row(x.id, x, `<button class="btn btn-sm btn-light" data-act="rejected">Unpublish</button>`)).join("") : `<p class="meta">No upcoming events published.</p>`;
}

document.addEventListener("click", async (e) => {
  const b = e.target.closest("button[data-act]"); if (!b) return;
  const id = b.closest(".arow").dataset.id;
  b.disabled = true;
  try { await updateDoc(doc(db, "events", id), { status: b.dataset.act, updated: serverTimestamp() }); toast(b.dataset.act === "approved" ? "Published." : "Done."); load(); }
  catch (err) { toast("Couldn't update: " + (err.code || "error")); b.disabled = false; }
});

$("aform").addEventListener("submit", async (e) => {
  e.preventDefault();
  const v = (id) => $(id).value.trim();
  const start = v("astart"), end = v("aend") || start, link = v("alink");
  if (!v("acollege")) return toast("Choose the college.");
  if (v("atitle").length < 5 || v("adesc").length < 20) return toast("Add a name and a short description.");
  if (end < start) return toast("End date can't be before the start date.");
  if (link && !/^https:\/\/\S+\.\S+/.test(link)) return toast("The link must start with https://");
  const btn = e.submitter; btn.disabled = true;
  try {
    await addDoc(collection(db, "events"), {
      uid: me.uid, college: v("acollege"), status: "approved", title: v("atitle").slice(0, 120), kind: $("akind").value,
      start, end, mode: $("amode").value, venue: v("avenue").slice(0, 120), link: link.slice(0, 300),
      desc: v("adesc").slice(0, 2000), created: serverTimestamp(), updated: serverTimestamp(),
    });
    $("aform").reset(); toast("Published."); load();
  } catch (err) { toast("Couldn't publish: " + (err.code || "error")); }
  finally { btn.disabled = false; }
});

onUser((u) => {
  me = u;
  if (!u) { $("agate").innerHTML = `<button class="btn" id="asign">Sign in</button>`; $("asign").onclick = () => signIn().catch(() => {}); $("abox").classList.add("hide"); return; }
  if (!isAdmin(u)) { $("agate").innerHTML = `<p>This page is for KTUNotes admins.</p>`; $("abox").classList.add("hide"); return; }
  $("agate").innerHTML = `<p class="meta">Signed in as ${esc(u.email)}.</p>`;
  $("abox").classList.remove("hide"); load().catch(() => toast("Couldn't load events."));
});
