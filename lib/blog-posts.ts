import type { Metadata } from 'next'
import type { ArticleContent } from '@/components/ArticlePage'
import { SITE_URL, BRAND } from './site'

// The blog. Every post is written to be useful to a security lead who never buys
// OwlSOC, and structured so an answer engine can lift a correct, self-contained
// answer from the lede or an FAQ. Claims are held to the same bar as the product
// pages: specific, true, attributable. Third-party statistics are named and linked
// so a reader can check them.
export type BlogPost = ArticleContent & {
  metaTitle: string
  metaDescription: string
  summary: string
  datePublished: string
  dateModified?: string
}

export const BLOG_POSTS: Record<string, BlogPost> = {
  '24-7-security-coverage-small-team': {
    slug: '24-7-security-coverage-small-team',
    basePath: 'blog',
    eyebrow: 'Coverage',
    datePublished: '2026-06-29',
    dateModified: '2026-12-07',
    metaTitle: '24/7 security coverage without a night shift: 4 options',
    metaDescription:
      'Sophos found 88% of ransomware is deployed outside business hours. Four honest options for a team that cannot staff a 3am rota, and what each really costs.',
    summary:
      'Attackers deliberately work when you do not. If you cannot staff a night shift, you still have four real options. Here is what each one actually costs, and what it genuinely does and does not cover.',
    h1: 'Nobody is watching at 3am. Here are the four honest options.',
    lede:
      'A small team that cannot staff a night shift has four realistic options for out-of-hours coverage: accept the gap and document it, put your own people on call, buy a managed detection and response service with a human night shift, or automate the investigation so a human wakes up only to a decision rather than a raw alert. Each has a real cost. Only accepting the gap costs nothing up front, which is why most teams end up there by default.',
    sections: [
      {
        h2: 'Why do attackers pick 3am on a Sunday?',
        paragraphs: [
          'Because that is when nobody answers. Ransomware operators in particular time the final payload for the hours when the defending team is smallest and slowest, which turns a containable incident into a full recovery.',
          'This is measurable, not folklore. Sophos, in its Active Adversary Report 2026, found that 88% of ransomware payloads it observed were deployed outside the victim organisation\'s business hours, which the report notes is an all-time high in its data. The full report is published at sophos.com and is worth reading directly rather than taking a vendor\'s summary of it, including ours.',
          'The uncomfortable implication for a small team is that your coverage model and the attacker\'s timing model are inversely correlated. You are strongest exactly when you are least likely to be attacked, and weakest exactly when you are most likely to be.',
        ],
      },
      {
        h2: 'Option 1: accept the gap, and write it down',
        paragraphs: [
          'This is what most small teams do, but they do it by accident rather than by decision, which is the problem. The alert queue simply sits from Friday evening to Monday morning and everyone hopes.',
          'Accepting the gap is a legitimate risk decision for some organisations. What is not legitimate is failing to write it down. If out-of-hours alerts are not triaged until the next working day, that is a documented risk acceptance with an owner and a review date, not an unexamined habit.',
          'The practical test: if your cyber insurance renewal or a SOC 2 auditor asks "do you have 24/7 security monitoring?", a dashboard nobody watches at night is not 24/7 monitoring, and answering as though it is will cost you more than answering honestly.',
        ],
      },
      {
        h2: 'Option 2: put your own people on call',
        paragraphs: [
          'You can rota your existing team. It works, briefly. The cost that matters is attrition. A rota of two or three people, woken by a queue that is mostly false positives, degrades quickly, and the good ones leave first.',
          'If you do this, fix the paging threshold before the rota. Most teams page on severity, which is a property of the detection rule rather than of the situation. Paging on a high-severity alert that turns out to be a scheduled backup is how you train a team to ignore the pager.',
          'Genuine 24/7 in-house cover, with no single point of failure, needs roughly five analysts plus a lead. That is a headcount conversation, not a rota conversation, and for most small and mid-sized teams it is not affordable.',
        ],
      },
      {
        h2: 'Option 3: buy managed detection and response',
        paragraphs: [
          'MDR buys you a staffed night shift. No tool replicates that: a human being who will act on your behalf at 3am, under an SLA.',
          'The trade-offs are cost, contract length and visibility. MDR is typically a five- or six-figure annual commitment, often on a multi-year term, and it frequently triages a sample under an SLA rather than fully investigating everything. You are also, by design, outsourcing the judgement, so the depth of reasoning you see back varies by provider.',
          'If out-of-hours human response is the actual requirement, MDR is the honest answer and you should buy it. We say this on our own comparison page too: an AI SOC does not put a human in your estate at 3am.',
        ],
      },
      {
        h2: 'Option 4: automate the investigation, keep the human decision',
        paragraphs: [
          'The fourth option separates two things that are usually bundled: working out what happened, and deciding what to do about it. The first can run at 3am without you. The second, arguably, should not.',
          'This is what OwlSOC does. It connects read-only to Sentinel (including Defender alerts forwarded to it) or to AWS Security Hub. When an alert fires at 3am, it investigates without waiting for anyone: pulls the related logs, correlates across sources, resolves the entities, maps the technique to MITRE ATT&CK, and produces an evidence-linked timeline with a hedged verdict, typically in minutes. It emails the result, with digest batching so a storm does not become a hundred emails.',
          'Be clear about what that does and does not buy you. It does not contain the threat at 3am, and it does not wake anybody up on your behalf. What it does is change the question you face in the morning, or on the phone, from "here are 40 raw alerts" to "here is what happened, here is the evidence, here is what we suggest you approve". If you do choose to get up, you get up to a decision rather than to an investigation.',
        ],
      },
      {
        h2: 'How should you choose?',
        paragraphs: [
          'Start from the requirement rather than the product category, and be honest about which one you actually have.',
        ],
        bullets: [
          'If you need a human to contain threats while you sleep, buy MDR. Nothing else meets that requirement.',
          'If your real problem is that the morning queue is unreadable and the important alert is buried in it, automated investigation addresses that directly and costs an order of magnitude less.',
          'If you have analysts already, the question is what they should be handed at 09:00: raw alerts, or investigated cases with the reasoning attached.',
          'If you are accepting the gap, accept it deliberately, in writing, with a named owner and a date to revisit it.',
          'Whatever you choose, make sure the evidence of what was checked is recorded. Your auditor and your insurer will both ask, and "we looked at it" is not an answer.',
        ],
      },
    ],
    faqs: [
      {
        q: 'How can a small team get 24/7 security coverage without hiring a night shift?',
        a: 'There are four realistic options: accept the out-of-hours gap as a documented risk decision, put your existing team on an on-call rota, buy a managed detection and response (MDR) service that provides a staffed night shift, or use automated investigation so that alerts are fully investigated overnight and a human is presented with a decision rather than a raw queue. Only MDR puts a human in your environment at 3am; the others change what a human faces when they next look.',
      },
      {
        q: 'What percentage of ransomware is deployed outside business hours?',
        a: 'Sophos reported in its Active Adversary Report 2026 that 88% of the ransomware payloads it observed were deployed outside the victim organisation\'s business hours, which it described as an all-time high in its dataset. The figure is worth reading in context in the original report at sophos.com, as the sample is drawn from Sophos incident response engagements rather than from all organisations.',
      },
      {
        q: 'Does OwlSOC respond to threats overnight?',
        a: 'OwlSOC investigates overnight but does not respond on your behalf. When an alert fires it runs a full investigation automatically and emails an evidence-linked timeline with a hedged verdict and recommended actions, typically in minutes. Any action that would change your environment still requires a human on your team to approve it, and only runs on write scopes you have granted. It tells you whether something is worth getting up for; it does not get up for you.',
      },
      {
        q: 'Is an AI SOC a replacement for MDR for out-of-hours cover?',
        a: 'Not if your requirement is genuinely a human responding at 3am. MDR provides a staffed night shift under an SLA and an AI SOC does not. An AI SOC replaces the investigation work rather than the human responder, so it fits teams whose real problem is an unmanageable alert queue and buried signal, rather than teams who need someone to contain an incident while they sleep.',
      },
      {
        q: 'How should we answer "do you have 24/7 security monitoring?" on an insurance questionnaire?',
        a: 'Answer with what you actually operate. A monitoring dashboard that nobody watches overnight is not 24/7 monitoring, and an alerting tool that emails an unstaffed inbox is not either. Describe the real arrangement: what is collected continuously, what is investigated automatically and when, who is on call and during what hours, and what your target response time is out of hours. Insurers and auditors will generally want evidence that alerts were reviewed and dispositioned, not just that a tool was switched on.',
      },
    ],
    related: [
      { label: 'AI SOC vs MDR', href: '/ai-soc-vs-mdr/' },
      { label: 'AI SOC vs hiring a SOC team', href: '/ai-soc-vs-soc-team/' },
      { label: 'Pricing and the 30-day pilot', href: '/#pricing' },
      { label: 'Start a pilot', href: '/#contact' },
    ],
  },

  'soc-2-alert-triage-evidence': {
    slug: 'soc-2-alert-triage-evidence',
    basePath: 'blog',
    eyebrow: 'Compliance',
    datePublished: '2026-06-29',
    dateModified: '2026-12-07',
    metaTitle: 'SOC 2 alert evidence: what your auditor actually samples',
    metaDescription:
      'Your SOC 2 auditor will sample alerts and ask what you did about each one. Here is the evidence that satisfies CC7.2 and CC7.3, and how to produce it.',
    summary:
      'Auditors do not test whether you own a SIEM. They sample individual alerts and ask what you did about each one. Here is what that evidence looks like, the three ways teams fail it, and how to produce it without a SOC team.',
    h1: 'Your auditor will sample 25 alerts. Can you show what you checked?',
    lede:
      'For SOC 2, an auditor testing security monitoring will typically sample individual alerts from your period and ask you to show, for each one, that it was detected, reviewed, dispositioned and, where needed, escalated. Owning a SIEM proves nothing on its own. The evidence that satisfies the control is a per-alert record showing who looked at it, when, what they concluded, and why.',
    sections: [
      {
        h2: 'What is the auditor actually testing?',
        paragraphs: [
          'The SOC 2 Trust Services Criteria most relevant here are CC7.2, which concerns monitoring system components for anomalies and evaluating them, and CC7.3, which concerns evaluating identified events to determine whether they constitute a security incident. Read plainly, both are about evaluation, not about tooling.',
          'This trips teams up because procurement and compliance conversations are usually framed around products. Buying Microsoft Sentinel does not satisfy CC7.2, in the same way that buying a fire extinguisher does not satisfy a fire drill requirement. The control asks what you did when something fired.',
          'So the auditor pulls a sample, often a couple of dozen alerts across the audit period, and works through them one by one. For each: was it detected, was it seen by a human, what was decided, when, and on what basis. That is the test.',
        ],
      },
      {
        h2: 'Why does every alert need a disposition?',
        paragraphs: [
          'Not every alert becomes an incident. But every alert needs an outcome that someone recorded, because an alert with no recorded outcome is indistinguishable from an alert nobody looked at.',
          'This is where the sample bites. If the auditor picks an alert from a Tuesday in March and your answer is "that one was a false positive", the follow-up is immediate: show me. If there is no record, the finding is that the control is not operating, whether or not the call was right.',
          'The trap is the closed-as-benign pile. It is by far the largest category, nobody documents it, and its size is exactly why an auditor is most likely to sample it. A high-severity alert that turned into a real incident usually has a paper trail. The 400 alerts you dismissed do not.',
        ],
      },
      {
        h2: 'What does good evidence actually look like?',
        paragraphs: [
          'The bar is lower than most teams fear, but it is specific. For each sampled alert, an auditor is generally trying to reconstruct the story from artefacts rather than from your memory.',
        ],
        bullets: [
          'The alert itself, with a stable identifier and a timestamp, and the source system it came from.',
          'Evidence a human reviewed it, with a name and a time. "The team monitors the queue" is not evidence; a record with a person and a timestamp is.',
          'The disposition: true positive, false positive, benign expected activity, or escalated to an incident. One of a defined set, not free text that varies per analyst.',
          'The reasoning, and ideally the underlying data. Why was this benign? An answer that points back to the specific log or finding is far stronger than an assertion.',
          'Timeliness against whatever SLA your own policy claims. If your policy says high-severity alerts are triaged within four hours, the sample will be checked against that. Do not write an SLA you do not meet.',
          'For anything escalated, the link onward into your incident record.',
        ],
      },
      {
        h2: 'What are the three ways teams fail this?',
        paragraphs: [
          'The failures are boringly consistent, and none of them are about detection quality.',
          'The first is the undocumented dismissal: hundreds of alerts closed as noise with no record of who decided or why. The second is the policy you wrote but do not operate: an SLA or a review cadence in the document that the sample immediately contradicts. The third is evidence that lives in a person: the one engineer who remembers what happened in March, who is on holiday during the audit, and whose knowledge is not an artefact.',
          'All three are recording problems rather than security problems. The team was often doing reasonable triage. They just cannot prove it eleven months later, which for the purposes of the audit is the same as not having done it.',
        ],
      },
      {
        h2: 'How do you produce this evidence without a SOC team?',
        paragraphs: [
          'The requirement is a durable, per-alert record with a reviewer, a disposition, a rationale and a link back to the underlying data. Nothing about that requires a 24/7 team; it requires that the investigation is written down at the time, in a consistent shape.',
          'This is a side effect of how OwlSOC works rather than a compliance feature bolted on. Each alert gets an investigation record with an evidence-linked timeline, where every claim carries a source or pivot ID back to the origin log, a MITRE ATT&CK mapping, the resolved entities, and a plain-language verdict. Because the reasoning is linked rather than asserted, an auditor asking "why did you think this was benign?" can be answered by pointing at the specific evidence rather than by recalling a Tuesday in March.',
          'Two outputs matter for an audit specifically. Case reports export, including PDF, so a sampled alert can be handed over as a self-contained document. And the audit log itself is exportable as CSV or JSON, tenant-scoped and date-filterable, so you can produce the record for the period the auditor asked about. Approvals carry the person and the timestamp, which is the part teams most often cannot reconstruct.',
        ],
      },
      {
        h2: 'What does this not prove?',
        paragraphs: [
          'It is worth being precise, because compliance content usually is not. A good evidence trail proves that alerts were investigated, dispositioned and recorded. It does not prove your detection coverage is adequate, that your rules would catch a competent attacker, or that a verdict was correct.',
          'An auditor testing CC7.2 is testing whether the control operates, not whether your security is good. Those are different questions, and passing the first while failing the second is entirely possible. Do not let a clean audit substitute for an honest look at coverage.',
          'It also does not remove the human. A disposition still needs a person accountable for it, which is one reason OwlSOC recommends rather than closes cases by itself. An AI that silently auto-closed the benign pile would produce a tidy audit trail of decisions no human ever made, which is a worse position than the messy one you started in.',
        ],
      },
    ],
    faqs: [
      {
        q: 'What evidence does a SOC 2 auditor want for security alert monitoring?',
        a: 'For criteria such as CC7.2 and CC7.3, an auditor will typically sample individual alerts from the audit period and, for each, look for: the alert with its identifier, timestamp and source; evidence that a named person reviewed it and when; a disposition from a defined set such as true positive, false positive or escalated; the reasoning behind that disposition, ideally linked to the underlying log data; timeliness against your own documented SLA; and a link to the incident record for anything escalated.',
      },
      {
        q: 'Do we have to document alerts we closed as false positives?',
        a: 'Yes, and it is the category auditors most commonly sample, because it is the largest. Not every alert becomes an incident, but every alert needs a recorded disposition with a reviewer and a rationale. An alert closed with no record is indistinguishable, from an auditor\'s point of view, from an alert nobody looked at, and the resulting finding is that the control is not operating rather than that a judgement was wrong.',
      },
      {
        q: 'Does buying a SIEM satisfy SOC 2 monitoring requirements?',
        a: 'No. The criteria are about evaluation, not tooling. Deploying Microsoft Sentinel, Microsoft Defender or AWS Security Hub demonstrates that you can detect events; it does not demonstrate that identified events were reviewed and dispositioned, which is what the auditor tests by sampling alerts. The evidence has to show what happened after an alert fired.',
      },
      {
        q: 'Can OwlSOC produce the evidence a SOC 2 auditor asks for?',
        a: 'It produces the per-alert investigation record that underpins it. Every alert gets an evidence-linked timeline where each claim carries a source or pivot ID back to the origin log, a MITRE ATT&CK mapping and a plain-language verdict. Case reports can be exported, including as PDF, and the audit log can be exported as CSV or JSON, tenant-scoped and date-filterable, with approvals recording who decided and when. OwlSOC is not a compliance product and does not assess your control environment; it produces the underlying artefacts your auditor samples.',
      },
      {
        q: 'Is OwlSOC SOC 2 certified?',
        a: 'No. OwlSOC is not currently SOC 2 or ISO 27001 certified. What we can do is help you produce evidence for your own audit, and limit your exposure while you evaluate us: OwlSOC connects read-only by default, takes no action without a human approving it, and only executes on write scopes you explicitly grant.',
      },
    ],
    related: [
      { label: 'What is an AI SOC?', href: '/ai-soc/' },
      { label: 'Microsoft Sentinel alert investigation', href: '/microsoft-sentinel/' },
      { label: 'See a sample investigation', href: '/#demo' },
      { label: 'Start a pilot', href: '/#contact' },
    ],
  },
}

export const BLOG_SLUGS = Object.keys(BLOG_POSTS)

// Newest first, for the index page.
export const BLOG_INDEX = BLOG_SLUGS.map((s) => BLOG_POSTS[s]).sort((a, b) =>
  b.datePublished.localeCompare(a.datePublished)
)

export function blogMetadata(slug: string): Metadata {
  const p = BLOG_POSTS[slug]
  const path = `/blog/${slug}/`
  return {
    title: p.metaTitle,
    description: p.metaDescription,
    alternates: { canonical: path },
    openGraph: {
      type: 'article',
      title: p.metaTitle,
      description: p.metaDescription,
      url: path,
      siteName: 'OwlSOC',
      locale: 'en_GB',
      publishedTime: p.datePublished,
      images: [{ url: BRAND.ogCard, width: BRAND.ogCardWidth, height: BRAND.ogCardHeight, alt: p.h1 }],
    },
    twitter: {
      card: 'summary_large_image',
      title: p.metaTitle,
      description: p.metaDescription,
      images: [BRAND.ogCard],
    },
  }
}

export const BLOG_URL = `${SITE_URL}/blog/`
