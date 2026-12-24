#!/usr/bin/env python3
"""
events.ktunotes.in — static site builder.

Reads approved events from Firestore (project ktunotes-app, the same
`events` collection campus.ktunotes.in uses) and writes the whole site into
./_site:

  index.html                 upcoming events, filters, past events
  <kind>.html                hackathons, tech-fests, workshops, …
  events-in-<district>.html  one per district
  e/<slug>.html              one page per event, with schema.org Event JSON-LD
  event.html                 shows an event approved since the last build
  post.html, admin.html, 404.html, sitemap.xml, robots.txt, CNAME

Run by .github/workflows/build.yml every morning, on every push, and by hand.
Pages are rebuilt daily, so an event that has ended drops off by itself; the
browser also fetches live data, so newly approved events show at once.

    python3 tools/build.py            # fetch from Firestore
    python3 tools/build.py events.json  # build from a saved list (testing)
"""
import datetime as dt
import html
import json
import os
import re
import shutil
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "_site")
SITE = "https://events.ktunotes.in"
CAMPUS = "https://campus.ktunotes.in"
PROJECT = "ktunotes-app"
API_KEY = "AIzaSyB4srILtBpdl1MKU4uclCz7GfysUhf-uAM"  # public web key, same as the site's firebase-config.js
V = "3"

KIND_ICON = {"Hackathon": "💻", "Tech fest": "🚀", "Workshop": "🛠️", "Arts fest": "🎨", "Cultural": "🎭",
             "Sports meet": "🏆", "Seminar / talk": "🎤", "Other": "✨"}
KINDS = [
    ("Hackathon", "hackathons", "Hackathons"),
    ("Tech fest", "tech-fests", "Tech fests"),
    ("Workshop", "workshops", "Workshops"),
    ("Arts fest", "arts-fests", "Arts fests"),
    ("Cultural", "cultural-events", "Cultural events"),
    ("Sports meet", "sports-meets", "Sports meets"),
    ("Seminar / talk", "seminars-and-talks", "Seminars & talks"),
    ("Other", "other-events", "Other events"),
]
DISTRICTS = ["Thiruvananthapuram", "Kollam", "Pathanamthitta", "Alappuzha", "Kottayam", "Idukki", "Ernakulam",
             "Thrissur", "Palakkad", "Malappuram", "Kozhikode", "Wayanad", "Kannur", "Kasaragod"]

e = lambda s: html.escape(str(s if s is not None else ""), quote=True)
today = (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) + dt.timedelta(hours=5, minutes=30)).date().isoformat()


def slugify(s):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", s.lower())).strip("-")[:70]


def fetch_events():
    url = f"https://firestore.googleapis.com/v1/projects/{PROJECT}/databases/(default)/documents:runQuery?key={API_KEY}"
    body = {"structuredQuery": {"from": [{"collectionId": "events"}],
                                "where": {"fieldFilter": {"field": {"fieldPath": "status"}, "op": "EQUAL",
                                                          "value": {"stringValue": "approved"}}}}}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        rows = json.load(r)
    out = []
    for row in rows:
        d = row.get("document")
        if not d:
            continue
        f = {k: next(iter(v.values())) for k, v in d.get("fields", {}).items()}
        f["id"] = d["name"].rsplit("/", 1)[1]
        out.append(f)
    return out


def load_events():
    if len(sys.argv) > 1:
        return json.load(open(sys.argv[1]))
    return fetch_events()


COLLEGES = {c["id"]: c for c in json.load(open(os.path.join(ROOT, "data", "colleges.json")))}


def fmt_day(iso, wd=True):
    d = dt.date.fromisoformat(iso)
    return d.strftime(("%a, " if wd else "") + "%-d %b %Y")


def fmt_range(ev):
    s, t = ev["start"], ev.get("end") or ev["start"]
    if s == t:
        return fmt_day(s)
    a, b = dt.date.fromisoformat(s), dt.date.fromisoformat(t)
    if a.year == b.year and a.month == b.month:
        return f"{a.strftime('%a %-d')} – {b.strftime('%a %-d %b %Y')}"
    return f"{fmt_day(s)} – {fmt_day(t)}"


