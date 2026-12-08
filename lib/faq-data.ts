// Single source of truth for the FAQ. Rendered by components/FAQ.tsx and
// emitted as FAQPage JSON-LD by app/page.tsx — keep the two in parity by only
// ever editing this file. Answers are written to be self-contained and
// quotable: a search engine or AI assistant should be able to lift any answer
// verbatim and have it be accurate on its own.

export type FAQItem = { q: string; a: string; anchor?: string }

export const FAQS: FAQItem[] = [
  {
    q: 'What is OwlSOC?',
    a: 'OwlSOC is a UK-based AI SOC (Security Operations Centre) service. It investigates security alerts from Microsoft Sentinel and AWS Security Hub, and the Microsoft Defender alerts that Sentinel collects. When an alert fires, OwlSOC pulls the relevant logs, builds an evidence-linked timeline, maps the attack to MITRE ATT&CK, and returns a plain-language verdict (likely true positive, likely false positive, or uncertain and needs review) with a recommended action. It does this 24/7, typically in minutes. A human on your team approves any action before it runs. It connects read-only with no agents to install, and starts with a £495 30-day refundable pilot. In practice it automates alert triage for Microsoft Sentinel and AWS Security Hub: every alert is triaged and fully investigated rather than sampled.',
  },
  {
    q: 'What is an AI SOC?',
    a: "An AI SOC uses AI to do the investigation work of a security operations centre: triaging alerts, correlating logs across sources, and writing up findings. The practical difference is coverage and latency. Every alert gets a full investigation, typically in minutes, including at 3am on a Sunday, instead of a nine-second glance or a place in a queue. In OwlSOC's case the AI investigates and recommends; a human on your team approves any action before it touches your environment.",
  },
  {
    q: 'Is OwlSOC an alternative to hiring a SOC team or buying MDR?',
    a: "For many teams, yes. Most need 24/7 alert coverage; far fewer can justify a round-the-clock team on payroll. Compared to hiring: a 24/7 in-house SOC team typically costs north of £500k a year fully loaded and takes months to staff; OwlSOC starts at £495 a month and is investigating within days. Compared to traditional MDR: OwlSOC sits on top of the Microsoft and AWS tooling you already run, so there is no migration and no multi-year contract, and your team keeps full visibility into every investigation's reasoning. If you already have analysts, OwlSOC does the first-pass triage so they only see the alerts that still need a human decision.",
  },
  {
    q: 'Which tools does OwlSOC connect to?',
    a: "OwlSOC reads alerts from two sources, both read-only: Microsoft Sentinel and AWS Security Hub. Microsoft Defender for Endpoint and Defender for Office 365 alerts are investigated once Microsoft's Defender XDR data connector sends them to your Sentinel workspace. There is no direct Defender alert connection, so if you run Defender without Sentinel we can't investigate those alerts today. A separate, optional read-only Defender for Endpoint connection adds device inventory and internet exposure to the asset view, but it doesn't read alerts. If your alert sources matter and aren't on that list — AWS GuardDuty, Entra ID, others — tell us and we'll scope it. We add connectors against real pilot demand, not a roadmap slide.",
  },
  {
    q: 'How does the 30-day pilot work?',
    a: "You pay £495 up front, we kick off on a Monday, and within 48 hours of the OAuth grant OwlSOC is investigating live alerts from one environment of your choice. At the end of week 4 we run a joint review. If you don't believe OwlSOC earns its keep, email us and we refund the £495 in full. We don't ask for a form or a reason. We've designed it so saying \"no\" is genuinely easy.",
  },
  {
    q: 'What data does OwlSOC actually access?',
    a: "Only what's needed to investigate an alert: the alert itself, the surrounding logs from your security tools, and the identity/device/network signals required to reason about the event. Read-only by default. We don't read mail content, files, or anything outside the security signal scope. Our access is exactly what you grant when we onboard, and it's auditable from your side.",
  },
  {
    q: 'Where is my data stored? Do you train models on it?',
    a: "UK / EU residency, encrypted in transit and at rest. We don't train any model on customer data, ours or any third party's, and that's a contractual commitment from every sub-processor in our pipeline. Investigation happens against your data without learning from it. We're happy to walk your security or procurement team through the DPA and the architecture before you sign.",
  },
  {
    q: 'Does OwlSOC take actions automatically?',
    a: "No. OwlSOC investigates and recommends. Humans approve. The product can execute approved actions on your behalf (e.g. revoke a session, isolate a device), but only after a human in your team approves the specific action and only on the write scopes you've granted. Everything is logged; reversible actions can be undone, and the few that can't are flagged before approval.",
  },
  {
    q: 'How do you know it works before I connect it?',
    a: "Before we touch anyone's tenant, we run each release against a fixed set of 30 labelled cases: credential stuffing that ends in a successful sign-in, impossible travel on a privileged account, encoded PowerShell launched from an Office process, a high-risk OAuth consent, anomalous data egress, and others. On the latest run the deterministic triage tier escalated all 15 true positives and missed no criticals. It also escalated 2 of 10 false positives, 20% against our own 15% target, so we currently fail that bar. The AI investigation tier has not been run against the set yet, and we publish no accuracy figures for it. The cases are synthetic, so they cannot tell you how OwlSOC behaves on your alerts. The pilot does that: thirty days on your own data, fully refundable.",
  },
  {
    q: 'What if OwlSOC gets an investigation wrong?',
    a: "It will. So will any analyst. We've designed the report so every claim is sourced. Your team can see the exact log line behind any line of the timeline, and disagree with the verdict. Confidence scores are conservative; ambiguous cases are flagged \"needs review\" rather than miscalled. We track agreement rate per customer and review weak cases as part of the monthly summary.",
  },
  {
    q: 'How long does setup actually take?',
    a: "Most pilots run their first investigations within 48 hours of the OAuth grant. The slowest part is usually getting the OAuth grant approved on your side. Once we're connected, baselining takes a few hours and the queue starts moving. The 4-week pilot is structured around that: week 1 connect, weeks 2–3 investigate, week 4 review.",
  },
  {
    q: 'What happens after the 30-day pilot?',
    a: "Either you ask for a refund at the week-4 review (one email, no clauses) or you continue on the tier that fits, whether that's Standalone, Core, or Compliance, billed monthly with no minimum term. We don't auto-roll pilots into annual contracts. If you want one for procurement reasons, we'll do that.",
  },
  {
    q: 'Can I cancel anytime after the pilot?',
    a: 'Yes. Monthly billing, no minimum term, cancel by email with notice for the next billing cycle. We can turn OwlSOC off and revoke our access in under an hour.',
  },
  {
    anchor: 'about',
    q: 'Who is behind OwlSOC?',
    a: "A small, founder-led team with backgrounds in offensive security, detection engineering, and Microsoft and AWS security architecture. We've been the ones woken at 4am by an alert nobody had triaged, and built OwlSOC to take that first pass. On the intro call you meet the people building the product, not a sales rep, and we're glad to share our backgrounds and references.",
  },
]
