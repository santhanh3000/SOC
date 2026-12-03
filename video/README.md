# OwlSOC — product demo video (Remotion)

A ~56-second branded product demo that mirrors the **real OwlSOC app flow** on **synthetic,
clearly-labelled data**. Built with [Remotion](https://remotion.dev). For the website hero / demo
section.

> **There are two videos in this project.**
> 1. **Demo** (`Demo` / `DemoClean`) — the motion-graphics product demo described next.
> 2. **Tour** (`Tour` / `TourClean`) — a **guided cursor walkthrough over the REAL captured app
>    screens**: a human-feeling cursor moving through the actual UI. See
>    **[Guided cursor tour](#guided-cursor-tour--real-screen-walkthrough)** near the bottom.

## The arc (5 componentised scenes)

| # | Scene | File | What it shows |
|---|---|---|---|
| 1 | **Problem** | `src/scenes/Problem.tsx` | A flood of alerts — more than any team can investigate. |
| 2 | **Connect** | `src/scenes/Connect.tsx` | Read-only connectors into Sentinel, Defender & AWS — no agents, minutes to set up. |
| 3 | **Investigate** | `src/scenes/Investigate.tsx` | The showpiece: an alert → an analyst-grade investigation. Plain-language verdict + confidence, transparent triage signals, evidence-linked timeline, MITRE ATT&CK, recommended actions — laid out exactly like the real case page. |
| 4 | **Approve** | `src/scenes/Approve.tsx` | Human-in-the-loop: a recommended action is **approved by a person** (one click) → status flips → immutably audited. The second action stays pending. |
| 5 | **CTA** | `src/scenes/CTA.tsx` | Payoff + "Start your 30-day refundable pilot → owlsoc.com". |

Captions (burned-in for muted autoplay) live in `src/captions.ts`. Scene timing is in
`src/timeline.ts`. Brand tokens are copied verbatim from the app in `src/theme.ts`.

## Honesty (it's a security product)

- **Synthetic data only**, labelled *"Illustrative scenario · synthetic data"* on every in-app
  frame. Addresses use the reserved `.example` domain; IPs use the `203.0.113.0/24` /
  `198.51.100.0/24` documentation ranges. No real tenant/customer data, no secrets.
- **Defensible claims only** — no "100%", no "never misses". The payoff ("from alert to
  analyst-grade investigation in minutes, 24/7") is a product *characteristic*, not a measured SLA.
- The screens match the real app's **layout, severity styling (colour + glyph + label), and output
  structure** — it's an honest depiction, not an imagined one.

## Edit the copy / data

Everything text/data is in plain props/strings:

- **Narration + captions:** `src/captions.ts` (global ms timings).
- **The synthetic case:** `src/scenes/Investigate.tsx` + `src/scenes/Approve.tsx`.
- **Connectors / claims / CTA:** `src/scenes/Connect.tsx` / `src/scenes/CTA.tsx`.
- **Scene lengths:** `src/timeline.ts` (frames; 30 fps).

Preview live while editing: `npm run dev` (Remotion Studio).

## Render

```bash
cd video
npm install                 # first time

npm run render              # → out/owlsoc-demo.mp4        (1080p, burned-in captions — the hero file)
npm run render:clean        # → out/owlsoc-demo-clean.mp4  (no captions; for click-to-play with sound, or your own caption track)
npm run poster              # → out/owlsoc-poster.png      (poster/fallback image; frame 1080 = the investigation)
```

Both compositions are **1920×1080 @ 30fps, H.264 MP4**.

### A smaller, web-optimised hero file (recommended)

The default MP4 is high quality but a bit large for a hero autoplay. Re-encode a lean,
fast-start version with FFmpeg:

```bash
# ~Compact hero loop (muted, fast-start, web-tuned). Adjust -crf (higher = smaller).
ffmpeg -i out/owlsoc-demo.mp4 -an -movflags +faststart \
  -vf "scale=1920:-2" -c:v libx264 -preset slow -crf 24 -pix_fmt yuv420p \
  out/owlsoc-demo-web.mp4

# Optional WebM (smaller again, for browsers that prefer it):
ffmpeg -i out/owlsoc-demo.mp4 -an -c:v libvpx-vp9 -b:v 0 -crf 34 out/owlsoc-demo-web.webm
```

`-an` strips audio (there is no voiceover; captions carry the message — ideal for muted autoplay).
`+faststart` moves the moov atom to the front so the browser can start playing before the full
download.

## Embed it on the website (separate repo)

Copy these into the website's `public/` (or asset host / CDN):

- `out/owlsoc-demo-web.mp4` (and optionally `.webm`)
- `out/owlsoc-poster.png` → e.g. `owlsoc-poster.jpg` (export a JP, ~150–250 KB, for a fast first paint)

### Option A — Hero: muted autoplay loop (highest conversion for a "show, don't tell" hero)

```html
<video
  class="owlsoc-hero-video"
  autoplay muted loop playsinline preload="metadata"
  poster="/owlsoc-poster.jpg"
  aria-label="OwlSOC product demo">
  <source src="/owlsoc-demo-web.webm" type="video/webm" />
  <source src="/owlsoc-demo-web.mp4" type="video/mp4" />
</video>
```

The captions are **burned in**, so the message lands with the sound off — which is how most hero
videos are watched. `muted` + `playsinline` are required for autoplay on mobile Safari/Chrome.

### Option B — Click-to-play demo section (lets the buyer choose to watch)

Use the **clean** file (`owlsoc-demo-clean.mp4`) with native controls and the poster as the
click target, so the page stays light until they engage:

```html
<video controls preload="none" poster="/owlsoc-poster.jpg" playsinline
       src="/owlsoc-demo-clean.mp4" class="owlsoc-demo-video"></video>
```

**Recommendation:** Option A in the hero (muted autoplay, burned captions, ~the web-optimised file)
for conversion; Option B lower on the page for buyers who want the full, deliberate watch. Either
way ship the **poster** so there's an instant, branded first frame before the video loads.

> The website is a **separate repository** — this build produces the files; copy them across and add
> one of the snippets above. Keep the on-site claims consistent with the video and the live demo.

---

# Guided cursor tour — real-screen walkthrough

`Tour` / `TourClean` — a ~58-second product tour where a **human-feeling cursor moves through the
REAL OwlSOC interface**. Unlike the Demo (re-drawn motion graphics), every backdrop here is an
actual high-resolution screenshot of the running app; only the cursor, the scroll, a focus
spotlight, and the approval confirmation are animated on top. This is the higher-fidelity option for
an in-app / "see it work" showcase.

## The arc (6 stops over the real UI)

| # | Stop | Real screen | What the cursor does |
|---|------|-------------|----------------------|
| 1 | **Overview** | `/overview` | Reads the priority counters, connector health, the "needs attention" P1s → clicks **Cases**. |
| 2 | **Case list** | `/cases` | Reads the top **P1** row (priority · severity · status) → clicks the title. |
| 3 | **Investigation** | `/cases/:id` | Walks the case as it scrolls: plain-language verdict → transparent triage scoring (`severity_high +50`, `privileged_identity +20`) → evidence + **source-finding IDs to pivot** (`SA-TP05a/b`). |
| 4 | **Human approval** | (same page) | Settles on **Approve** for `revoke_session`, clicks → the row flips to **✓ approved**, an **action-trail** line records who/what/when; the second action stays **pending**. |
| 5 | **Breadth** | `/sources`, `/response-settings` | Glances at connector health, then the **AI-investigation toggle** (per-tenant), email routing, residency, audit export. |
| 6 | **End card** | brand | "Investigates every alert in under two minutes — you stay in control." + pilot CTA → owlsoc.com. |

## The cursor is the whole point (how it's kept human)

A fake cursor looks *worse* than clean motion graphics the moment it moves like a robot. The engine
in [`src/tour/cursor.ts`](src/tour/cursor.ts) drives it like a hand:

- **ease-in-out per move** — accelerates off the mark, decelerates into a soft landing (never
  constant-velocity straight lines);
- **variable speed** — every move has its own duration, so the pace is never metronomic;
- **micro-pauses / dwell** — it rests on a thing and lets you read it before acting;
- **settle-then-click** — it arrives, sits ~200 ms, *then* presses (a slight overshoot-and-settle on
  click moves);
- **press dip + ripple** — a real click animation, not a teleport;
- **faint idle drift** — even a "still" cursor breathes (a couple of px, two out-of-phase sines).

A **spotlight follows the cursor** ([`Screen.tsx` → `Spotlight`](src/tour/Screen.tsx)): the real
screen stays underneath, but everything except the section being read is dimmed — premium tour feel,
and it keeps the eye on what matters.

## Honesty note — this is the deterministic (no-AI-key) tier

The backdrops are captured from the app running in **REPLAY_MODE with no Anthropic API key** (per the
build rule: *no API calls*). In that tier the case page's **AI investigation** and **AI
recommended-actions** panels are intentionally empty ("No automated investigation was attached") —
because producing them is exactly what needs the API. So the tour deliberately:

- **walks only the genuinely populated, real sections** — plain-language verdict, transparent triage
  scoring, evidence + pivot IDs, and the human-approval gate;
- **never dwells on or captions the empty AI panels** (the spotlight passes them in transit);
- **explains them truthfully** on the settings screen — AI investigation is an **operator-enabled,
  per-tenant switch**, off here, so triage stays deterministic.

Nothing is faked. If you want the **AI investigation timeline + MITRE ATT&CK populated on screen**,
re-capture the frames against the **AI tier** (`frames:tour` with a key configured — that *does* make
API calls), or keep the **Demo** video (which depicts that output structure as motion graphics).

## Build it

```bash
cd video
# 1) Capture the real screens + exact element coordinates (needs the local app running:
#    `uv run python -m scripts.run_local`, signed-in seeds incl. approver@acme.demo).
npm run frames:tour          # → public/frames/*.png + targets.json  (drives portal/scripts/capture-tour-frames.mjs)

# 2) Render
npm run render:tour          # → out/owlsoc-tour.mp4        (1080p, burned-in captions — the hero file)
npm run render:tour:clean    # → out/owlsoc-tour-clean.mp4  (no captions)
npm run poster:tour          # → out/owlsoc-tour-poster.png
```

`public/frames/` is **synthetic-data screenshots of the local demo** — safe to keep. Re-run
`frames:tour` only if the UI changes; the coordinates in `targets.json` are what the cursor aims at,
so a layout change means re-capture.

### Web-optimised + poster (same recipe as the Demo)

```bash
ffmpeg -i out/owlsoc-tour.mp4 -an -movflags +faststart -vf "scale=1920:-2" \
  -c:v libx264 -preset slow -crf 24 -pix_fmt yuv420p out/owlsoc-tour-web.mp4   # ~4 MB
ffmpeg -i out/owlsoc-tour-poster.png -q:v 3 out/owlsoc-tour-poster.jpg          # ~120 KB
```

Embed exactly like the Demo (Option A muted-autoplay hero with `owlsoc-tour-web.mp4` +
`owlsoc-tour-poster.jpg`, or Option B click-to-play with `owlsoc-tour-clean.mp4`).

## Trade-off vs. a real screen recording

The *most* realistic version of this is an **actual screen recording of the running app** (a real OS
cursor), optionally polished in Remotion. We built the Remotion guided-cursor version instead because
it is **deterministic and re-renderable** (no take-management; re-render after any copy/timing tweak),
**pixel-clean at 1080p**, and **caption-perfect for muted autoplay**. The honest cost: the cursor is
*simulated*, not a literal recording — extremely close, but a discerning eye knows the difference, and
state changes (like the approval) are composited rather than driven by the live app.

If you'd prefer the literal article: record `scripts.run_local` with a screen capturer (e.g. macOS
ScreenCapture / [Screen Studio](https://screen.studio) for buttery cursor smoothing) following the
same 6-stop script above, then drop the clip onto the brand end-card in Remotion. Say the word and I
can produce a shot-list/storyboard for that path.