def page(title, desc, body, path, hero="", script="", head="", noindex=False):
    url = SITE + path
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}">
{'<meta name="robots" content="noindex, follow">' if noindex else ''}
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(url)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="KTU Events">
<meta property="og:image" content="{SITE}/assets/og.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap">
<meta name="theme-color" content="#1b0b33">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="manifest" href="/assets/site.webmanifest">
<link rel="stylesheet" href="/assets/style.css?v={V}">
{head}
</head>
<body>
<header class="top">
  <div class="wrap bar">
    <a class="brand" href="/"><img class="logo-img" src="/assets/logo.svg" width="40" height="40" alt=""><span>KTU Events<small>by KTUNotes</small></span></a>
    <nav><a href="/">Upcoming</a><a href="/hackathons">Hackathons</a><a href="/tech-fests">Tech fests</a><a href="/workshops">Workshops</a><a href="/post">Post an event</a><a class="nav-ext" href="{CAMPUS}/">Colleges</a><a class="nav-ext" href="https://ktunotes.in/">KTU Notes</a><span id="account"></span></nav>
  </div>
  {hero}
</header>
<main class="wrap">
{body}
</main>
<footer>
  <div class="wrap">
    <span>© {today[:4]} KTUNotes · Events are posted by verified students of each college and checked before they appear. Always confirm dates on the organiser's page. Not affiliated with KTU or any college.</span>
    <span><a href="/">Upcoming events</a> · {' · '.join(f'<a href="/{s}">{e(n)}</a>' for _, s, n in KINDS[:4])} · <a href="{CAMPUS}/">KTU Campus</a> · <a href="https://ktunotes.in/">ktunotes.in</a></span>
  </div>
</footer>
<nav class="tabbar" aria-label="Sections">{tabbar(path)}</nav>
<script type="module" src="/assets/app.js"></script>
{script}
</body>
</html>
"""


TABS = [("/", "🏠", "Upcoming"), ("/hackathons", "💻", "Hackathons"), ("/tech-fests", "🚀", "Tech fests"),
        ("/workshops", "🛠️", "Workshops"), ("/post", "➕", "Post")]


def tabbar(path):
    return "".join(f'<a href="{u}"{" class=\"on\" aria-current=\"page\"" if u == path else ""}><i>{ic}</i><span>{n}</span></a>' for u, ic, n in TABS)


def clip(t, n):
    t = " ".join(str(t).split())
    return t if len(t) <= n else t[:n - 1].rsplit(" ", 1)[0].rstrip(",.;:—-") + "…"


def short_title(title, college):
    """Event page title within ~65 characters: drop the college, then the suffix, before cutting words."""
    for t in (f"{title} — {college} | KTU Events", f"{title} | KTU Events", title):
        if len(t) <= 65:
            return t
    return clip(title, 65)


def hero(crumb, h1, sub):
    return f'<div class="wrap hero"><div class="crumbs">{crumb}</div><h1>{e(h1)}</h1><p>{e(sub)}</p></div>'


def college_of(ev):
    return COLLEGES.get(ev.get("college"), {})


def ev_path(ev):
    return f"/e/{ev['slug']}"


def _words(t):
    import re as _re
    return {w for w in _re.findall(r"[a-z']{4,}", t.lower().replace("govt", "government"))}


def same_place(venue, college):
    """True when the venue is just the college's own name (maybe with its town)."""
    v, c = _words(venue), _words(college)
    return bool(v) and len(v & c) / len(v) >= 0.6


