# events.ktunotes.in

Tech fests, hackathons and workshops at KTU engineering colleges. Static site, built from the approved
events in Firestore (project `ktunotes-app`, collection `events` — shared with campus.ktunotes.in).

- `tools/build.py` writes the site into `_site/`; GitHub Actions runs it daily, on push, and by hand.
- `pages/` holds the bodies of post / admin / event / 404; `assets/` the CSS and JS.
- Verified students post at `/post`; admins approve or add events at `/admin`.
