-- OwlSOC Marketing CRM Schema
-- Run this in Supabase SQL editor to set up the marketing pipeline

-- Create marketing schema
CREATE SCHEMA IF NOT EXISTS marketing;

-- Prospects (companies)
CREATE TABLE IF NOT EXISTS marketing.prospects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_name TEXT NOT NULL,
    domain TEXT UNIQUE,
    industry TEXT,
    employee_count TEXT, -- range like '51-200'
    revenue_range TEXT,
    country TEXT,
    region TEXT,
    siem_tool TEXT, -- 'azure_sentinel', 'aws_security_hub', 'both', 'unknown'

    -- Prospecting metadata
    source_search TEXT, -- which search criteria found them
    buying_signals TEXT[], -- array of signals
    fit_score INTEGER CHECK (fit_score BETWEEN 1 AND 10),
    vibe_business_id TEXT, -- from Vibe Prospecting

    -- Pipeline status
    status TEXT NOT NULL DEFAULT 'new'
        CHECK (status IN ('new', 'researched', 'contacted', 'replied', 'warm_lead',
                          'demo_booked', 'trial', 'customer', 'lost', 'do_not_contact')),
    lost_reason TEXT,

    -- Timestamps
    found_at TIMESTAMPTZ DEFAULT NOW(),
    first_contacted_at TIMESTAMPTZ,
    last_contacted_at TIMESTAMPTZ,
    replied_at TIMESTAMPTZ,
    demo_booked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Contacts (people at prospect companies)
CREATE TABLE IF NOT EXISTS marketing.contacts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    prospect_id UUID REFERENCES marketing.prospects(id) ON DELETE CASCADE,

    first_name TEXT NOT NULL,
    last_name TEXT,
    full_name TEXT GENERATED ALWAYS AS (first_name || ' ' || COALESCE(last_name, '')) STORED,
    email TEXT,
    phone TEXT,
    linkedin_url TEXT,

    job_title TEXT,
    job_level TEXT, -- 'c-suite', 'vp', 'director', 'manager', 'individual'
    job_department TEXT, -- 'security', 'it', 'engineering', 'executive'

    -- Contact status
    is_primary BOOLEAN DEFAULT FALSE,
    email_valid BOOLEAN DEFAULT TRUE,
    do_not_contact BOOLEAN DEFAULT FALSE,

    vibe_prospect_id TEXT, -- from Vibe Prospecting

    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Email sequences (template definitions)
CREATE TABLE IF NOT EXISTS marketing.email_sequences (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL, -- e.g., 'hiring_signal_sequence'
    description TEXT,
    steps JSONB NOT NULL, -- array of {step_number, delay_days, template_key, channel}
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Sequence enrollments (which contact is in which sequence)
CREATE TABLE IF NOT EXISTS marketing.sequence_enrollments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    contact_id UUID REFERENCES marketing.contacts(id) ON DELETE CASCADE,
    sequence_id UUID REFERENCES marketing.email_sequences(id),

    current_step INTEGER DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'completed', 'replied', 'paused', 'stopped', 'bounced')),

    next_touch_at TIMESTAMPTZ,
    paused_until TIMESTAMPTZ,

    enrolled_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Email queue (outbound emails)
CREATE TABLE IF NOT EXISTS marketing.email_queue (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    contact_id UUID REFERENCES marketing.contacts(id) ON DELETE CASCADE,
    enrollment_id UUID REFERENCES marketing.sequence_enrollments(id),

    from_email TEXT NOT NULL,
    to_email TEXT NOT NULL,
    subject TEXT NOT NULL,
    body TEXT NOT NULL,
    template_used TEXT,

    -- Status tracking
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'approved', 'sent', 'failed', 'bounced')),

    -- Delivery tracking
    sent_at TIMESTAMPTZ,
    bounced BOOLEAN DEFAULT FALSE,
    bounce_reason TEXT,
    replied BOOLEAN DEFAULT FALSE,
    replied_at TIMESTAMPTZ,

    -- Scheduling
    scheduled_for TIMESTAMPTZ,
    timezone TEXT DEFAULT 'UTC',

    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Events (opens, clicks, replies, bounces)
CREATE TABLE IF NOT EXISTS marketing.events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    contact_id UUID REFERENCES marketing.contacts(id),
    email_queue_id UUID REFERENCES marketing.email_queue(id),

    event_type TEXT NOT NULL
        CHECK (event_type IN ('sent', 'bounced', 'replied', 'positive_reply',
                              'negative_reply', 'referral', 'unsubscribe',
                              'ooo', 'demo_booked', 'linkedin_connect', 'linkedin_message')),
    event_data JSONB,

    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Content calendar