def card(ev, link=True):
    c = college_of(ev)
    d = dt.date.fromisoformat(ev["start"])
    title = f'<a href="{ev_path(ev)}">{e(ev["title"])}</a>' if link else e(ev["title"])
    venue = ev.get("venue") or ""
    if venue and c and same_place(venue, c.get("name", "")):
        venue = ""  # the venue just repeats the college name
    where = " · ".join(x for x in [f'<a href="{CAMPUS}/{e(ev["college"])}">{e(c.get("name", ""))}</a>' if c else "",
                                    e(venue), e(c.get("district", "")) if c.get("district", "").lower() not in venue.lower() else ""] if x)
    desc = ev.get("desc", "")
    short = desc if len(desc) <= 220 else desc[:217].rsplit(" ", 1)[0] + "…"
    return f"""<article class="ev" data-end="{e(ev.get('end') or ev['start'])}" data-kind="{e(ev['kind'])}" data-dist="{e(c.get('district', ''))}">
  <div class="ev-date"><em>{d.strftime('%a')}</em><b>{d.day}</b><span>{d.strftime('%b')}</span></div>
  <div class="ev-main">
    <div class="tags"><span class="tag kind">{KIND_ICON.get(ev['kind'], '✨')} {e(ev['kind'])}</span><span class="tag code">{e(ev.get('mode', ''))}</span></div>
    <h3>{title}</h3>
    <div class="meta"><span class="m-when">📅 {fmt_range(ev)}</span>{f'<span class="m-where">📍 {where}</span>' if where else ''}</div>
    <p>{e(short)}</p>
    {f'<a class="btn btn-sm" href="{e(ev["link"])}" target="_blank" rel="noopener nofollow ugc">Details / register ↗</a>' if ev.get('link') else ''}
  </div>
</article>"""


def listing(evs, empty, attrs=""):
    up = sorted([x for x in evs if (x.get("end") or x["start"]) >= today], key=lambda x: (x["start"], x["title"]))
    past = sorted([x for x in evs if (x.get("end") or x["start"]) < today], key=lambda x: x["start"], reverse=True)
    h = f'<p class="count" id="ecount">{len(up)} upcoming event{"" if len(up) == 1 else "s"}</p>'
    h += f'<div class="panel" id="elist"{attrs}>' + ("".join(card(x) for x in up) or f'<p class="empty">{empty}</p>') + "</div>"
    if past:
        h += f'<details class="past"><summary>Past events ({len(past)})</summary><div class="panel">{"".join(card(x) for x in past[:60])}</div></details>'
    return h, up


