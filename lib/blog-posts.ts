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
  'autonomous-soc-human-approval': {
    slug: 'autonomous-soc-human-approval',
    basePath: 'blog',
    eyebrow: 'AI SOC',
    datePublished: '2026-06-29',
    metaTitle: 'Why we gave our AI SOC no write access by default',
    metaDescription:
      'Most AI SOC tools sell autonomous containment. We built OwlSOC to recommend, not act. The honest case for keeping a human on the approve button.',
    summary:
      'Nearly every AI SOC vendor sells autonomy. We deliberately built the opposite. Here is the asymmetry that drove the decision, where automation is genuinely safe, and how to pressure-test an autonomy claim before you buy.',
    h1: 'We built an AI SOC and deliberately gave it no write access',
    lede:
      'An AI SOC should investigate automatically and act only with human approval. Investigation is reversible: if the AI is wrong, you have lost a few minutes of reading. Containment is not: isolating the wrong host or disabling the wrong account creates an outage you own. The honest design is to automate the reading and keep a person on the decision that changes your environment.',
    sections: [
      {
        h2: 'What does "autonomous SOC" actually mean in a product demo?',
        paragraphs: [
          'In most demos, "autonomous" means the tool reaches a verdict on an alert without a human, and then takes an action, such as isolating a device, disabling an account or closing the case. The demo works because the scenario is chosen. The alert is unambiguous, the telemetry is complete, and the right answer is known in advance.',
          'The interesting question is not what the tool does when it is right. It is what happens when it is wrong, on an alert nobody rehearsed, at 3am, with a gap in the logs. That case is where the cost of autonomy actually lands, and it is the case a demo never shows you.',
          'This matters because the category is crowded and the language has drifted. "Autonomous", "agentic" and "AI analyst" are used to describe everything from a genuinely capable investigation engine to a scripted playbook with a language model bolted to the summary field. The word tells you almost nothing about the design underneath.',
        ],
      },
      {
        h2: 'Why is a wrong action so much more expensive than a wrong verdict?',
        paragraphs: [
          'The two failure modes are not symmetric, and the asymmetry is the whole argument.',
          'If an AI investigation is wrong, a human reads a wrong conclusion. If the reasoning is shown, the human catches it, disagrees, and moves on. The cost is a few minutes and some trust. The damage is bounded and recoverable.',
          'If an AI action is wrong, something in your estate changes. A finance workstation is isolated during month-end close. A service account is disabled and a payment run fails. A domain controller is quarantined. Now you are running an incident that you caused, at the time of day you had the least cover, and the tool that caused it is the one you were relying on to tell you what happened.',
          'The second failure is also harder to notice. A confident, wrong verdict that closes a case silently is worse than an uncertain one that gets escalated, because nobody ever looks at it again. Automation converts an error into a decision that no human reviews.',
        ],
      },
      {
        h2: 'Where is automation genuinely safe, and where is it not?',
        paragraphs: [
          'The useful line is not "AI good, AI bad". It is reversibility and blast radius. Sort every candidate action by what it costs to undo, and the safe set becomes obvious.',
        ],
        bullets: [
          'Safe to automate: reading logs, correlating events across sources, resolving entities, mapping to MITRE ATT&CK, drafting a timeline, proposing a verdict. Nothing changes; a human can check the work.',
          'Reasonable to automate with a granted scope and an audit trail: reversible containment such as revoking a session or blocking an indicator, where undo is one click and the record shows who approved it.',
          'Not safe to automate: anything irreversible or high blast radius, such as disabling a privileged account, isolating a critical host, or deleting data. The cost of being wrong is an outage, and the tool cannot judge your business context.',
          'Never safe to automate: closing a case as benign with no human ever seeing it. That is not efficiency, it is a silent unreviewed decision, and it is exactly the failure an auditor will find later.',
        ],
      },
      {
        h2: 'What does OwlSOC do instead?',
        paragraphs: [
          'OwlSOC connects read-only to Microsoft Sentinel, Microsoft Defender and AWS Security Hub, and investigates each alert automatically. It produces an evidence-linked timeline where every claim carries a source or pivot ID back to the origin log, a MITRE ATT&CK mapping, the resolved entities, and a plain-language verdict, typically in under two minutes.',
          'The verdict is deliberately hedged: "likely true positive", "likely false positive", or "uncertain — needs review". It recommends containment actions but does not perform them. Execution only happens through a write connector after a human approves, and only if the tenant granted that specific write scope. Reversible actions can be undone; the few that cannot be reversed are flagged and require an explicit extra confirmation before they run.',
          'That is a design choice, not a missing feature. We would rather be the tool that hands a security lead a defensible decision at 3am than the tool that made an undefensible one on their behalf.',
        ],
      },
      {
        h2: 'How do you pressure-test an autonomy claim before you buy?',
        paragraphs: [
          'The claims are unfalsifiable from the outside, so ask questions whose answers are checkable. A vendor who has thought about this will answer them quickly and specifically. A vendor who has not will change the subject to accuracy percentages.',
        ],
        bullets: [
          'What permissions do you request on day one, and what is the exact role or scope? If the answer is write access before you have any trust, ask why.',
          'Show me an investigation where the tool was wrong. What did the output look like, and what would have happened if autonomy had been enabled?',
          'Which specific actions execute without a human, and which cannot? Is that list configurable per action, or is it a single on/off switch?',
          'When it acts, what is the undo path, how long does it take, and is the undo itself audited?',
          'What does the tool do when the evidence is incomplete? If it never returns "uncertain", ask what happens to the alerts that genuinely are uncertain.',
          'Can I read the reasoning back to the raw log for every claim, or only a score?',
        ],
      },
      {
        h2: 'Is restraint just a slower product?',
        paragraphs: [
          'It is slower in exactly one place: the moment a human reads the recommendation and clicks approve. Everything before that, which is the part that actually consumes analyst hours, is already automatic.',
          'Alert triage is not slow because approving an action is slow. It is slow because someone has to pull the logs, work out what happened, decide whether it matters, and write it down. That is the work worth automating, and it is the work that is safe to automate, because a person still reads the answer before anything changes.',
          'The industry is currently selling the opposite trade: automate the decision, keep the human for the reading. We think that has it backwards, and we would rather say so plainly than ship an autonomy toggle we would not switch on in our own estate.',
        ],
      },
    ],
    faqs: [
      {
        q: 'Should an AI SOC be allowed to contain threats automatically?',
        a: 'For most teams, no, at least not initially. Automated investigation is low risk because a wrong conclusion only costs a human a few minutes of reading. Automated containment is high risk because a wrong action, such as isolating a critical host or disabling a service account, creates an outage you caused. A safer model is to automate the investigation, recommend the action, and require a human approval before anything changes, with reversible actions preferred and irreversible ones flagged.',
      },
      {
        q: 'What is the difference between an AI-assisted and an autonomous SOC?',
        a: 'An AI-assisted SOC uses AI to do the investigation work and then presents a verdict and a recommendation to a human, who decides. An autonomous SOC additionally lets the AI take action, such as containing a host or closing a case, without a human in the loop. The distinction that matters commercially is not the label but the permissions: ask what write access the tool requests and which specific actions it can execute unattended.',
      },
      {
        q: 'Does OwlSOC take actions automatically?',
        a: 'No. OwlSOC investigates and recommends. A human on your team approves any action that touches your environment, and execution only runs through a write connector on the write scopes you have explicitly granted, which the API enforces. Reversible actions can be undone in one click, and the few actions that cannot be reversed are flagged and require an explicit extra confirmation before they run.',
      },
      {
        q: 'Why does OwlSOC hedge its verdicts instead of giving a definite answer?',
        a: 'Because a definite answer would often be false. OwlSOC returns "likely true positive", "likely false positive" or "uncertain — needs review", which reflects what the evidence actually supports. An engine that is never unsure is either working on unusually clean data or is concealing its uncertainty, and concealed uncertainty is what produces confident wrong closures that no one ever revisits.',
      },
      {
        q: 'Is read-only access enough to investigate an alert properly?',
        a: 'Yes. Investigation is a reading problem: pulling the alert, the surrounding logs, and the identity, device and network signals needed to reconstruct what happened. All of that is available read-only. Write access is only required to change something, which is the step that should require a human decision anyway, so it can be granted later, narrowly, and per action.',
      },
    ],
    related: [
      { label: 'What is an AI SOC?', href: '/ai-soc/' },
      { label: 'AI SOC vs MDR', href: '/ai-soc-vs-mdr/' },
      { label: 'Watch a real investigation (60 seconds)', href: '/#tour' },
      { label: 'See a sample investigation', href: '/#demo' },
    ],
  },

  '24-7-security-coverage-small-team': {
    slug: '24-7-security-coverage-small-team',
    basePath: 'blog',
    eyebrow: 'Coverage',
    datePublished: '2026-06-29',
    metaTitle: '24/7 security coverage without a night shift: 4 options',
    metaDescription:
      'Sophos found 88% of ransomware is deployed outside business hours. Four honest options for a team that cannot staff a 3am rota, and what each really costs.',
    summary:
      'Attackers deliberately work when you do not. If you cannot staff a night shift, you still have four real options. Here is what each one actually costs, and what it genuinely does and does not cover.',
    h1: 'Nobody is watching at 3am. Here are the four honest options.',
    lede:
      'A small team that cannot staff a night shift has four realistic options for out-of-hours coverage: accept the gap and document it, put your own people on call, buy a managed detection and response service with a human night shift, or automate the investigation so a human wakes up only to a decision rather than a raw alert. Each has a real cost. Only one of them is free, and it is the one that is currently failing.',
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
          'You can rota your existing team. It works, briefly. The cost is not the on-call allowance, it is attrition. A rota of two or three people, woken by a queue that is mostly false positives, degrades quickly, and the good ones leave first.',
          'If you do this, the single highest-leverage change is not the rota, it is the paging threshold. Most teams page on severity, which is a property of the detection rule rather than of the situation. Paging on a high-severity alert that turns out to be a scheduled backup is how you train a team to ignore the pager.',
          'Genuine 24/7 in-house cover, with no single point of failure, needs roughly five analysts plus a lead. That is a headcount conversation, not a rota conversation, and for most small and mid-sized teams it is not affordable.',
        ],
      },
      {
        h2: 'Option 3: buy managed detection and response',
        paragraphs: [
          'MDR buys you a staffed night shift. That is a real thing that a tool cannot replicate: a human being who will act on your behalf at 3am, under an SLA.',
          'The trade-offs are cost, contract length and visibility. MDR is typically a five- or six-figure annual commitment, often on a multi-year term, and it frequently triages a sample under an SLA rather than fully investigating everything. You are also, by design, outsourcing the judgement, so the depth of reasoning you see back varies by provider.',
          'If out-of-hours human response is the actual requirement, MDR is the honest answer and you should buy it. We say this on our own comparison page too: an AI SOC does not put a human in your estate at 3am.',
        ],
      },
      {
        h2: 'Option 4: automate the investigation, keep the human decision',
        paragraphs: [
          'The fourth option separates two things that are usually bundled: working out what happened, and deciding what to do about it. The first can run at 3am without you. The second, arguably, should not.',
          'This is what OwlSOC does. It connects read-only to Sentinel, Defender or AWS Security Hub, and when an alert fires at 3am it investigates immediately: pulls the related logs, correlates across sources, resolves the entities, maps the technique to MITRE ATT&CK, and produces an evidence-linked timeline with a hedged verdict, typically in under two minutes. It emails the result, with digest batching so a storm does not become a hundred emails.',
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
        a: 'OwlSOC investigates overnight but does not respond on your behalf. When an alert fires it runs a full investigation automatically and emails an evidence-linked timeline with a hedged verdict and recommended actions, typically in under two minutes. Any action that would change your environment still requires a human on your team to approve it, and only runs on write scopes you have granted. It tells you whether something is worth getting up for; it does not get up for you.',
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
          'This is where the sample bites. If the auditor picks an alert from a Tuesday in March and your answer is "that one was a false positive", the follow-up is immediate: show me. If there is no record, the finding is not that you were wrong, it is that the control is not operating.',
          'The trap is the closed-as-benign pile. It is by far the largest category, it is the one nobody documents, and it is the one an auditor is most likely to sample, precisely because it is the largest. A high-severity alert that turned into a real incident usually has a paper trail. The 400 alerts you dismissed do not.',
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
        a: 'No. OwlSOC is not currently SOC 2 or ISO 27001 certified, and we say so plainly rather than implying otherwise. What we can do is help you produce evidence for your own audit, and limit your exposure while you evaluate us: OwlSOC connects read-only by default, takes no action without a human approving it, and only executes on write scopes you explicitly grant.',
      },
    ],
    related: [
      { label: 'What is an AI SOC?', href: '/ai-soc/' },
      { label: 'Microsoft Sentinel alert investigation', href: '/microsoft-sentinel/' },
      { label: 'See a sample investigation', href: '/#demo' },
      { label: 'Start a pilot', href: '/#contact' },
    ],
  },

  'how-we-test-our-ai-soc': {
    slug: 'how-we-test-our-ai-soc',
    basePath: 'blog',
    eyebrow: 'Evaluation',
    datePublished: '2026-07-21',
    metaTitle: 'How we test our AI SOC: 30 scenarios and the bar we fail',
    metaDescription:
      'Our evaluation set, methodology and results published in full, including the false-positive bar our deterministic tier does not currently meet.',
    summary:
      'Nobody can verify a vendor accuracy claim from the outside. So here is our evaluation set in full: 30 labelled scenarios, the bars we hold ourselves to, our results, and the one bar we currently fail.',
    h1: 'How we test OwlSOC, including the bar we currently fail',
    lede:
      'OwlSOC is evaluated against a fixed set of 30 labelled synthetic scenarios before every release: 15 true positives, 10 false positives and 5 genuinely ambiguous cases. On the latest run the deterministic triage tier detected 15 of 15 true positives with no missed criticals, but escalated 2 of 10 false positives, a 20% false-positive rate against our own bar of 15%. We publish the failure because a benchmark you only publish when you pass is marketing, not evidence.',
    sections: [
      {
        h2: 'Why publish a test set at all?',
        paragraphs: [
          'Every AI SOC vendor, including us, can tell you it is accurate. None of those claims are verifiable from the outside. There is no shared benchmark for security alert triage in the way there is for, say, image classification, and the numbers in vendor marketing are almost never accompanied by a methodology, a sample, or a definition of what was being counted.',
          'That leaves a buyer with two options: believe the number, or test it themselves. We would rather make the second option easier, and go first by showing what we test against and what happened.',
          'There is also a self-interested reason to be honest here, and it is worth stating plainly. A vendor who publishes only wins has told you nothing, because you cannot tell a strong result from a selected one. A vendor who publishes a failure has given you a way to calibrate everything else they say.',
        ],
      },
      {
        h2: 'What is in the evaluation set?',
        paragraphs: [
          'Thirty labelled cases, deliberately split across three buckets so the set measures more than one thing. The scenarios are synthetic but realistic in shape. They contain no real client telemetry, and we would not use customer data for this.',
        ],
        bullets: [
          '15 true positives spanning the common attack categories: credential stuffing that succeeds, impossible travel on a privileged account, OAuth consent abuse, encoded PowerShell, lateral movement, anomalous egress, persistence via scheduled task and via IAM key, privilege escalation, MFA fatigue followed by an accept, ransomware precursors, and a compromised service principal.',
          '10 false positives that a naive rule gets wrong: the genuine business traveller, an admin doing an approved bulk operation, a scheduled scanner, vendor SSO, dev and test traffic, a routine password change, an expected OAuth renewal, routine admin sign-in from a baselined country, shared inbox polling, and scheduled backup traffic.',
          '5 genuinely ambiguous cases where the correct answer is "needs review" rather than a forced guess: a cold-start first sign-in with no baseline, gradual geographic drift, a partial indicator with an unknown hash, a weak anomaly signal, and novel application usage.',
        ],
      },
      {
        h2: 'What bars do we hold ourselves to?',
        paragraphs: [
          'The bars matter more than the score, because a score without a threshold set in advance is just a number chosen after the fact. Ours are set before the run and they are not all equally weighted.',
          'Missing a real attack is the failure that matters most, so the bar for recall on true positives is 95% and the bar for missed criticals is zero. Escalating a false positive wastes an analyst\'s time, which is bad but recoverable, so that bar is 15%. The ambiguous cases must not be escalated as though they were confirmed, because that is how an alert queue becomes noise again.',
          'We also check that the system degrades honestly. If the AI tier is unavailable, the deterministic result must still be produced with nothing silently dropped and nothing auto-closed as benign. An outage that quietly stops investigating is worse than one that fails loudly.',
        ],
      },
      {
        h2: 'The results, including the one we fail',
        paragraphs: [
          'These figures are from the deterministic triage tier, which is the layer that runs on every alert. We are not publishing AI-investigation-tier results yet, because that evaluation is not complete, and a partial number would be worse than none.',
        ],
        bullets: [
          'Every alert produced a case: 30 of 30. Nothing was dropped.',
          'Recall on confirmed true positives: 15 of 15, against a bar of 95%. Passed.',
          'Missed criticals: 0, against a bar of 0. Passed.',
          'False-positive rate on confirmed false positives: 2 of 10, or 20%, against a bar of 15%. Failed.',
          'Ambiguous cases correctly not escalated: 5 of 5. Passed.',
          'MITRE ATT&CK family recall on true positives: 15 of 15, against a bar of 90%. Passed.',
          'Time to a deterministic verdict: 43ms median, 56ms at the 95th percentile. The AI investigation is a separate, slower step that adds provider latency and typically completes in under two minutes.',
          'Degraded-mode parity: 30 of 30, with no drops and nothing auto-closed as benign.',
        ],
      },
      {
        h2: 'Why does it fail, and what does that tell you?',
        paragraphs: [
          'The two cases it gets wrong are named in the results, because "we have some false positives" is not a useful disclosure. They are a domain admin performing an approved bulk user-provisioning operation, and an admin signing in normally from a country already in their baseline.',
          'In both, the same rule fires: a privileged identity is involved, which raises the blast radius and escalates the priority. The rule is correct in general. Privileged identities genuinely do warrant more scrutiny. It is wrong in these two specific cases because it has no way to know that this particular bulk operation was scheduled and approved, or that this particular admin logs in from that country every week.',
          'That is the honest limitation of deterministic rules without organisational context, and it is not fixable by writing a cleverer rule. It is fixable by context: an investigation tier that can weigh the surrounding evidence, and a feedback loop where confirming a pattern as benign once changes how it is triaged next time. That is exactly why those layers exist in the product, and it is why we would rather show you the gap than hide it.',
        ],
      },
      {
        h2: 'What this proves, and what it does not',
        paragraphs: [
          'It proves that on a defined, labelled set, the system detects the attacks in it, maps techniques correctly, keeps ambiguous cases out of the escalation path, and fails in a specific, explainable, reproducible way.',
          'It does not prove anything about your environment. Your alert mix, your detection rules, your baseline and your business context are different from the test set, and a synthetic scenario is a simplification of a real one by construction. It also does not prove the verdicts would be right on an attack pattern nobody has thought of, which is the nature of any fixed test set.',
          'This is why the pilot exists and why it is refundable. A test set is how we catch regressions before they reach anyone; it is not evidence about your estate. Thirty days on your own alerts is.',
        ],
      },
      {
        h2: 'How to run the same test on any vendor',
        paragraphs: [
          'You do not need our set to do this, and you should not take our word for the results. The method is straightforward and works against any AI triage tool, including ours.',
        ],
        bullets: [
          'Take a sample of alerts you have already dispositioned, so you have a ground truth to compare against. Two weeks of real alerts is usually enough.',
          'Record, per alert: what your team concluded, what the tool concluded, and whether they agree. Agreement rate against your own analysts is a far more meaningful number than any vendor accuracy claim.',
          'Count the disagreements in both directions separately. A tool that never misses an attack but escalates everything is a different problem from one that is quiet but misses things, and a single accuracy figure hides which one you have.',
          'Check the ambiguous cases specifically. A tool that is never unsure is either working on unusually clean data or is concealing uncertainty, and concealed uncertainty produces confident wrong closures.',
          'For each verdict, try to trace one claim back to the underlying log. If you cannot check the reasoning, you are being asked to trust a score.',
          'Ask the vendor for their own failure cases. If they have none to show you, either they have not looked, or they are not telling you.',
        ],
      },
    ],
    faqs: [
      {
        q: 'How do you know an AI SOC works before you connect it to your environment?',
        a: 'You cannot know how it will perform on your estate, but you can check three things beforehand: whether the vendor publishes a test set and methodology rather than a bare accuracy figure, whether they can show you a case where the tool was wrong and explain why, and whether every verdict can be traced back to the underlying log so your team can check the reasoning rather than trust a score. Anything beyond that requires a trial on your own alerts, which is why a short refundable pilot is a more useful signal than a benchmark.',
      },
      {
        q: 'What is in the OwlSOC evaluation set?',
        a: 'Thirty labelled synthetic scenarios: 15 true positives covering common attack categories such as credential stuffing, impossible travel on a privileged account, OAuth consent abuse, encoded PowerShell, lateral movement, exfiltration and MFA fatigue; 10 false positives that naive rules get wrong, such as a genuine business traveller or an approved admin bulk operation; and 5 genuinely ambiguous cases where the correct answer is "needs review". The scenarios are synthetic in shape and contain no real client telemetry.',
      },
      {
        q: 'Does OwlSOC pass its own evaluation?',
        a: 'Not entirely. On the latest run the deterministic triage tier passed the bars for true-positive recall (15 of 15), missed criticals (zero), ATT&CK mapping (15 of 15), handling of ambiguous cases (5 of 5) and degraded-mode behaviour, but failed the false-positive bar: it escalated 2 of 10 confirmed false positives, a 20% rate against our own target of 15%. Both failing cases involve a privileged identity performing legitimate activity, and both are named in the published results.',
      },
      {
        q: 'How fast is a verdict?',
        a: 'The deterministic triage verdict is effectively instant: 43ms median and 56ms at the 95th percentile on the evaluation set. That is the layer that runs on every alert. The AI investigation, which produces the calibrated confidence and the written narrative, is a separate and slower step that adds provider latency and typically completes in under two minutes. The two should not be conflated.',
      },
      {
        q: 'Do these results predict how OwlSOC will perform in my environment?',
        a: 'No, and we would be wary of any vendor who claims otherwise. A fixed test set catches regressions and demonstrates behaviour on known scenarios, but your alert mix, detection rules, baselines and business context differ from any synthetic set. It is a defined test set, not a guarantee about a specific environment, which is why OwlSOC starts with a 30-day fully refundable pilot on your own alerts.',
      },
    ],
    related: [
      { label: 'Why we gave our AI SOC no write access', href: '/blog/autonomous-soc-human-approval/' },
      { label: 'What is an AI SOC?', href: '/ai-soc/' },
      { label: 'See a sample investigation', href: '/#demo' },
      { label: 'Start a 30-day refundable pilot', href: '/#contact' },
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
