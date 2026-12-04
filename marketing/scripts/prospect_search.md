# Prospect Search Playbook

## How to Run (using Vibe Prospecting in Claude Code)

When Vibe Prospecting is authenticated, run these searches in order.
Each search uses different buying signals to find ideal OwlSOC customers.

### Search 1: Companies with cybersecurity buying intent

1. First, autocomplete business_intent_topics for each of these terms (one at a time):
   - "SIEM"
   - "security operations center"  
   - "threat detection"
   - "incident response"
   - "managed detection"

2. Then fetch-entities with:
   ```
   entity_type: "businesses"
   filters:
     business_intent_topics: {topics: [autocompleted values], negate: false}
     company_size: {values: ["51-200", "201-500", "501-1000", "1001-5000"]}
     has_website: true
   number_of_results: 100
   ```

### Search 2: Companies using Azure or AWS security tools

1. Autocomplete company_tech_stack_tech for:
   - "Azure Sentinel"
   - "Microsoft Sentinel"
   - "AWS Security Hub"
   - "Amazon GuardDuty"

2. Then fetch-entities with:
   ```
   entity_type: "businesses"
   filters:
     company_tech_stack_tech: {values: [autocompleted values]}
     company_size: {values: ["51-200", "201-500", "501-1000", "1001-5000"]}
   number_of_results: 100
   ```

### Search 3: Companies hiring in security (buying signal)

```
entity_type: "businesses"
filters:
  events: {values: ["hiring_in_engineering_department"], last_occurrence: 90}
  website_keywords: {values: ["security", "SOC", "SIEM", "cybersecurity"]}
  company_size: {values: ["51-200", "201-500", "501-1000", "1001-5000"]}
number_of_results: 50
```

### Search 4: Companies that had security breaches

```
entity_type: "businesses"
filters:
  events: {values: ["outages_and_security_breaches"], last_occurrence: 90}
  company_size: {values: ["51-200", "201-500", "501-1000"]}
number_of_results: 50
```

### Search 5: Decision makers at found companies

After finding businesses, find the decision makers:

1. Autocomplete job_title for:
   - "Chief Information Security Officer"
   - "VP of Security" 
   - "Director of Security"
   - "SOC Manager"
   - "IT Security Manager"

2. Use the businesses table as reference:
   ```
   entity_type: "prospects"
   filters:
     job_level: {values: ["c-suite", "vice president", "director"]}
     job_department: {values: ["information technology"]}
     has_contact_details: {value: "email"}
   businesses_reference_table: [table from searches above]
   ```

### After Each Search

1. Call show-sample to see the results
2. Review for quality — are these real ICP matches?
3. If good, export-to-csv to save the data
4. Import to Supabase marketing.prospects and marketing.contacts

## Target Segments (priority order)

| Segment | Region | Why |
|---------|--------|-----|
| Fintech | Global | Heavily regulated, big security spend |
| Healthcare | US, UK, EU | HIPAA/GDPR compliance requires monitoring |
| SaaS (B2B) | Global | Cloud-native, use AWS/Azure already |
| E-commerce | Global | PCI-DSS compliance, fraud concerns |
| Government contractors | US, UK | Strict security requirements |
| Insurance | Global | Regulated, handle sensitive data |
| Education (universities) | US, UK, ANZ | Research data protection |

## Weekly Quota
- Week 1-2: 50 companies (quality over quantity while we learn)
- Week 3-4: 100 companies per week
- Month 2+: 100-200 companies per week