def event_jsonld(ev):
    c = college_of(ev)
    mode = {"On campus": "OfflineEventAttendanceMode", "Online": "OnlineEventAttendanceMode",
            "Hybrid": "MixedEventAttendanceMode"}.get(ev.get("mode"), "OfflineEventAttendanceMode")
    place = {"@type": "Place", "name": ev.get("venue") or c.get("name", ""),
             "address": {"@type": "PostalAddress", "addressLocality": c.get("place", ""),
                         "addressRegion": "Kerala", "addressCountry": "IN"}}
    j = {"@context": "https://schema.org", "@type": "Event", "name": ev["title"],
         "startDate": ev["start"], "endDate": ev.get("end") or ev["start"],
         "eventAttendanceMode": "https://schema.org/" + mode, "eventStatus": "https://schema.org/EventScheduled",
         "description": ev.get("desc", ""), "url": SITE + ev_path(ev),
         "organizer": {"@type": "Organization", "name": c.get("name", "KTU college"), "url": f"{CAMPUS}/{ev['college']}"}}
    if mode == "OnlineEventAttendanceMode":
        j["location"] = {"@type": "VirtualLocation", "url": ev.get("link") or SITE + ev_path(ev)}
    elif mode == "MixedEventAttendanceMode":
        j["location"] = [place, {"@type": "VirtualLocation", "url": ev.get("link") or SITE + ev_path(ev)}]
    else:
        j["location"] = place
    if ev.get("link"):
        j["offers"] = {"@type": "Offer", "url": ev["link"], "availability": "https://schema.org/InStock"}
    return '<script type="application/ld+json">' + json.dumps(j, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def write(path, text):
    full = os.path.join(OUT, path.lstrip("/"))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8").write(text)


def filters_html(show_kind=True, show_dist=True):
    k = '<select id="ekind" aria-label="Event type"><option value="">All types</option>' + "".join(f"<option>{e(x)}</option>" for x, _, _ in KINDS) + "</select>" if show_kind else ""
    d = '<select id="edist" aria-label="District"><option value="">All districts</option>' + "".join(f"<option>{x}</option>" for x in DISTRICTS) + "</select>" if show_dist else ""
    return f'<div class="filters f-events">{k}{d}<a class="btn btn-sm f-btn" href="/post">+ Post your college\'s event</a></div>'


def main():
    evs = [x for x in load_events() if x.get("start") and x.get("title") and x.get("college") in COLLEGES]
    for x in evs:
        x["slug"] = f"{slugify(x['title'])}-{x['id'][:6].lower()}"
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(OUT, "assets"))
    shutil.copytree(os.path.join(ROOT, "data"), os.path.join(OUT, "data"))
    for f in ["event.html", "post.html", "admin.html", "404.html"]:
        src = os.path.join(ROOT, "pages", f)
        write(f, page(*json.load(open(src + ".json")), path="/" + f[:-5] if f != "404.html" else "/404",
                      body=open(src).read(), hero=hero('<a href="/">Events</a>', *json.load(open(src + ".hero.json"))),
                      script=f'<script type="module" src="/assets/{f[:-5]}.js?v={V}"></script>' if f != "404.html" else "",
                      noindex=f != "post.html"))
    urls = [("/", None)]

    # Home
    body, up = listing(evs, "No upcoming events listed yet. Are you a verified student? Post your college's fest, hackathon or workshop.")
    kinds_links = " ".join(f'<a class="chip kchip" data-kind="{e(k)}" href="/{s}"><i>{KIND_ICON[k]}</i>{e(n)}</a>' for k, s, n in KINDS)
    dist_links = " ".join(f'<a class="chip" href="/events-in-{slugify(d)}">{e(d)}</a>' for d in DISTRICTS)
    home = f"""<section class="sec">{filters_html()}{body}</section>
<section class="sec"><h2>Browse by type</h2><p class="chips">{kinds_links}</p>
<h2>Events by district</h2><p class="chips">{dist_links}</p></section>
<section class="sec panel"><h2>About KTU Events</h2>
<p>Tech fests, hackathons, workshops, arts and cultural fests at engineering colleges under APJ Abdul Kalam Technological University (KTU), Kerala, in one place. Events are posted by verified students of each college and checked before they're published. College details, reviews and KEAM cut-offs are on <a href="{CAMPUS}/">KTU Campus</a>; notes, question papers and the exam timetable are on <a href="https://ktunotes.in/">KTUNotes</a>.</p></section>"""
    nxt = ", ".join(x["title"] for x in up[:3])
    write("index.html", page(f"KTU Events {int(today[:4]) + (today[5:7] >= '11')} — Tech Fests & Hackathons in Kerala",
                             ("Upcoming tech fests, hackathons and workshops at KTU engineering colleges in Kerala" + (f": {nxt}." if nxt else ".") + " Dates, venues and registration links.")[:300],
                             home, "/", hero=hero("Home", "Events at KTU colleges", "Tech fests, hackathons, workshops and cultural fests at Kerala engineering colleges, posted by verified students"),
                             script=f'<script type="module" src="/assets/list.js?v={V}"></script>'))

    # Kind pages
    for kind, slug, name in KINDS:
        sub = [x for x in evs if x["kind"] == kind]
        body, up = listing(sub, f"No upcoming {name.lower()} listed right now.", f' data-kind="{e(kind)}"')
        write(f"{slug}.html", page(f"{name} at KTU Colleges {today[:4]}–{str(int(today[:4]) + 1)[2:]} | KTU Events",
                                   f"Upcoming {name.lower()} at KTU engineering colleges in Kerala, with dates, venues and registration links.",
                                   f'<section class="sec">{filters_html(show_kind=False)}{body}</section>', f"/{slug}",
                                   hero=hero('<a href="/">Events</a> › ' + e(name), f"{name} at KTU colleges", f"Upcoming {name.lower()} at engineering colleges in Kerala"),
                                   script=f'<script type="module" src="/assets/list.js?v={V}"></script>', noindex=not up))
        if up:
            urls.append((f"/{slug}", None))

    # District pages
    for d in DISTRICTS:
        sub = [x for x in evs if college_of(x).get("district") == d]
        body, up = listing(sub, f"No upcoming events at colleges in {d} listed right now.", f' data-dist="{e(d)}"')
        slug = f"events-in-{slugify(d)}"
        write(f"{slug}.html", page(f"College Events in {d} — Fests & Hackathons",
                                   f"Upcoming tech fests, hackathons and workshops at KTU engineering colleges in {d}, Kerala.",
                                   f'<section class="sec">{filters_html(show_dist=False)}{body}</section>', f"/{slug}",
                                   hero=hero('<a href="/">Events</a> › ' + e(d), f"Events in {d}", f"Fests, hackathons and workshops at engineering colleges in {d}"),
                                   script=f'<script type="module" src="/assets/list.js?v={V}"></script>', noindex=not up))
        if up:
            urls.append((f"/{slug}", None))

    # Event pages
    for x in evs:
        c = college_of(x)
        ended = (x.get("end") or x["start"]) < today
        others = sorted([y for y in evs if y is not x and (y.get("end") or y["start"]) >= today], key=lambda y: y["start"])[:4]
        body = f"""<section class="sec">{'<p class="note">This event has ended.</p>' if ended else ''}
<div class="panel ev-full" data-kind="{e(x['kind'])}">
  <div class="tags"><span class="tag kind">{KIND_ICON.get(x['kind'], '✨')} {e(x['kind'])}</span><span class="tag code">{e(x.get('mode', ''))}</span></div>
  <dl class="facts">
    <dt>When</dt><dd>{fmt_range(x)}</dd>
    <dt>College</dt><dd>{f'<a href="{CAMPUS}/{e(x["college"])}">{e(c.get("name"))}</a>, {e(c.get("place"))}' if c else ''}</dd>
    {f'<dt>Venue</dt><dd>{e(x["venue"])}</dd>' if x.get('venue') else ''}
    <dt>District</dt><dd><a href="/events-in-{slugify(c.get('district', ''))}">{e(c.get('district', ''))}</a></dd>
  </dl>
  <div class="ev-desc">{''.join(f'<p>{e(p)}</p>' for p in re.split(r'\n{2,}|\r?\n', x.get('desc', '')) if p.strip())}</div>
  {f'<p><a class="btn" href="{e(x["link"])}" target="_blank" rel="noopener nofollow ugc">Details / register on the organiser\'s page ↗</a></p>' if x.get('link') else ''}
  <p class="meta">Posted on KTU Events after review. Dates and fees can change — always check the organiser's page before you go.</p>
</div></section>
{f'<section class="sec"><h2>More upcoming events</h2><div class="panel ev-grid">{"".join(card(y) for y in others)}</div></section>' if others else ''}"""
        desc = clip(f"{x['title']}: {x['kind'].lower()} at {c.get('name', 'a KTU college')}, {fmt_range(x)}. " + x.get("desc", ""), 158)
        write(f"e/{x['slug']}.html", page(short_title(x['title'], c.get('name', '')), desc, body, ev_path(x),
                                          hero=hero(f'<a href="/">Events</a> › <a href="/{dict((k, s) for k, s, _ in KINDS).get(x["kind"], "other-events")}">{e(x["kind"])}</a>', x["title"], f"{x['kind']} · {c.get('name', '')} · {fmt_range(x)}"),
                                          head=event_jsonld(x), noindex=ended))
        if not ended:
            urls.append((ev_path(x), x.get("updated") or None))

    urls.append(("/post", None))
    # Live data for the list pages: events approved after this build are fetched in the browser.
    write("data/built.json", json.dumps({"built": dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).isoformat() + "Z", "ids": [x["id"] for x in evs],
                                         "slugs": {x["id"]: x["slug"] for x in evs}}, separators=(",", ":")))
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"  <url><loc>{SITE}{u}</loc><lastmod>{today}</lastmod></url>\n" for u, _ in urls) + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nDisallow: /admin\nDisallow: /event$\nDisallow: /event.html\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    write("CNAME", "events.ktunotes.in\n")
    write(".nojekyll", "")
    print(f"built {len(evs)} events, {len(urls)} sitemap urls")


if __name__ == "__main__":
    main()
