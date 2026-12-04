# Hostinger Setup Guide — OwlSOC Outreach Email

## Overview
We're setting up `outreach.owlsoc.com` as a subdomain for cold email outreach.
This protects your main `owlsoc.com` domain reputation if emails get flagged.

---

## Step 1: Create the Subdomain

1. Log into [hPanel](https://hpanel.hostinger.com)
2. Go to **Websites** → select your `owlsoc.com` website
3. Go to **Domains** → **Subdomains**
4. Create subdomain: `outreach`
   - This creates `outreach.owlsoc.com`

---

## Step 2: Create the Email Account

1. In hPanel, go to **Emails** → select `owlsoc.com`
2. Click **Create email account**
3. Set up: `san@outreach.owlsoc.com`
   - Or if Hostinger requires the base domain: `outreach@owlsoc.com`
   - Use a strong password (save it — we'll need it for SMTP config)
4. Set the display name to: **San from OwlSOC**

**Note:** If your plan doesn't support subdomain email, use `outreach@owlsoc.com` instead.
The key is having a dedicated outreach address separate from your main email.

---

## Step 3: DNS Records for Email Deliverability

Go to **Domains** → **DNS / Nameservers** → select `owlsoc.com`

### 3a. SPF Record
Add or update the existing TXT record:

| Type | Name | Value | TTL |
|------|------|-------|-----|
| TXT | `outreach` | `v=spf1 include:_spf.hostinger.com ~all` | 14400 |

If using `outreach@owlsoc.com` (base domain), update the existing SPF record for `@`:
- Find the existing TXT record starting with `v=spf1`
- Make sure it includes `include:_spf.hostinger.com`

### 3b. DKIM
DKIM is usually auto-configured by Hostinger for email accounts.
1. In **Emails** → your email account → **Email deliverability** or **DNS settings**
2. Verify DKIM shows as "Active" or "Configured"
3. If not, Hostinger provides the DKIM record to add — it's a TXT record

### 3c. DMARC Record

| Type | Name | Value | TTL |
|------|------|-------|-----|
| TXT | `_dmarc` | `v=DMARC1; p=none; rua=mailto:dmarc-reports@owlsoc.com` | 14400 |

If using subdomain specifically:

| Type | Name | Value | TTL |
|------|------|-------|-----|
| TXT | `_dmarc.outreach` | `v=DMARC1; p=none; rua=mailto:dmarc-reports@owlsoc.com` | 14400 |

**Start with `p=none`** (monitor only). Move to `p=quarantine` after 2-4 weeks of clean sending.

---

## Step 4: Get SMTP Details

After creating the email account, you need these SMTP details:

| Setting | Value |
|---------|-------|
| **SMTP Host** | `smtp.hostinger.com` |
| **SMTP Port** | `587` (TLS) or `465` (SSL) |
| **Username** | `san@outreach.owlsoc.com` or `outreach@owlsoc.com` |
| **Password** | The password you set for the email account |

You can verify these in: **Emails** → your account → **Configuration** or **Email client setup**

---

## Step 5: Share With Me

Once done, share these details with me:
1. ✅ The exact email address you created
2. ✅ The email password
3. ✅ Confirm SMTP host (usually `smtp.hostinger.com`)
4. ✅ Confirm SMTP port (usually `587`)

I'll then:
- Configure the `.env.marketing` file
- Run a test email to verify delivery
- Set up the Supabase CRM tables
- Begin the first prospect search

---

## Troubleshooting

**"Can't create subdomain email"**
→ Use `outreach@owlsoc.com` instead — works just as well

**"SPF record already exists"**
→ Don't create a second one. Edit the existing record to include `include:_spf.hostinger.com`

**"DKIM not showing"**
→ Check Emails → your account → Email deliverability. Hostinger usually sets DKIM automatically.

**"Which hosting plan do I need?"**
→ Any Hostinger plan with email hosting works. Business and Cloud plans include it.
