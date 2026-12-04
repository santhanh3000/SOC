# OwlSOC Marketing Swarm — Quick Start

## Your Setup Checklist

### Step 1: Create Outreach Email on Hostinger

1. Log into [hPanel](https://hpanel.hostinger.com)
2. Go to **Emails** → select `owlsoc.com`
3. Create email account: `outreach@owlsoc.com`
   - Display name: **San from OwlSOC**
   - Save the password — you'll need it next

### Step 2: Set Up DNS Records for Deliverability

In hPanel → **Domains** → **DNS / Nameservers** → `owlsoc.com`:

**SPF** (update existing TXT record for `@`):
```
v=spf1 include:_spf.hostinger.com ~all
```

**DMARC** (add new TXT record):
- Name: `_dmarc`
- Value: `v=DMARC1; p=none; rua=mailto:dmarc-reports@owlsoc.com`

**DKIM**: Usually auto-configured by Hostinger. Verify in **Emails** → your account → **Email deliverability**.

See [HOSTINGER_SETUP.md](HOSTINGER_SETUP.md) for detailed instructions.

### Step 3: Run the CRM Schema in Supabase

1. Open your [Supabase dashboard](https://supabase.com/dashboard) → AICS-PROD project
2. Go to **SQL Editor**
3. Paste the contents of `marketing/scripts/setup_crm.sql`
4. Click **Run**

This creates 8 tables in a `marketing` schema with 4 default email sequences.

### Step 4: Share SMTP Details With Me

Once Steps 1-2 are done, share:
- ✅ Email address (e.g., `outreach@owlsoc.com`)
- ✅ Email password
- ✅ Confirm SMTP host (`smtp.hostinger.com`)
- ✅ Your calendar link for booking demos

I'll configure `.env.marketing`, run a test email, and start the first prospect search.

### Step 5: First Prospect Search

I'll run the SCOUT agent using Vibe Prospecting to find the first batch of 50 prospects:
- Companies with cybersecurity buying intent worldwide
- Companies using Azure Sentinel or AWS Security Hub
- Decision makers (CISOs, VP Security, SOC Managers)

### Step 6: Review & Approve

You'll review:
- Prospect list (companies + contacts)
- Draft emails (personalized by the WRITER agent)
- Content drafts (LinkedIn posts)

**Nothing sends without your approval during the first 2 weeks.**

### Step 7: Go Live

Once you're comfortable with the quality:
- Approve the email queue
- Start the daily scheduled tasks
- Begin LinkedIn engagement

---

## Configuration

| Setting | Value |
|---------|-------|
| **Domain** | `owlsoc.com` |
| **Outreach email** | `outreach@owlsoc.com` |
| **Sender name** | San from OwlSOC |
| **SMTP host** | `smtp.hostinger.com` |
| **SMTP port** | `587` (TLS) |
| **LinkedIn** | https://www.linkedin.com/company/owlsoc/ |
| **Landing page** | https://owlsoc.com |
| **Daily send limit** | 30 (ramping to 50 over 4 weeks) |
| **Supabase project** | AICS-PROD (`gxvcjmwllxpwzceosdvl`) |

## Directory Structure

```
marketing/
├── SWARM_ARCHITECTURE.md    # Full system design
├── QUICKSTART.md            # This file
├── HOSTINGER_SETUP.md       # Detailed Hostinger DNS/email guide
├── .env.marketing.example   # Environment variable template
├── agents/
│   ├── orchestrator.md      # Swarm coordinator
│   ├── scout.md             # Prospect research
│   ├── writer.md            # Email copywriting
│   ├── nurture.md           # Follow-up sequences
│   ├── content.md           # LinkedIn/blog content
│   └── tracker.md           # Pipeline analytics
├── scripts/
│   ├── setup_crm.sql        # Supabase CRM schema (8 tables)
│   ├── send_email.py        # SMTP email sender
│   ├── prospect_search.md   # Vibe Prospecting search playbook
│   └── scheduled_tasks.md   # Scheduled task definitions
└── data/
    └── (exported prospect lists)
```

## Safety Rails

- **No auto-sending:** Every email requires approval for the first 2 weeks
- **Daily limits:** Max 30/day initially, ramp to 50 over 4 weeks
- **Bounce monitoring:** Auto-pause if bounce rate >5%
- **Unsubscribe:** Every email includes opt-out instructions
- **Human gate:** All demo conversations, pricing, contracts handled by you
- **CAN-SPAM compliant:** Real sender identity, physical address, opt-out mechanism