CREATE TABLE IF NOT EXISTS marketing.content_calendar (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    platform TEXT NOT NULL CHECK (platform IN ('linkedin', 'blog', 'twitter')),
    content_type TEXT NOT NULL,
    title TEXT,
    hook TEXT, -- first line / headline
    body TEXT NOT NULL,
    cta TEXT,
    hashtags TEXT[],

    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'approved', 'posted', 'skipped')),

    scheduled_for TIMESTAMPTZ,
    posted_at TIMESTAMPTZ,
    engagement_data JSONB, -- likes, comments, shares after posting

    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Pipeline log (daily snapshots for analytics)
CREATE TABLE IF NOT EXISTS marketing.pipeline_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    log_date DATE NOT NULL UNIQUE DEFAULT CURRENT_DATE,

    total_prospects INTEGER DEFAULT 0,
    new_prospects INTEGER DEFAULT 0,
    total_contacted INTEGER DEFAULT 0,
    emails_sent INTEGER DEFAULT 0,
    emails_bounced INTEGER DEFAULT 0,
    emails_replied INTEGER DEFAULT 0,
    warm_leads INTEGER DEFAULT 0,
    demos_booked INTEGER DEFAULT 0,
    trials INTEGER DEFAULT 0,
    customers INTEGER DEFAULT 0,

    reply_rate_7d NUMERIC(5,2),
    bounce_rate_7d NUMERIC(5,2),

    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_prospects_status ON marketing.prospects(status);
CREATE INDEX IF NOT EXISTS idx_prospects_fit_score ON marketing.prospects(fit_score DESC);
CREATE INDEX IF NOT EXISTS idx_contacts_prospect ON marketing.contacts(prospect_id);
CREATE INDEX IF NOT EXISTS idx_contacts_email ON marketing.contacts(email);
CREATE INDEX IF NOT EXISTS idx_email_queue_status ON marketing.email_queue(status);
CREATE INDEX IF NOT EXISTS idx_email_queue_scheduled ON marketing.email_queue(scheduled_for);
CREATE INDEX IF NOT EXISTS idx_enrollments_next_touch ON marketing.sequence_enrollments(next_touch_at)
    WHERE status = 'active';
CREATE INDEX IF NOT EXISTS idx_events_type ON marketing.events(event_type);
CREATE INDEX IF NOT EXISTS idx_content_scheduled ON marketing.content_calendar(scheduled_for)
    WHERE status = 'approved';

-- Auto-update updated_at timestamps
CREATE OR REPLACE FUNCTION marketing.update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER tr_prospects_updated
    BEFORE UPDATE ON marketing.prospects
    FOR EACH ROW EXECUTE FUNCTION marketing.update_updated_at();

CREATE OR REPLACE TRIGGER tr_contacts_updated
    BEFORE UPDATE ON marketing.contacts
    FOR EACH ROW EXECUTE FUNCTION marketing.update_updated_at();

CREATE OR REPLACE TRIGGER tr_email_queue_updated
    BEFORE UPDATE ON marketing.email_queue
    FOR EACH ROW EXECUTE FUNCTION marketing.update_updated_at();

CREATE OR REPLACE TRIGGER tr_enrollments_updated
    BEFORE UPDATE ON marketing.sequence_enrollments
    FOR EACH ROW EXECUTE FUNCTION marketing.update_updated_at();

-- Insert default email sequences
INSERT INTO marketing.email_sequences (name, description, steps) VALUES
('standard_cold', 'Standard 4-touch cold outreach sequence', '[
    {"step": 1, "delay_days": 0, "template": "initial", "channel": "email"},
    {"step": 2, "delay_days": 3, "template": "linkedin_connect", "channel": "linkedin"},
    {"step": 3, "delay_days": 5, "template": "followup_1", "channel": "email"},
    {"step": 4, "delay_days": 10, "template": "followup_2", "channel": "email"},
    {"step": 5, "delay_days": 17, "template": "breakup", "channel": "email"}
]'::jsonb),
('hiring_signal', 'Sequence for companies hiring security roles', '[
    {"step": 1, "delay_days": 0, "template": "hiring_signal", "channel": "email"},
    {"step": 2, "delay_days": 3, "template": "linkedin_connect", "channel": "linkedin"},
    {"step": 3, "delay_days": 7, "template": "followup_hiring", "channel": "email"},
    {"step": 4, "delay_days": 14, "template": "breakup", "channel": "email"}
]'::jsonb),
('incident_response', 'Sequence for companies post-security incident', '[
    {"step": 1, "delay_days": 0, "template": "incident_hook", "channel": "email"},
    {"step": 2, "delay_days": 5, "template": "followup_incident", "channel": "email"},
    {"step": 3, "delay_days": 12, "template": "breakup", "channel": "email"}
]'::jsonb),
('re_engagement', 'Re-engage after 90 day cooldown', '[
    {"step": 1, "delay_days": 0, "template": "re_engagement", "channel": "email"},
    {"step": 2, "delay_days": 7, "template": "breakup", "channel": "email"}
]'::jsonb)
ON CONFLICT DO NOTHING;
