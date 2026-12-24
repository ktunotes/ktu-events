// /post: verified students post their own college's event (pending until approved).
import { db, esc, toast, signIn, onUser, myMember, todayISO, EVENT_KINDS } from "./app.js";
import { collection, addDoc, serverTimestamp } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";

const $ = (id) => document.getElementById(id);
const colleges = await fetch("/data/colleges.json").then((r) => r.json());
const nameOf = (id) => (colleges.find((c) => c.id === id) || {}).name || id;
$("pkind").innerHTML = EVENT_KINDS.map((k) => `<option>${k}</option>`).join("");
$("pstart").min = $("pend").min = todayISO();
let user = null, member = {};

onUser(async (u) => {
  user = u; member = await myMember(u);
  const g = $("pgate"), f = $("pform");
  f.classList.add("hide");
  if (!u) { g.innerHTML = `<p>Sign in with Google to post your college's event.</p><button class="btn" id="psign">Sign in with Google</button>`; $("psign").onclick = () => signIn().catch(() => {}); return; }
  if (!member.verified || !member.college) {
    g.innerHTML = `<p>Only verified students can post events. Verify once on KTU Campus with your college email or ID, then come back.</p><a class="btn" href="https://campus.ktunotes.in/verify">Verify as a student ↗</a>`;
    return;
  }
  g.innerHTML = `<p class="note">✓ Verified student of <b>${esc(nameOf(member.college))}</b>. You can post this college's events.</p>`;
  $("pcollege").innerHTML = `College: <b>${esc(nameOf(member.college))}</b>`;
  f.classList.remove("hide");
});

$("pform").addEventListener("submit", async (e) => {
  e.preventDefault();
  const title = $("ptitle").value.trim(), desc = $("pdesc").value.trim(), link = $("plink").value.trim();
  const start = $("pstart").value, end = $("pend").value || start;
  if (title.length < 5) return toast("Add a clear event name.");
  if (!start) return toast("Choose the start date.");
  if (end < start) return toast("End date can't be before the start date.");
  if (desc.length < 20) return toast("Describe the event in a sentence or two.");
  if (link && !/^https:\/\/\S+\.\S+/.test(link)) return toast("The link must start with https://");
  const btn = e.submitter; btn.disabled = true;
  try {
    await addDoc(collection(db, "events"), {
      uid: user.uid, college: member.college, status: "pending", title: title.slice(0, 120), kind: $("pkind").value,
      start, end, mode: $("pmode").value, venue: $("pvenue").value.trim().slice(0, 120),
      link: link.slice(0, 300), desc: desc.slice(0, 2000), created: serverTimestamp(), updated: serverTimestamp(),
    });
    $("pform").reset(); $("pform").classList.add("hide");
    $("pgate").innerHTML = `<p class="note">Thanks! We'll check your event and publish it soon. <a href="/post" onclick="location.reload();return false">Post another</a></p>`;
  } catch (err) { toast(err.code === "permission-denied" ? "Only verified students can post their college's events." : "Couldn't post. Please try again."); }
  finally { btn.disabled = false; }
});
