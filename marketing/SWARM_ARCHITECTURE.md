# OwlSOC Marketing Agent Swarm — Architecture

## Mission
Get OwlSOC's first paying customers using zero paid budget.
Every agent in this swarm has one job: move prospects through the pipeline toward a demo call.

## The Pipeline

```
Universe  →  Prospects  →  Warm Lead  →  Demo Booked  →  Trial  →  Customer
(Vibe)      (Outreach)    (Engaged)    (Calendar)      (PoC)     (Contract)
```

## Agent Roster

### 1. SCOUT — Prospect Research Agent
**Trigger:** Scheduled weekly (Monday 8am UTC)
**Tools:** Vibe Prospecting, WebSearch
**Job:** Find companies that match our ICP. Prioritize:
- Companies using Azure Sentinel or AWS Security Hub
- Mid-market (50-5000 employees) with security teams
- Recently had security incidents or breaches (Vibe events)
- Hiring for SOC/security analysts (buying signal)
- Industries: fintech, healthcare, SaaS, e-commerce, government contractors
**Output:** New prospect rows in `marketing.prospects` (Supabase)

### 2. ENRICHER — Prospect Intelligence Agent
**Trigger:** After SCOUT completes, or on new prospect added
**Tools:** Vibe Prospecting (enrich), WebSearch
**Job:** For each new prospect company:
- Get decision-maker contacts (CISO, VP Security, SOC Manager, IT Director)
- Get company tech stack (confirm SIEM usage)
- Get recent security events/incidents
- Score prospect fit (1-10) based on ICP match
**Output:** Updated prospect records with contacts and fit scores

### 3. WRITER — Email Copywriter Agent
**Trigger:** When ENRICHER produces scored prospects (score >= 7)
**Tools:** Claude (native), templates library
**Job:** Write personalized cold emails that:
- Reference the prospect's specific security stack
- Name a pain point relevant to their industry
- Include a compelling hook (cost savings, speed, 24/7 coverage)
- End with a soft CTA (not pushy — "worth a 15-min chat?")
**Output:** Draft emails in `marketing.email_queue` ready for review

### 4. SENDER — Outreach Execution Agent
**Trigger:** Scheduled daily (9am recipient's local timezone)
**Tools:** Hostinger SMTP, Supabase
**Job:** Send approved emails from the queue. Manage:
- Send limits (max 30/day from new domain, ramp to 50 over 4 weeks)
- Timezone-aware sending (9-11am local for prospect)
- Bounce handling and list hygiene
- Reply detection and routing
**Output:** Sent status logged, bounces flagged

### 5. NURTURE — Follow-up Sequence Agent
**Trigger:** Scheduled daily, checks for follow-up-due prospects
**Tools:** Claude (native), Hostinger SMTP, Supabase
**Job:** Run multi-touch follow-up sequences:
- Day 3: LinkedIn connection request (manual prompt to user)
- Day 5: Follow-up email (different angle — case study / stat)
- Day 10: Value-add email (send a relevant security insight)
- Day 17: Break-up email ("last note from me")
**Output:** Follow-up emails sent, sequence status updated

### 6. TRACKER — Pipeline & Analytics Agent
**Trigger:** Scheduled daily (6pm UTC)
**Tools:** Supabase, analytics
**Job:** Daily pipeline health report:
- New prospects added today
- Emails sent / opened / replied / bounced
- Pipeline stage distribution
- Conversion rates between stages
- Flagged hot leads (replied, clicked, visited site)
**Output:** Daily digest + updated dashboards

### 7. CONTENT — LinkedIn & Content Agent
**Trigger:** Scheduled 3x/week (Tue, Thu, Sat)
**Tools:** Claude (native), templates
**Job:** Create thought leadership content:
- LinkedIn posts about SOC automation, alert fatigue, AI in security
- Comment strategies for engaging target prospects' posts
- Short-form content for the OwlSOC blog
- Security insight threads that demonstrate expertise
**Output:** Content drafts for approval

## ICP (Ideal Customer Profile)

### Primary Persona: "The Overwhelmed SOC Manager"
- **Title:** CISO, VP of Security, SOC Manager, Director of IT Security, Head of InfoSec
- **Company size:** 50-5000 employees
- **Industry:** Fintech, Healthcare, SaaS, E-commerce, Regulated industries
- **Pain:** Alert fatigue, too many false positives, can't hire enough analysts, 24/7 coverage gaps
- **Stack:** Uses Azure Sentinel OR AWS Security Hub (or both)
- **Budget authority:** Can approve $2K-$20K/month tools
- **Geography:** Worldwide — US, UK, EU, ANZ, ME priority

### Secondary Persona: "The Cost-Conscious IT Director"
- **Title:** IT Director, Head of IT, CTO (at smaller companies)
- **Company size:** 50-500 employees
- **Pain:** No dedicated SOC team, security is a side job, compliance pressure
- **Stack:** Basic cloud security tooling, needs managed detection
- **Budget authority:** $1K-$5K/month

### Buying Signals (high-priority triggers)
- Recently posted a SOC analyst job listing
- Had a publicized security incident
- Announced compliance initiative (SOC2, ISO 27001, HIPAA)
- Expanding cloud infrastructure (Azure/AWS growth signals)
- Hired a new CISO or security leader (new broom, new tools)

## Email Domain Warm-up Strategy

**Critical:** A new domain sending cold email will land in spam.
Warm-up protocol (first 4 weeks):

| Week | Daily sends | Mix |
|------|-------------|-----|
| 1 | 5-10 | Warm intros, existing contacts, newsletter signups |
| 2 | 15-20 | Mix of warm + first cold (high-fit only) |
| 3 | 25-30 | Ramp cold, monitor bounce/spam rates |
| 4+ | 40-50 | Full cold outreach if deliverability >95% |

**Rules:**
- Never send >50 emails/day from one address
- Set up SPF, DKIM, DMARC on Hostinger domain
- Use a subdomain (e.g., outreach.owlsoc.com) to protect main domain
- Monitor blacklists weekly
- If bounce rate >5%, pause and clean list

## Supabase Schema

All data lives in a `marketing` schema in Supabase:
- `marketing.prospects` — companies
- `marketing.contacts` — people at those companies
- `marketing.email_queue` — outbound emails pending/sent
- `marketing.email_sequences` — multi-touch sequence definitions
- `marketing.sequence_enrollments` — which contact is in which sequence
- `marketing.events` — opens, clicks, replies, bounces
- `marketing.content_calendar` — LinkedIn/blog content schedule
- `marketing.pipeline_log` — daily pipeline snapshots for analytics

## Zero-Budget Constraint

Until first sale, we spend $0:
- **Prospecting:** Vibe Prospecting (connected, has credits)
- **Email:** Hostinger (user's existing hosting)
- **Landing page:** Vercel (free tier)
- **Database:** Supabase (free tier)
- **Automation:** Claude scheduled tasks (included)
- **Content:** Claude-generated (included)
- **CRM:** Supabase + custom views (free)

## Success Metrics (90-day targets)

| Metric | Week 1-4 | Month 2 | Month 3 |
|--------|----------|---------|---------|
| Prospects in DB | 200 | 500 | 1000 |
| Emails sent | 100 | 400 | 800 |
| Reply rate | 2-5% | 5-8% | 8-12% |
| Demos booked | 1-2 | 3-5 | 5-10 |
| Trials started | 0-1 | 1-3 | 2-5 |
| Customers | 0 | 0-1 | 1-3 |
