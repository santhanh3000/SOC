# Scheduled Tasks for Marketing Swarm

## Tasks to Set Up (via Claude scheduled-tasks)

### 1. Daily Email Queue Processor
**Schedule:** Every day at 09:30 UTC
**Agent prompt:**
```
You are the SENDER agent for OwlSOC marketing.

Check the marketing.email_queue table in Supabase for emails with status='approved' 
and scheduled_for <= now().

For each email:
1. Verify the contact is not marked do_not_contact
2. Check we haven't exceeded the daily send limit (30 initially)
3. Log the send attempt

Report how many emails are ready to send and their recipients.
Flag any that look problematic (bad email format, duplicate sends).
```

### 2. Daily Follow-up Checker
**Schedule:** Every day at 08:00 UTC
**Agent prompt:**
```
You are the NURTURE agent for OwlSOC marketing.

Check marketing.sequence_enrollments for entries where:
- status = 'active'
- next_touch_at <= now()

For each due follow-up:
1. Look up the contact and their current sequence step
2. Draft the appropriate follow-up email using the templates in marketing/agents/writer.md
3. Insert the draft into marketing.email_queue with status='pending'
4. Update the enrollment's current_step and next_touch_at

Report how many follow-ups are due today and what step they're on.
```

### 3. Daily Pipeline Report
**Schedule:** Every day at 18:00 UTC
**Agent prompt:**
```
You are the TRACKER agent for OwlSOC marketing.

Query the Supabase marketing schema and produce a daily pipeline report:

1. Count prospects by status (new, researched, contacted, replied, warm_lead, demo_booked, trial, customer)
2. Count today's email activity (sent, bounced, replied)
3. Calculate 7-day reply rate and bounce rate
4. Flag any hot leads (status changed to 'replied' or 'warm_lead' today)
5. Flag any health issues (bounce rate > 5%, low send volume)

Insert a row into marketing.pipeline_log with today's numbers.
Format the report clearly and include actionable recommendations.
```

### 4. Weekly Prospect Scout
**Schedule:** Every Monday at 07:00 UTC
**Agent prompt:**
```
You are the SCOUT agent for OwlSOC marketing.

Using Vibe Prospecting, run the searches defined in marketing/scripts/prospect_search.md.
Focus on the highest-priority segment this week.

For each company found:
1. Check if it already exists in marketing.prospects (by domain)
2. Score the fit (1-10) based on company size, industry, and buying signals
3. Add new companies to marketing.prospects with status='new'

Target: 50-100 new qualified prospects.
Report what you found, top 10 by fit score, and which segments had the most matches.
```

### 5. Content Generator (3x/week)
**Schedule:** Tuesday, Thursday, Saturday at 10:00 UTC
**Agent prompt:**
```
You are the CONTENT agent for OwlSOC marketing.

Generate one LinkedIn post following the content strategy in marketing/agents/content.md.

Rotate between content types:
- Tuesday: Stat + Insight post
- Thursday: Story / Scenario post  
- Saturday: Industry Insight post

The post should:
1. Be relevant to security operations professionals
2. Subtly position OwlSOC's value without being salesy
3. End with an engagement question
4. Include 3-5 relevant hashtags
5. Be under 1300 characters (LinkedIn optimal length)

Insert into marketing.content_calendar with status='draft'.
Present the draft for approval.
```

## Setup Commands

To create these as cloud scheduled tasks, use the scheduled-tasks tools:

```
For each task:
1. create_scheduled_task with:
   - name: "owlsoc-marketing-{task-name}"
   - schedule: the cron expression
   - prompt: the agent prompt above
```

## Notes
- All tasks run in UTC
- The email sender (task 1) requires the SMTP credentials to be configured
- Vibe Prospecting (task 4) requires the connector to be authenticated
- All tasks write to Supabase, which requires the connection to be active
- Tasks 1 and 2 should NOT auto-send until the warm-up period is complete
