# OwlSOC — promotion & AI-visibility playbook

Produced by a research swarm (three parallel agents: distribution channels, AI citability,
topic demand), 29 June 2026. Everything here is filtered through one constraint: **OwlSOC has
no customers, no funding and no certifications yet, and has committed to strict honesty.**
Nothing in this plan requires an invented statistic, a fake review, or a claim the product
cannot back.

---

## The three findings that should drive everything

**1. You cannot win the "AI SOC" category on volume.** There are 100+ vendors; the leaders
(Dropzone, Prophet, Radiant, 7AI, Torq, plus Microsoft's own Security Copilot) are
venture-backed and outspending you infinitely. Any tactic that amounts to shouting "AI SOC"
louder files you as vendor #101.

**2. Your buyers are hostile to outreach.** CISOs report ~60 cold approaches a week; LinkedIn
reply rates have collapsed. With an ICP this small and gossipy, spam is not merely
ineffective — it burns the name permanently.

**3. Therefore: honesty is the strategy, not a handicap.** The three things every funded
competitor structurally *cannot* say are exactly what OwlSOC is:

- **It does not auto-contain. A human approves.** (Everyone else sells autonomy.)
- **The verdict is hedged** — "likely", "uncertain — needs review". (Everyone else sells certainty.)
- **£495/month, 30-day fully refundable.** (Everyone else sells £50k+ enterprise contracts.)

In a category drowning in AI hype, calibrated honesty is the differentiator. Lead with it
everywhere.

---

## Do this first (next 30 days, in order)

1. **Create the off-site entity** — LinkedIn company page, Crunchbase, GitHub org. *(See §2 —
   this is the single biggest lever for AI visibility and it is currently missing entirely.)*
2. **Verify in Bing Webmaster Tools + enable IndexNow.** ChatGPT retrieves via the Bing index.
   A page Bing has not indexed **cannot** be cited by ChatGPT. Import from Search Console; an
   afternoon's work.
3. **Check Vercel is not blocking AI bots at the firewall.** Vercel has a "Block AI Bots"
   toggle that operates *above* robots.txt. If it is on, our allowlist is irrelevant and we are
   invisible. Five-minute check, very bad failure mode.
4. **Publish 3 lab investigation write-ups — including one where OwlSOC got it wrong.** This is
   the honest substitute for case studies (see §3).
5. **Buy Cyber Essentials (~£440+VAT).** The cheap, honest, UK-recognised answer to "are you
   SOC 2?". Do not imply it is equivalent.
6. **Apply to Cyber Runway** (Plexal/DSIT — free, no equity, no fee).
7. **Contribute 2–3 detections to the `Azure/Azure-Sentinel` GitHub repo.** Free, lands in
   Microsoft's own template gallery in ~2 weeks, in front of exactly our ICP.

---

## 1. What was already done in this repo

- ✅ **Blog shipped** — `/blog/` with three launch posts (see §3).
- ✅ **AI crawler allowlist** in `app/robots.ts` — explicitly allows GPTBot, OAI-SearchBot,
  ClaudeBot, Claude-SearchBot, PerplexityBot, Google-Extended, CCBot and others. It duplicates
  the `*` rule on purpose, to document intent so a future edit doesn't quietly make us invisible.
- ✅ **BlogPosting schema** with `datePublished`/`dateModified`, plus BreadcrumbList and FAQPage.
- ✅ Sitemap and `llms.txt` updated with the blog.

**Deliberately NOT done, on the evidence:**

- ❌ **No new schema types.** Google states plainly: *"there's no special schema.org structured
  data that you need to add"* for AI features. The one controlled experiment found AI platforms
  did not retrieve information placed only in schema. What we have is enough.
- ❌ **No `llms.txt` investment.** Google's John Mueller: *"comparable to the keywords meta
  tag."* A study of ~38,000 domains found **97% received zero requests for the file.** We keep
  ours because it costs nothing and has option value. **Expect nothing from it. Never pay
  anyone to "optimise" it.**

---

## 2. The actual lever: exist off your own domain

This is the finding to internalise. Ahrefs studied 75,000 brands against AI Overview
visibility:

| Factor | Correlation |
|---|---|
| **Branded web mentions (linked *or unlinked*)** | **0.664** |
| Branded search volume | 0.392 |
| Domain Rating | 0.326 |
| **Backlinks** | **0.218** |

**Mentions of your name on other people's sites correlate ~3× more strongly with AI visibility
than backlinks.** Seer Interactive (300k+ keywords) independently found backlink impact "weak
or even neutral". AirOps found **85% of brand mentions in AI answers come from third-party
pages, not owned domains.**

The mechanism: an LLM's model of "what is OwlSOC" is built from co-occurrence statistics across
the whole web. Your own site is a single, self-interested document. It contributes almost
nothing. **AI doesn't recommend OwlSOC because AI has never heard of OwlSOC — and it won't
until other people write the name down.**

### Do, in this order

1. **LinkedIn company page** (top-3 most-cited domain across every AI engine). Founder's
   personal profile must list OwlSOC as current company — that links Person → Organization.
2. **Companies House** — free, authoritative, third-party proof of legal existence. The
   strongest "real company" signal available to a pre-revenue startup.
3. **Crunchbase** — free basic profile; widely scraped into entity databases.
4. **GitHub org** — even one useful public repo (Sentinel KQL pack, ATT&CK mapping utility).
5. **YouTube** — upload the existing product tour with a real title and an **accurate
   transcript** (that transcript is the text AI systems read). YouTube is the #2 most-cited domain.
6. **Then wire `sameAs`** into `ORGANIZATION_JSONLD` in `lib/schema.ts`. It is currently empty
   with the comment *"OwlSOC has no live external profiles yet"* — that comment is the problem
   statement. `sameAs` is the one bit of schema that does real work: it collapses scattered
   profiles into one Knowledge Graph node.

Keep every fact byte-identical across profiles (name, one-liner, URL, founding year, location).
Inconsistent entity data is what prevents resolution.

**Do not** attempt a Wikipedia article — a pre-revenue startup fails notability, it gets
deleted, and trying flags you as a self-promoter.

### Get into the "Top AI SOC tools" roundups

When someone asks ChatGPT "what's a good AI SOC for Sentinel", it fans out, hits roundups
(Intezer, D3, UnderDefense, Panther…) and reads off the names inside. **OwlSOC is in none of
them — that is precisely why no AI recommends us.**

Most of those roundups are competitor-published; skip them. Go after **neutral** outlets:
UK security press, MSP/MSSP trade press, independent analysts, newsletters. **The UK angle is
the wedge** — nobody's roundup covers "AI SOC for UK SMEs on Sentinel, founder-led, £495
refundable pilot".

---

## 3. Content: the "honest AI SOC" cluster

Three posts are live. They form a cluster **no competitor with an auto-remediation product can
publish**, because each one argues against their own sales pitch:

| Post | Angle |
|---|---|
| `/blog/autonomous-soc-human-approval/` | We built an AI SOC and deliberately gave it no write access |
| `/blog/24-7-security-coverage-small-team/` | Nobody is watching at 3am — the four honest options |
| `/blog/soc-2-alert-triage-evidence/` | Your auditor will sample 25 alerts. Can you show what you checked? |

Written to the citability rules that have actual evidence behind them (Princeton/Georgia
Tech/AI2 GEO paper, KDD 2024, 10k queries): **quoting a named source (+41%)**, **statistics
(+31%)**, **citing sources inline (+28%)** — and **keyword stuffing measurably *hurts*
(−10%)**. Every post opens with a self-contained lede that fully answers the target question,
because that is the paragraph an assistant lifts.

### Next posts (ranked, from the research)

1. **Run your own AI SOC bake-off: a 14-day evaluation protocol** — ship it with a downloadable
   scoring sheet. Highest commercial intent on the list; tools earn links, opinions don't.
2. **Read-only by default: what permissions an AI SOC should actually ask for** — publish the
   exact Sentinel role, Defender permissions and AWS IAM JSON. Nobody publishes this because
   most vendors don't want the scrutiny. Pre-empts the #1 objection.
3. **"Uncertain" is a valid verdict: why AI confidence scores in security are miscalibrated** —
   the highest-moat post available to us.
4. **AI triage does not fix a noisy detection rule** — a peace offering to detection engineers,
   who are hostile to AI SOC marketing and are link-rich.
5. **How to read an AI investigation and catch it when it's wrong** — a reviewer's checklist;
   teaches readers to be adversarial toward our own output.

### The unique-data play (highest-value single piece)

`llms.txt` already says each release is tested against a fixed set of real-world attack
scenarios. **That is a benchmark — publish it.** A public, versioned, honestly-caveated page:
*"The OwlSOC evaluation set: the attack scenarios we test every release against, our
methodology, and our results including failures."* Put it on GitHub too. Nobody in the category
has published an honest, reproducible eval set. It is novel, inherently citable, and it is
link-bait and press-bait for the roundup outreach above. **Keep the existing caveat** ("a
defined test set, not a guarantee about any specific environment") — that caveat is a
credibility asset.

---

## 4. Channels, ranked

1. **Build-in-public investigation write-ups** *(the foundation for everything else)* — run
   OwlSOC against public/lab attack data (Sentinel Training Lab, Atomic Red Team) and publish
   the raw output: the timeline, the pivot IDs, the MITRE mapping, the hedged verdict. **Publish
   the failures too.** One honest failure post is worth ten feature posts to this audience.
   *Label lab data as lab data, every time, prominently.*
2. **Replace the pilot paywall with a genuinely free "first 20 alerts" report.** Every channel
   below dies on contact with "£495 to try it". Read-only + no agents = tiny objection budget.
   The £495 pilot becomes step two.
3. **Microsoft Sentinel community** — `Azure/Azure-Sentinel` GitHub PRs land in Microsoft's
   template gallery (~2 weeks) with a public contributor leaderboard. Unambiguously *giving*.
4. **Microsoft for Startups → Azure Marketplace** — free Azure credits fund the lab tenant;
   a marketplace listing lets buyers draw down existing Microsoft commitment, which is a
   *procurement* reason to pick us over a competitor.
5. **LinkedIn, content-led, zero cold DMs** — 3–4 posts/week, expect nothing for 8–12 weeks.
   Best formats: teardown of our own output; the failure post; **"we deliberately didn't build
   this"**; hedged numbers with methodology. Outbound only in the form of *asking for advice,
   not a meeting* — 10 of those beat 500 DMs.
6. **MSPs/MSSPs** (best-leveraged ICP — one owner = many environments): MSPGeek (free,
   Discord), Right of Boom, r/msp. **Disclose you're a vendor in your profile, lurk 60–90 days,
   answer questions, never pitch first.**
7. **Newsletters that are explicitly not pay-to-play** — tl;dr sec (states content is included
   "on its technical merits"), Detection Engineering Weekly, Latio Pulse ("nothing is pay to
   play"). Pitch the *research*, not the product.
8. **BSides / ISACA / ISC2 chapters** — CFPs welcome first-time speakers; **vendor pitches are
   explicitly rejected**. The talk that gets accepted: *"We tried to make an LLM produce
   evidence-linked, falsifiable triage. Here's where it hallucinated, and why we refuse to
   auto-contain."* The room is literally the ICP.
9. **Hacker News — not yet.** Show HN requires *"something people can play with"*; a landing
   page with a paywalled pilot is explicitly off-topic and will be flagged and mauled. Qualify
   first via the free tier or by open-sourcing a component. Never ask anyone to upvote.
10. **Directories** — G2/Capterra free listings are worth an hour for SEO/legitimacy, but need
    10+ reviews to matter and we have no customers. Product Hunt is makers, not security leads;
    low priority.

---

## 5. Things that would destroy us — do none of these

Ranked by how badly they end.

1. **Astroturfing** — alt accounts, sockpuppets, friends upvoting a Show HN (explicitly against
   HN rules). Our audience does forensics for a living. Unrecoverable.
2. **Fake, bought, incentivised or swapped reviews.**
3. **Invented customers, logos or "trusted by" walls.** We have none. Say so.
4. **Unsourced statistics** — "reduces alert fatigue 90%", "99% accuracy". The #1 thing that
   gets a security vendor publicly mocked, and the mockery is screenshot-able and permanent.
   *(The research explicitly flagged one circulating stat — "68–72% AI false-positive rates
   across 47 SOCs" — as having no traceable primary source. Do not cite it.)*
5. **Claiming or implying SOC 2 / ISO 27001.** Never let Cyber Essentials be read as equivalent.
6. **The word "autonomous."** It's false for OwlSOC *and* it's the cliché the market is sick of.
7. **Mass cold DM/email sequences** — plus UK PECR/GDPR exposure.
8. **Pitching in communities before earning standing.**
9. **Hidden text / "AI instructions" / prompt injection in pages.** Cloaking, actively detected,
   and we sell *security software*. Company-ending.
10. **Hiding that we're solo and pre-customer.** Disclosing it first is a strength; being caught
    concealing it is fatal.

---

## 6. The honest positioning paragraph (use everywhere)

> OwlSOC is an AI SOC for small teams already on Sentinel, Defender or AWS Security Hub. It
> connects read-only, no agents. On each alert it produces an evidence-linked timeline where
> every claim carries a pivot ID back to the origin log, a MITRE mapping, and a plain-language
> verdict — typically in under two minutes. The verdict is hedged on purpose: "likely true
> positive", "likely false positive", or "uncertain — needs review". It does not contain
> anything by itself. It recommends; you approve; it only ever executes on write scopes you
> explicitly granted. £495/month per environment, starting with a £495 30-day fully refundable
> pilot. We're a small UK team, we're pre-customer, and we're not SOC 2 certified yet — so we've
> built the thing to have the smallest possible blast radius while you evaluate whether to
> trust it.

Every clause is true. In a market of 100+ vendors claiming autonomous certainty, that last
sentence is the most persuasive thing we have.

---

## Evidence quality

- **Strong** (multiple independent studies or primary vendor docs): AI crawlers don't render JS
  (Vercel/MERJ, 500M+ fetches); ChatGPT depends on the Bing index; AI citations correlate weakly
  with rankings (Ahrefs, 15k queries); off-site mentions ≫ backlinks (Ahrefs 75k brands + Seer
  300k keywords); Reddit/YouTube/LinkedIn dominate citations; llms.txt is unused; Google states
  no special markup is needed.
- **Moderate**: the GEO content tactics (one strong academic paper, simulated engine, 2024).
- **Treat as marketing**: any "schema = Nx more citations" stat; most agency "AEO" claims.

**Sources**: Google Search Central (AI features); OpenAI/Anthropic/Perplexity bot docs;
arxiv.org/abs/2311.09735 (GEO, KDD 2024); vercel.com/blog/the-rise-of-the-ai-crawler;
ahrefs.com/blog/ai-overview-brand-correlation; seerinteractive.com; otterly.ai (schema
experiment); searchengineland.com (llms.txt); Sophos Active Adversary Report 2026;
news.ycombinator.com/showhn.html; tldrsec.com/p/blog-on-accepting-sponsors;
github.com/Azure/Azure-Sentinel; plexal.com/our-work/cyber-runway; ncsc.gov.uk/cyberessentials.
