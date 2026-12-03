# OwlSOC SEO and marketing audit, 3 December 2026

Why owlsoc.com gets almost no search traffic, what was changed on the `seo-improvements` branch, and what only the founder can do next. It was produced with the marketing skills `seo-audit`, `schema`, `ai-seo`, `site-architecture`, `cro`, `copy-editing` and `directory-submissions`. Read it together with `docs/GROWTH_PLAYBOOK.md`; nothing here reverses a decision recorded there.

## 1. What is actually wrong

**Google and Bing have not indexed the site.** On 3 December 2026, `site:owlsoc.com` and `site:www.owlsoc.com` on Google returned "did not match any documents", and Bing returned no owlsoc.com pages either. Brave Search, which Claude uses, does have about 20 pages, still showing the old "under 2 min" title. With no pages in Google's index, nothing else on this list can bring Google traffic.

**The site is not blocking anything.** Googlebot's user agent gets a normal 200 page, there is no `noindex` tag or `X-Robots-Tag` header, `robots.txt` allows every crawler, the sitemap lists every page, and canonicals are consistent (apex and `http://` both 308 to `https://www.owlsoc.com/`). The likely cause is that Google has never been told about the site and has found no links to it: the homepage has no Search Console verification tag, and there are no external mentions apart from the LinkedIn page.

**The brand name collides with OwlSec.** Google rewrites the query "owlsoc" to "owlsec", a security community with roughly 175,000–200,000 members, a CTF team and a Linux distribution. Even with the correction turned off, owlsoc.com does not appear. The bare brand name is the wrong target. "AI SOC for Microsoft Sentinel", "AI SOC UK", "MDR alternative for Sentinel" and the alert-type guides are the right ones.

**Pages are fast and technically clean.** The homepage loaded with an LCP of about 0.5 seconds, a CLS of 0 and no third-party requests (desktop, measured in a browser). Every page has one H1, no skipped heading levels, a unique title and description, and valid JSON-LD.

**There is no measurement.** No analytics is installed and Search Console is not set up, so there is no data on visits or search queries.

**The main call to action does not send anything.** `FORM_ENDPOINT` in `lib/site.ts` is still the Formspree placeholder, so "Start your pilot" opens the visitor's email app with a draft instead of submitting. Many visitors will not finish that step.

## 2. What changed on the `seo-improvements` branch

| Commit | Change |
| --- | --- |
| Reword unmeasured speed claim | "under two minutes" becomes "minutes" across the title, meta, hero, FAQ, schema, content pages, blog and `llms.txt`. |
| Category-led homepage title | "OwlSOC — AI SOC for Microsoft Sentinel, Defender & AWS" (54 characters), plus `knowsAbout` on the Organization schema. |
| Internal links to the alert guides | A footer Guides column and homepage links. Each of the four alert guides went from 1–5 inbound internal links to 25. |
| Sitemap dates | `lastmod` reflects each page's real last change; legal pages keep their older date. |
| IndexNow | Key file plus `npm run indexnow`, which submits every sitemap URL to Bing and the other IndexNow engines. |
| Visible update dates | The ten pages whose copy changed show "Updated 3 December 2026" and carry `dateModified` in their schema. Unchanged pages show no date. |
| `pricing.md` | The published tiers in plain text for AI agents, linked from `llms.txt`. |
| Homepage contextual links | The homepage body now links the Sentinel, Defender and AWS hubs, the five comparison pages and the pricing guide (it previously linked only to `/evaluation/`). |
| Reply time beside the form | "We reply within one business day" now shows before people submit. |
| Copy edits | Removed 13 "not X, it is Y" reveals and 4 "No X. No Y." fragment lists. No claims, prices or promises changed. |

The schema review found nothing to change: every type has its required fields and the offers match the published tiers. FAQ markup stays as accurate description of the visible FAQ, even though Google stopped showing FAQ rich results in May 2026.

## 3. Do these next (founder only, in order)

1. **Merge and deploy the branch**, then check the live title has changed.
2. **Google Search Console:** add the `owlsoc.com` domain property with DNS verification, submit `https://www.owlsoc.com/sitemap.xml`, and use URL Inspection on `/`, `/microsoft-sentinel/`, `/microsoft-defender/`, `/aws-security-hub/`, `/ai-soc/` and `/ai-soc-pricing/` with **Request indexing**. The Pages report then says exactly why anything is not indexed.
3. **Bing:** submit the sitemap in Bing Webmaster Tools, then run `npm run build && npm run indexnow` once the deploy is live (the key file must be reachable first).
4. **Connect the pilot form:** create a free Formspree form that forwards to info@owlsoc.com, paste its ID into `FORM_ENDPOINT` in `lib/site.ts`, redeploy, and send one test. The CSP already allows Formspree.
5. **Pick an analytics tool.** A cookieless one (Vercel Web Analytics or Plausible) fits the site's privacy stance. Adding one needs a CSP change for Plausible and an update to the privacy policy, so it is your call, not a code fix.
6. **Work through `docs/marketing/directory-tracker.csv`** using the copy in `docs/marketing/LISTING_KIT.md`: Crunchbase, YouTube (tour video with a transcript), SourceForge/Slashdot "AI SOC" category, AlternativeTo, SaaSHub, a GitHub organisation. Add each live profile to `sameAs` in `lib/schema.ts`.
7. **Decide on a named founder.** A real name, photo and LinkedIn on `/about/` and as blog author is the strongest trust signal the site is missing (E-E-A-T). It is your personal data, so it stays your decision.
8. **Confirm the hosting regions** behind the "UK/EU data residency" claim (database, app hosting, AI provider) before promoting it further.

## 4. Content that would move rankings

Search demand sits in problem and integration queries, not the brand name. In order:

1. **"Read-only by default: what permissions an AI SOC should ask for"**, publishing the exact Sentinel role, Defender permissions and AWS IAM policy the connectors use (from the engine repo). It is unique, citable, and answers the first objection buyers raise. Already ranked #2 in the growth playbook.
2. **"Run your own AI SOC bake-off: a 14-day evaluation protocol"** with a downloadable scoring sheet. Highest commercial intent; tools earn links.
3. **More alert guides** in the existing pattern (MFA fatigue, mass SharePoint download, suspicious inbox rules, AWS root account use, new-region access). Each targets a query analysts search mid-incident and links to the Sentinel, Defender or AWS hub.
4. **The evaluation set as a public, versioned benchmark**, including the failures (also in the playbook).

## 5. Check AI visibility monthly

Run each prompt three to five times in ChatGPT, Perplexity, Google (AI Overview and AI Mode) and Claude, and record "cited x of n". One run is an anecdote.

- What is an AI SOC for Microsoft Sentinel?
- Best AI SOC for a small team on Microsoft Defender
- MDR alternative for Microsoft Sentinel UK
- How much does an AI SOC cost?
- How do I investigate an impossible-travel alert in Sentinel?
- OwlSOC pricing
- Is OwlSOC UK-based?

## 6. If the response model changes

Today's copy says a person approves every action, which is true of the product today. If that ever changes, update these together, in the same release: the hero subhead, How it works step 4, the FAQ, the final CTA badges, `llms.txt`, `pricing.md`, the Service/SoftwareApplication schema, `/is-an-autonomous-soc-safe/`, `/blog/autonomous-soc-human-approval/`, the listing kit, and the positioning paragraph in the growth playbook.
