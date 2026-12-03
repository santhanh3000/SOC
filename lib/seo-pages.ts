// Content/SEO pages, assembled from in-brand drafts (honesty-reviewed). Edit prose here.
import type { Metadata } from 'next'
import type { ArticleContent } from '@/components/ArticlePage'
import { BRAND } from './site'

export type SeoPage = ArticleContent & { metaTitle: string; metaDescription: string }

export const SEO_PAGES: Record<string, SeoPage> = {
  "about": {
    "slug": "about",
    "dateModified": "2026-12-03",
    "eyebrow": "About",
    "metaTitle": "About OwlSOC — a UK AI SOC for Sentinel & AWS",
    "metaDescription": "OwlSOC (owl + SOC, for Security Operations Centre) is a UK-based AI SOC that investigates every Sentinel, Defender and AWS alert. Who we are and what we build.",
    "h1": "About OwlSOC",
    "lede": "OwlSOC is a UK-based AI SOC: it investigates every alert from Microsoft Sentinel, Microsoft Defender and AWS Security Hub, and hands your team a sourced verdict with a recommended action. The name is \"owl\" plus SOC, as in Security Operations Centre. We are a small, founder-led team, and this page is the plain account of who we are and what we build.",
    "sections": [
      {
        "h2": "What OwlSOC is",
        "paragraphs": [
          "OwlSOC is an AI Security Operations Center delivered as a service. It connects read-only to the security tools you already run — Microsoft Sentinel, Microsoft Defender for Endpoint and Office, and AWS Security Hub — with no agents to install and nothing in your traffic path.",
          "When an alert fires, OwlSOC pulls the relevant logs, correlates the signals, resolves the affected entities, maps the activity to MITRE ATT&CK, and returns a plain-language verdict with an evidence-linked timeline, typically in minutes, around the clock. A human on your team approves any action before it touches your environment."
        ]
      },
      {
        "h2": "What the name means",
        "paragraphs": [
          "OwlSOC is \"owl\" plus SOC. SOC stands for Security Operations Centre — the team and function that watches an organisation's security alerts. The owl is the night watch: the part of the job that happens at 3am when nobody is awake to work the queue.",
          "It is written as one word, OwlSOC, with SOC in capitals because it is an acronym rather than a syllable. If you have seen it written as \"Owl SOC\", that is the same thing. The product is at owlsoc.com, and general enquiries go to info@owlsoc.com."
        ]
      },
      {
        "h2": "Who is behind it",
        "paragraphs": [
          "A small, founder-led team with backgrounds in offensive security, detection engineering, and Microsoft and AWS security architecture. We have been on the wrong end of a 4am escalation ourselves, and built the product we wished we had had.",
          "That means when you book an intro call, you meet the people building the product rather than a sales team. We are glad to talk through the architecture, the data handling and our backgrounds before you commit to anything."
        ]
      },
      {
        "h2": "How we try to work",
        "paragraphs": [
          "The thing we care most about is being straight with you, because security tooling is a category full of confident claims that do not survive contact with a real environment.",
          "So verdicts are hedged rather than asserted as confirmed. Containment is human-approved, never autonomous. We publish our evaluation method and current results, including a false-positive bar our deterministic tier does not yet meet. And we publish our pricing instead of hiding it behind a demo."
        ],
        "bullets": [
          "Read-only by default; write access is a separate, explicit grant",
          "Every action human-approved, logged, and reversible where the action allows",
          "UK / EU data residency, and no model training on customer data",
          "Published pricing, and a 30-day fully refundable pilot",
          "Not yet SOC 2 or ISO 27001 certified — we say so rather than imply otherwise"
        ]
      },
      {
        "h2": "Where we are, and how to reach us",
        "paragraphs": [
          "OwlSOC is based in the United Kingdom and serves UK and EU organisations, with data processed in the UK or EU. We are early-stage and founder-led; formal company and contract details are provided before any paid pilot begins.",
          "For anything at all — enquiries, security questions, a DPA request, or procurement paperwork — email info@owlsoc.com and you will get a reply from someone who works on the product."
        ]
      }
    ],
    "faqs": [
      {
        "q": "What is OwlSOC?",
        "a": "OwlSOC is a UK-based AI SOC (Security Operations Center) delivered as a service. It connects read-only to Microsoft Sentinel, Microsoft Defender and AWS Security Hub, investigates every alert they raise, and returns a hedged verdict with an evidence-linked timeline and a recommended action, typically in minutes, 24/7. A human on your team approves any action before it runs."
      },
      {
        "q": "What does the name OwlSOC mean?",
        "a": "OwlSOC is \"owl\" plus SOC, where SOC stands for Security Operations Centre — the function that watches an organisation's security alerts. The owl represents the night watch, the 3am alert nobody is awake to investigate. It is written as one word, OwlSOC, with SOC capitalised because it is an acronym."
      },
      {
        "q": "How is OwlSOC spelled?",
        "a": "OwlSOC — one word, with SOC in capitals, as in Security Operations Center. It is sometimes written as \"Owl SOC\", which refers to the same product. The website is owlsoc.com and enquiries go to info@owlsoc.com."
      },
      {
        "q": "Who is behind OwlSOC?",
        "a": "A small, founder-led UK team with backgrounds in offensive security, detection engineering, and Microsoft and AWS security architecture. On an intro call you meet the people building the product, not a sales rep, and we are glad to share our backgrounds and walk through the architecture."
      },
      {
        "q": "Where is OwlSOC based?",
        "a": "OwlSOC is based in the United Kingdom and serves UK and EU organisations. Alert data is processed in the UK or EU, encrypted in transit and at rest, and no models are trained on customer data."
      },
      {
        "q": "How do I contact OwlSOC?",
        "a": "Email info@owlsoc.com for enquiries, security questions, a DPA request or procurement paperwork. The same address is published for security disclosures at owlsoc.com/.well-known/security.txt. You can also start a £495 30-day refundable pilot from the website."
      }
    ],
    "related": [
      { "label": "What is an AI SOC?", "href": "/ai-soc/" },
      { "label": "How we evaluate OwlSOC", "href": "/evaluation/" },
      { "label": "UK AI SOC & data residency", "href": "/uk-ai-soc/" },
      { "label": "How much does an AI SOC cost?", "href": "/ai-soc-pricing/" }
    ]
  },
  "ai-soc-vs-soar": {
    "slug": "ai-soc-vs-soar",
    "dateModified": "2026-12-03",
    "eyebrow": "Comparison",
    "metaTitle": "AI SOC vs SOAR: Automation or Investigation | OwlSOC",
    "metaDescription": "AI SOC vs SOAR: automation runs fixed playbooks; an AI SOC reads the evidence and reasons about alerts nobody scripted. How they differ, and where each fits.",
    "h1": "AI SOC vs SOAR: automation versus investigation",
    "lede": "SOAR automates the steps you can script; an AI SOC does the investigation you cannot. SOAR runs fixed playbooks fast and consistently. An AI SOC reads the actual evidence behind an alert, reasons across sources, and writes up a verdict a human can check — including for alerts nobody wrote a playbook for. Here is how the two differ, and why most teams end up wanting both.",
    "sections": [
      {
        "h2": "What SOAR does",
        "paragraphs": [
          "SOAR — security orchestration, automation and response — executes predefined workflows. You build a playbook: when this alert fires, enrich it with these lookups, open a ticket, post to a channel, and if a condition is met, take an action. Run well, it removes repetitive manual steps and enforces a consistent process.",
          "Its strength is also its limit. A playbook only does what it was scripted to do. It cannot reason about an alert it has not seen, weigh ambiguous evidence, or explain why a signal matters. It follows the branch you wrote, or it stops."
        ]
      },
      {
        "h2": "What an AI SOC does",
        "paragraphs": [
          "An AI SOC investigates. When an alert fires, it pulls the relevant logs, correlates signals across sources, resolves the affected entities, maps the activity to MITRE ATT&CK, and returns a plain-language verdict with the evidence behind it — typically in minutes, on every alert. It reasons about the specific case in front of it rather than matching a fixed rule.",
          "The output is a written investigation a human can audit line by line, not a workflow result. Where a playbook produces \"condition met, action taken\", an AI SOC produces \"here is what happened, here is the evidence, here is how sure I am, and here is what I would do\"."
        ]
      },
      {
        "h2": "The core difference: fixed rules versus reasoning",
        "paragraphs": [
          "This is the line that matters. Automation executes predefined steps; an AI SOC investigates and explains. A SOAR playbook is deterministic and blind to anything off its path. An AI SOC reads the evidence and reasons, which is exactly what triage of a novel or ambiguous alert requires."
        ],
        "bullets": [
          "Coverage: SOAR handles the alerts you scripted for; an AI SOC investigates every alert, scripted or not.",
          "Reasoning: SOAR matches conditions; an AI SOC correlates evidence and explains its verdict.",
          "Output: SOAR produces a workflow result; an AI SOC produces an auditable, sourced investigation.",
          "Change cost: SOAR needs a new playbook for each new case; an AI SOC generalises to cases it has not seen."
        ]
      },
      {
        "h2": "Where SOAR still wins, and how they work together",
        "paragraphs": [
          "SOAR is the better tool for deterministic, repeatable orchestration: standardised enrichment, ticket routing, notifications, and well-understood response steps that you genuinely want to run the same way every time. That is real value an AI SOC does not replace.",
          "The two are complementary. An AI SOC does the investigation and hands a human a sourced verdict and a recommended action; SOAR can carry out the mechanical steps around that decision. A common shape is AI SOC for triage and investigation, SOAR for the orchestrated response once a human approves."
        ]
      },
      {
        "h2": "How OwlSOC fits",
        "paragraphs": [
          "OwlSOC is an AI SOC, not a SOAR platform. It connects read-only to Microsoft Sentinel, Microsoft Defender and AWS Security Hub, investigates every alert, and returns a hedged verdict — likely true positive, likely false positive, or uncertain and needs review — with an evidence-linked timeline. It recommends an action; a human on your team approves it before anything runs, and only on the write scopes you have granted.",
          "It sits happily alongside a SOAR you already run. OwlSOC does the reasoning-heavy investigation SOAR cannot, and leaves the deterministic orchestration to the tool built for it. It starts with a £495, 30-day refundable pilot."
        ]
      }
    ],
    "faqs": [
      {
        "q": "What is the difference between an AI SOC and SOAR?",
        "a": "SOAR executes predefined automation playbooks; an AI SOC investigates alerts by reading the evidence and reasoning across sources. Automation runs fixed steps and cannot handle a case it was not scripted for; an AI SOC investigates every alert, including novel or ambiguous ones, and returns a sourced verdict a human can check."
      },
      {
        "q": "Does an AI SOC replace SOAR?",
        "a": "No. They do different jobs and work well together. SOAR is best for deterministic orchestration and repeatable response steps; an AI SOC is best for the investigation and triage that automation cannot reason through. Many teams run an AI SOC for triage and keep SOAR for the orchestrated response once a human approves."
      },
      {
        "q": "Can OwlSOC run alongside my existing SOAR?",
        "a": "Yes. OwlSOC connects read-only to Microsoft Sentinel, Defender and AWS Security Hub and does the investigation, returning a hedged verdict and a recommended action for a human to approve. It does not replace your SOAR; it does the reasoning-heavy triage SOAR cannot, and leaves orchestration to it."
      },
      {
        "q": "Why can't a SOAR playbook just do the investigation?",
        "a": "Because a playbook executes fixed, predefined steps and cannot reason about an alert it was not scripted for or weigh ambiguous evidence. Investigation of a novel or unclear alert needs reasoning over the actual logs, which is what an AI SOC does and a deterministic playbook cannot."
      }
    ],
    "related": [
      { "label": "What is an AI SOC?", "href": "/ai-soc/" },
      { "label": "AI SOC vs XDR", "href": "/ai-soc-vs-xdr/" },
      { "label": "AI SOC vs MDR", "href": "/ai-soc-vs-mdr/" },
      { "label": "Is an autonomous SOC safe?", "href": "/is-an-autonomous-soc-safe/" }
    ]
  },
  "ai-soc-vs-xdr": {
    "slug": "ai-soc-vs-xdr",
    "dateModified": "2026-12-03",
    "eyebrow": "Comparison",
    "metaTitle": "AI SOC vs XDR: How They Differ | OwlSOC",
    "metaDescription": "AI SOC vs XDR: XDR detects and correlates across layers to raise better alerts; an AI SOC investigates those alerts to a verdict. Why you often want both.",
    "h1": "AI SOC vs XDR: detection platform versus investigation layer",
    "lede": "XDR and an AI SOC solve adjacent problems. XDR detects and correlates threats across endpoint, identity, email and cloud to raise higher-quality alerts. An AI SOC takes the alerts your tools raise — XDR included — and investigates each one to a sourced verdict. One improves the signal; the other works the signal. Here is how they differ and why they fit together.",
    "sections": [
      {
        "h2": "What XDR does",
        "paragraphs": [
          "XDR — extended detection and response — is a detection platform. It ingests telemetry across layers such as endpoint, identity, email and cloud, correlates it, and raises alerts and incidents that are richer than any single-layer tool would produce. Microsoft Defender XDR is a common example. The job XDR is built for is producing better detections.",
          "What XDR does not do is fully investigate each alert the way an analyst would. It surfaces and correlates; a human — or another layer — still has to work out whether a given incident is real, why, and what to do about it."
        ]
      },
      {
        "h2": "What an AI SOC does",
        "paragraphs": [
          "An AI SOC is an investigation layer. It takes the alerts and incidents your detection tools raise and investigates each one: pulling the relevant logs, correlating across sources, resolving entities, mapping MITRE ATT&CK, and returning a hedged verdict with an evidence-linked timeline, typically in minutes. It does not replace your detection stack; it works the output of it.",
          "The distinction is detection versus investigation. XDR decides what to alert on. An AI SOC decides what each alert means, and shows its working so a human can check it."
        ]
      },
      {
        "h2": "Why they are complementary, not competing",
        "paragraphs": [
          "Better detection and better investigation compound. A strong XDR raises higher-quality alerts; an AI SOC then investigates every one of them consistently, at any hour, without the analyst-hours constraint that leaves lower-priority alerts in a queue. You get XDR's signal quality and an investigation on every alert it raises."
        ],
        "bullets": [
          "XDR improves what gets alerted on; an AI SOC investigates what was alerted.",
          "XDR spans detection layers; an AI SOC spans the investigation of each resulting alert.",
          "Together: high-quality detections, each fully investigated and explained.",
          "Neither removes the human decision on containment."
        ]
      },
      {
        "h2": "How OwlSOC fits",
        "paragraphs": [
          "OwlSOC is the investigation layer, and it sits on top of the detection you already run. It connects read-only to Microsoft Sentinel and Microsoft Defender — including Defender signals across Endpoint and Office — and to AWS Security Hub, then investigates the alerts they raise. There is no rip-and-replace of your detection stack and no agents to install.",
          "For each alert OwlSOC returns a hedged verdict, an evidence-linked timeline where every claim cites its source, and a recommended action a human approves. It starts with a £495, 30-day refundable pilot, so you can see it working on your own alerts before committing."
        ]
      }
    ],
    "faqs": [
      {
        "q": "What is the difference between an AI SOC and XDR?",
        "a": "XDR is a detection platform that correlates telemetry across layers to raise better alerts. An AI SOC is an investigation layer that takes those alerts and investigates each one to a sourced verdict. XDR decides what to alert on; an AI SOC decides what each alert means."
      },
      {
        "q": "Does an AI SOC replace XDR?",
        "a": "No. They are complementary. XDR produces higher-quality detections; an AI SOC investigates every alert those detections raise, consistently and around the clock. OwlSOC sits on top of your existing detection stack, including Microsoft Defender, rather than replacing it."
      },
      {
        "q": "Does OwlSOC work with Microsoft Defender XDR?",
        "a": "Yes. OwlSOC connects read-only to Microsoft Defender (Endpoint and Office) and Microsoft Sentinel, investigating the alerts those tools raise, and also to AWS Security Hub. It is an investigation layer on top of your detection stack, with no agents to install."
      },
      {
        "q": "If I have XDR, do I still need an AI SOC?",
        "a": "XDR raises the alerts; someone still has to investigate each one. If your team cannot fully investigate every alert XDR raises, around the clock, an AI SOC fills that gap by investigating each one to a sourced verdict. The two work together rather than one replacing the other."
      }
    ],
    "related": [
      { "label": "What is an AI SOC?", "href": "/ai-soc/" },
      { "label": "AI SOC vs SOAR", "href": "/ai-soc-vs-soar/" },
      { "label": "Microsoft Defender investigation", "href": "/microsoft-defender/" },
      { "label": "AI SOC vs MDR", "href": "/ai-soc-vs-mdr/" }
    ]
  },
  "microsoft-security-copilot-alternative": {
    "slug": "microsoft-security-copilot-alternative",
    "dateModified": "2026-12-03",
    "eyebrow": "Comparison",
    "metaTitle": "A Microsoft Security Copilot Alternative | OwlSOC",
    "metaDescription": "A Microsoft Security Copilot alternative: OwlSOC investigates every alert on its own, with published pricing, UK/EU data residency and read-only access.",
    "h1": "Looking for a Microsoft Security Copilot alternative?",
    "lede": "Microsoft Security Copilot and OwlSOC both bring AI to security operations, but they are different shapes. Copilot is an assistant an analyst prompts for help across Microsoft's security products. OwlSOC is an AI SOC that investigates every alert on its own and hands you a sourced verdict. If you want investigation that happens without prompting, with published pricing and UK/EU data residency, here is an honest comparison.",
    "sections": [
      {
        "h2": "What Microsoft Security Copilot is",
        "paragraphs": [
          "Microsoft Security Copilot is a generative-AI assistant embedded across Microsoft's security products. An analyst prompts it to summarise an incident, draft a query, or get guided next steps, and it draws on Microsoft's security signal to help. It is a capable assistant, tightly integrated with the Microsoft ecosystem, and backed by Microsoft.",
          "The model is analyst-led: Copilot helps a person work faster. Its value shows up when someone is already sitting with an incident and wants assistance. This is a genuinely useful shape, and for Microsoft-centric teams with analysts to drive it, it can be the right tool."
        ]
      },
      {
        "h2": "What OwlSOC is",
        "paragraphs": [
          "OwlSOC is an AI SOC. Rather than waiting to be prompted, it investigates every alert as it fires — pulling the relevant logs, correlating across sources, mapping MITRE ATT&CK, and returning a hedged verdict with an evidence-linked timeline, typically in minutes, 24/7. The first-pass investigation is done by the time a human looks, not driven by one.",
          "That is the core difference in shape: an assistant helps an analyst investigate; an AI SOC does the first-pass investigation and hands the analyst a sourced verdict and a recommended action to approve."
        ]
      },
      {
        "h2": "How the two differ",
        "paragraphs": [
          "Neither is simply better; they are built around different assumptions. The honest way to choose is to be clear about what each assumes and what you actually need."
        ],
        "bullets": [
          "Interaction: Copilot is prompted by an analyst; OwlSOC investigates every alert without being asked.",
          "Coverage: Copilot helps with the incident in front of a person; OwlSOC investigates all of them, including the 3am alert nobody is awake for.",
          "Scope: Copilot is Microsoft-centric; OwlSOC investigates Microsoft Sentinel and Defender and AWS Security Hub.",
          "Pricing: OwlSOC publishes its prices, from £495 per environment per month; evaluate Copilot on its current Microsoft licensing terms.",
          "Data: OwlSOC connects read-only by default, offers UK/EU data residency, and does not train models on your data."
        ]
      },
      {
        "h2": "Where Microsoft Security Copilot may be the better fit",
        "paragraphs": [
          "It would be dishonest to pretend OwlSOC is the right answer for everyone. If your team is entirely inside the Microsoft ecosystem, has analysts who want an assistant to work faster within Microsoft's tools, and prefers to consolidate on Microsoft licensing, Security Copilot is a strong, deeply integrated option with Microsoft behind it.",
          "OwlSOC is the better fit if you want the investigation done for you rather than assisted, want every alert worked without an analyst prompting it, need AWS covered alongside Microsoft, or value published pricing, a read-only default and UK/EU residency. Some teams even run both: Copilot to assist analysts, an AI SOC to clear the first-pass triage before it reaches them."
        ]
      },
      {
        "h2": "Trying OwlSOC",
        "paragraphs": [
          "OwlSOC connects read-only to Microsoft Sentinel, Microsoft Defender (Endpoint and Office) and AWS Security Hub, with no agents to install, and is usually investigating live alerts within about 48 hours of access. Every verdict is hedged and every claim is sourced, so your team keeps full ownership of the decision, and containment stays human-approved.",
          "It starts with a £495, 30-day fully-refundable pilot on one environment, so you can compare it against your current approach on your own alerts before committing."
        ]
      }
    ],
    "faqs": [
      {
        "q": "How is OwlSOC different from Microsoft Security Copilot?",
        "a": "Microsoft Security Copilot is an AI assistant an analyst prompts for help across Microsoft's security products. OwlSOC is an AI SOC that investigates every alert on its own and returns a hedged verdict with an evidence-linked timeline. Copilot assists a person investigating; OwlSOC does the first-pass investigation itself and hands over a sourced result."
      },
      {
        "q": "Does OwlSOC only work with Microsoft, like Security Copilot?",
        "a": "No. OwlSOC connects read-only to Microsoft Sentinel and Microsoft Defender (Endpoint and Office) and to AWS Security Hub, so it investigates alerts across Microsoft and AWS. It sits on top of the tools you already run rather than being tied to a single ecosystem."
      },
      {
        "q": "Is OwlSOC cheaper than Microsoft Security Copilot?",
        "a": "OwlSOC publishes its pricing — from £495 per monitored environment per month, billed monthly with no minimum term — so you can compare directly. Microsoft Security Copilot should be evaluated on its current Microsoft licensing terms. Which is better value depends on your ecosystem and whether you want investigation done for you or an assistant for your analysts."
      },
      {
        "q": "Can I use OwlSOC and Microsoft Security Copilot together?",
        "a": "Yes. They are different shapes and can coexist: Copilot assists your analysts within Microsoft's tools, while OwlSOC does the first-pass investigation on every alert before it reaches them. OwlSOC connects read-only and keeps containment human-approved."
      }
    ],
    "related": [
      { "label": "What is an AI SOC?", "href": "/ai-soc/" },
      { "label": "Microsoft Sentinel alert triage", "href": "/microsoft-sentinel/" },
      { "label": "Microsoft Defender investigation", "href": "/microsoft-defender/" },
      { "label": "UK AI SOC & data residency", "href": "/uk-ai-soc/" }
    ]
  },
  "investigate-aitm-token-theft": {
    "slug": "investigate-aitm-token-theft",
    "eyebrow": "Alert playbook",
    "metaTitle": "Investigating AiTM Token Theft Alerts | OwlSOC",
    "metaDescription": "How OwlSOC investigates AiTM token-theft alerts in Microsoft Defender and Sentinel: what it checks, the hedged verdict, and who approves any action.",
    "h1": "Investigating adversary-in-the-middle (AiTM) token theft",
    "lede": "Adversary-in-the-middle (AiTM) attacks steal a session token after the user has passed MFA, so the sign-in looks legitimate. That makes these among the hardest alerts to triage by eye. Here is how OwlSOC investigates an AiTM token-theft alert from Microsoft Defender or Sentinel — what it correlates, the verdict it returns, and how containment stays human-approved.",
    "sections": [
      {
        "h2": "Why AiTM alerts are hard to triage",
        "paragraphs": [
          "In an AiTM attack, a phishing proxy sits between the user and the real sign-in page, captures the session token after MFA succeeds, and replays it. Because MFA was satisfied, the resulting sign-in can look ordinary: valid user, valid token, sometimes a familiar-looking client. The tell is in the correlation — an unfamiliar IP or ASN, an impossible-travel pattern, a new mail rule created moments later, an OAuth grant, or a token used from two places at once.",
          "That is exactly the kind of cross-signal reasoning that gets skipped when an analyst has nine seconds and a full queue. It is also exactly what an AI SOC is for."
        ]
      },
      {
        "h2": "What OwlSOC checks",
        "paragraphs": [
          "When an AiTM-style alert fires, OwlSOC pulls the sign-in and the signals around it and reasons across them rather than judging the sign-in alone."
        ],
        "bullets": [
          "The sign-in itself: IP, ASN, location, device and client, against the account's baseline.",
          "Token behaviour: reuse from a second location, unusual session lifetime, or replay indicators.",
          "What happened next: new inbox or forwarding rules, OAuth consent grants, mailbox access, or privilege changes.",
          "Identity context: the user's normal pattern, and whether other accounts show the same signature."
        ]
      },
      {
        "h2": "The verdict, and the evidence behind it",
        "paragraphs": [
          "OwlSOC returns a hedged verdict — likely true positive, likely false positive, or uncertain and needs review — with a calibrated confidence and an evidence-linked timeline. Every claim cites the source log or pivot ID, so your analyst can open any step and check it against the original record in Defender or Sentinel, and disagree if the evidence does not hold. It maps the activity to MITRE ATT&CK so the technique is named, not guessed.",
          "It never returns \"confirmed\". For a token-theft pattern where a real user's context is ambiguous, that hedge is the point: a calibrated maybe with the working shown beats a false certainty."
        ]
      },
      {
        "h2": "Containment stays human-approved",
        "paragraphs": [
          "For a likely AiTM compromise, OwlSOC will recommend an action — commonly revoking the active sessions and reviewing any new mail rules or OAuth grants — but it does not act on its own. The recommendation waits for a human on your team to approve the specific action, and it only executes on the write scopes you have granted. By default the connection is read-only. Every action is logged, and revoking a session is reversible.",
          "This is a synthetic scenario for illustration; the alerts, identities and IPs here are not real customer data. Connected to your tenant, the investigation runs on your own Defender and Sentinel signals."
        ]
      }
    ],
    "faqs": [
      {
        "q": "What is an adversary-in-the-middle (AiTM) attack?",
        "a": "AiTM is a phishing technique where a proxy sits between the user and the real sign-in page, captures the session token after MFA succeeds, and replays it to access the account. Because MFA was passed, the sign-in can look legitimate, which is why these alerts need cross-signal correlation to triage."
      },
      {
        "q": "How does OwlSOC investigate an AiTM token-theft alert?",
        "a": "It correlates the sign-in with token behaviour, subsequent actions like new mail rules or OAuth grants, and the account's baseline, then returns a hedged verdict with an evidence-linked timeline and a MITRE ATT&CK mapping. Every claim traces back to the source log in Defender or Sentinel."
      },
      {
        "q": "Will OwlSOC revoke the session automatically?",
        "a": "No. It recommends an action such as revoking the sessions, but a human on your team approves it before anything runs, and only on the write scopes you have granted. By default OwlSOC is read-only. Session revocation is reversible and every action is logged."
      },
      {
        "q": "Does OwlSOC work with Microsoft Defender and Sentinel for these alerts?",
        "a": "Yes. OwlSOC connects read-only to Microsoft Defender (Endpoint and Office) and Microsoft Sentinel, which is where AiTM and token-theft signals surface, and also to AWS Security Hub. It investigates the alerts those tools raise rather than replacing them."
      }
    ],
    "related": [
      { "label": "Microsoft Defender investigation", "href": "/microsoft-defender/" },
      { "label": "Investigating OAuth consent grant abuse", "href": "/oauth-consent-grant-abuse/" },
      { "label": "Investigating impossible-travel alerts", "href": "/impossible-travel-alert/" },
      { "label": "How we evaluate OwlSOC", "href": "/evaluation/" }
    ]
  },
  "oauth-consent-grant-abuse": {
    "slug": "oauth-consent-grant-abuse",
    "eyebrow": "Alert playbook",
    "metaTitle": "Investigating Malicious OAuth Consent Grants | OwlSOC",
    "metaDescription": "How OwlSOC investigates malicious OAuth consent-grant alerts in Microsoft 365: what it checks, the hedged verdict, and human-approved containment.",
    "h1": "Investigating malicious OAuth consent grants",
    "lede": "Illicit OAuth consent grants let an attacker keep access to a mailbox or tenant without a password, surviving password resets and MFA. The alert is easy to miss and easy to dismiss. Here is how OwlSOC investigates an OAuth consent-grant alert in Microsoft 365 — what it checks, the verdict it returns, and how containment stays under your control.",
    "sections": [
      {
        "h2": "Why OAuth consent abuse slips through",
        "paragraphs": [
          "In a consent-grant attack, a user is tricked into approving a malicious application's request for permissions — often to read mail and files, or send on their behalf. Once granted, the app has token-based access that does not depend on the user's password, so resetting credentials or enforcing MFA does not remove it. The grant itself can look like routine app onboarding.",
          "Triaging it means asking the right questions about the app and the permissions, not just noting that a consent happened. That context is what usually gets skipped under load."
        ]
      },
      {
        "h2": "What OwlSOC checks",
        "paragraphs": [
          "When a consent-grant alert fires, OwlSOC investigates the application and the grant in context."
        ],
        "bullets": [
          "The application: publisher, age, prevalence in your tenant, and whether it is known or unfamiliar.",
          "The permissions: how broad and how sensitive the granted scopes are, especially mail and offline access.",
          "Who consented and how: the user, the sign-in context, and whether it followed a suspicious sign-in.",
          "What followed: mailbox access, forwarding rules, or data access consistent with abuse."
        ]
      },
      {
        "h2": "The verdict, and the evidence behind it",
        "paragraphs": [
          "OwlSOC returns a hedged verdict — likely true positive, likely false positive, or uncertain and needs review — with calibrated confidence and an evidence-linked timeline. Every claim cites its source record, so your team can pivot back to the exact consent event and app registration in Microsoft 365 and verify it. The activity is mapped to MITRE ATT&CK.",
          "Because a legitimate business app and a malicious one can look similar at first glance, the hedge and the sourced reasoning matter: you see why OwlSOC leaned the way it did, and can overrule it."
        ]
      },
      {
        "h2": "Containment stays human-approved",
        "paragraphs": [
          "For a likely malicious grant, OwlSOC will recommend an action — commonly revoking the app's consent and the associated tokens — but a human on your team approves the specific action before it runs, and only on the write scopes you have granted. Read-only by default, every action logged, and reversible actions undoable.",
          "This is a synthetic scenario for illustration; the app, user and tenant are not real customer data. On your tenant, the investigation runs on your own Microsoft 365 signals."
        ]
      }
    ],
    "faqs": [
      {
        "q": "What is a malicious OAuth consent grant?",
        "a": "It is an attack where a user approves a malicious application's request for permissions — often to read mail or send on their behalf. The app then has token-based access that survives password resets and MFA, because it does not rely on the user's credentials."
      },
      {
        "q": "How does OwlSOC investigate an OAuth consent-grant alert?",
        "a": "It examines the application's publisher and prevalence, the sensitivity of the granted permissions, the consent context, and any follow-on mailbox activity, then returns a hedged verdict with an evidence-linked timeline and MITRE ATT&CK mapping. Every claim traces back to the source event in Microsoft 365."
      },
      {
        "q": "Can OwlSOC revoke the app's consent automatically?",
        "a": "No. It recommends revoking the consent and tokens, but a human on your team approves the action before it runs, and only on the write scopes you have granted. By default OwlSOC is read-only, and every action is logged."
      },
      {
        "q": "Which Microsoft signals does this use?",
        "a": "OwlSOC connects read-only to Microsoft Defender for Office and Microsoft Sentinel, where consent-grant and related identity signals surface. It investigates the alerts those tools raise rather than replacing them."
      }
    ],
    "related": [
      { "label": "Microsoft Defender investigation", "href": "/microsoft-defender/" },
      { "label": "Investigating AiTM token theft", "href": "/investigate-aitm-token-theft/" },
      { "label": "Microsoft Sentinel alert triage", "href": "/microsoft-sentinel/" },
      { "label": "How we evaluate OwlSOC", "href": "/evaluation/" }
    ]
  },
  "impossible-travel-alert": {
    "slug": "impossible-travel-alert",
    "eyebrow": "Alert playbook",
    "metaTitle": "Investigating Impossible Travel Sign-in Alerts | OwlSOC",
    "metaDescription": "Impossible-travel alerts are notorious for false positives. How OwlSOC investigates one, returns a hedged verdict, and keeps a human in control.",
    "h1": "Investigating impossible-travel sign-in alerts",
    "lede": "Impossible-travel alerts fire when one account signs in from two places too far apart to travel between in the time elapsed. They are useful — and notorious for false positives from VPNs, mobile networks and cloud egress. Here is how OwlSOC investigates one, separates the benign from the real, and keeps containment human-approved.",
    "sections": [
      {
        "h2": "Why impossible travel is so noisy",
        "paragraphs": [
          "The alert is a good idea with a high false-positive rate. A VPN or corporate proxy can place a user in another country; a phone switching from Wi-Fi to a mobile network can look like a second location; cloud services sign in on the user's behalf from data-centre IPs. Each of these trips the rule without any compromise.",
          "The cost of that noise is real: teams start ignoring impossible-travel alerts, and the one that actually matters — a token replayed from an attacker's location — gets lost among the benign ones. The fix is not a better threshold; it is investigating each alert in context."
        ]
      },
      {
        "h2": "What OwlSOC checks",
        "paragraphs": [
          "OwlSOC treats an impossible-travel alert as a question to answer, not a verdict to accept."
        ],
        "bullets": [
          "The two sign-ins: IPs, ASNs, and whether either is a known VPN, proxy, or cloud egress range.",
          "The account baseline: where this user normally signs in from, and on what devices.",
          "Corroborating signals: token reuse, new mail rules, MFA prompts, or failed attempts around the same time.",
          "Whether the pattern is isolated to one account or shared across several."
        ]
      },
      {
        "h2": "The verdict, and the evidence behind it",
        "paragraphs": [
          "OwlSOC returns a hedged verdict — likely true positive, likely false positive, or uncertain and needs review — with calibrated confidence and an evidence-linked timeline. Where the second location is a known VPN or the behaviour matches the user's baseline, it will lean towards likely false positive and show why; where a token appears replayed from an unfamiliar network with follow-on activity, it will lean the other way. Every claim cites the source log so your team can verify it, and the activity is mapped to MITRE ATT&CK.",
          "Ambiguous cases are surfaced as needs review rather than force-fit into a verdict. For an alert type this prone to false positives, a calibrated maybe with the reasoning attached is far more useful than a confident guess."
        ]
      },
      {
        "h2": "Containment stays human-approved",
        "paragraphs": [
          "If the investigation points to a real compromise, OwlSOC recommends an action — commonly revoking sessions and prompting a credential reset — but a human on your team approves it before anything runs, and only on the write scopes you have granted. Read-only by default, every action logged, reversible actions undoable.",
          "This is a synthetic scenario for illustration; the accounts and IPs are not real customer data. On your tenant, the investigation runs on your own Sentinel and Defender sign-in signals."
        ]
      }
    ],
    "faqs": [
      {
        "q": "Why do impossible-travel alerts produce so many false positives?",
        "a": "Because VPNs, corporate proxies, mobile networks and cloud services can place a legitimate user in an unexpected location. Each can trip the rule without any compromise, which is why these alerts need per-alert investigation rather than a raw threshold to be useful."
      },
      {
        "q": "How does OwlSOC tell a real impossible-travel compromise from noise?",
        "a": "It correlates the two sign-ins with the account's baseline, checks whether either IP is a known VPN or cloud egress range, and looks for corroborating signals like token reuse or new mail rules. It then returns a hedged verdict with the sourced evidence, leaning false positive for known-benign patterns and flagging genuine ambiguity for review."
      },
      {
        "q": "Does OwlSOC lock the account automatically?",
        "a": "No. It recommends an action such as revoking sessions or prompting a reset, but a human on your team approves it before it runs, and only on the write scopes you have granted. OwlSOC is read-only by default and logs every action."
      },
      {
        "q": "Which tools does this work with?",
        "a": "OwlSOC connects read-only to Microsoft Sentinel and Microsoft Defender, where sign-in and impossible-travel signals surface, and to AWS Security Hub. It investigates the alerts those tools raise."
      }
    ],
    "related": [
      { "label": "Microsoft Sentinel alert triage", "href": "/microsoft-sentinel/" },
      { "label": "Investigating AiTM token theft", "href": "/investigate-aitm-token-theft/" },
      { "label": "How we evaluate OwlSOC", "href": "/evaluation/" },
      { "label": "Microsoft Defender investigation", "href": "/microsoft-defender/" }
    ]
  },
  "encoded-powershell-alert": {
    "slug": "encoded-powershell-alert",
    "eyebrow": "Alert playbook",
    "metaTitle": "Investigating Encoded PowerShell Alerts | OwlSOC",
    "metaDescription": "Encoded PowerShell may be an attack or a legit admin script. How OwlSOC investigates the Microsoft Defender alert, decodes intent, and keeps a human in control.",
    "h1": "Investigating encoded PowerShell execution alerts",
    "lede": "Encoded or obfuscated PowerShell is a classic attacker technique — and also something legitimate management tools do every day. That ambiguity is what makes the alert hard. Here is how OwlSOC investigates an encoded-PowerShell alert from Microsoft Defender for Endpoint, works out intent from the evidence, and keeps containment human-approved.",
    "sections": [
      {
        "h2": "Why encoded PowerShell is ambiguous",
        "paragraphs": [
          "A base64-encoded or obfuscated PowerShell command is a common way to hide a malicious payload — but encoding is also used routinely by legitimate software deployment, configuration management and monitoring tools. The presence of encoding is a signal, not a verdict. Deciding whether it matters means decoding the command, understanding the process tree it ran in, and checking what it actually did.",
          "Under a busy queue, that work often gets shortcut into \"probably fine\" or \"probably bad\", which is how real threats get cleared and benign admin scripts get escalated."
        ]
      },
      {
        "h2": "What OwlSOC checks",
        "paragraphs": [
          "OwlSOC investigates the execution rather than the encoding alone."
        ],
        "bullets": [
          "The decoded command and what it attempts: downloads, in-memory execution, persistence, credential access.",
          "The process tree: the parent process and how PowerShell was invoked, for example spawned by an Office app.",
          "The host and account context: is this a known management pattern on this device, or out of character.",
          "Network and follow-on activity: outbound connections, dropped files, or lateral movement."
        ]
      },
      {
        "h2": "The verdict, and the evidence behind it",
        "paragraphs": [
          "OwlSOC returns a hedged verdict — likely true positive, likely false positive, or uncertain and needs review — with calibrated confidence and an evidence-linked timeline. It decodes and explains the command in plain language rather than handing you a screen of raw payload, and every claim cites the source Defender record so your team can verify it. The behaviour is mapped to MITRE ATT&CK.",
          "Where the script matches a known management pattern it will lean towards likely false positive and show why; where the decoded payload reaches out and executes in memory, it will lean the other way — with the reasoning attached either way."
        ]
      },
      {
        "h2": "Containment stays human-approved",
        "paragraphs": [
          "For a likely malicious execution, OwlSOC recommends an action — commonly isolating the device or blocking the indicator — but a human on your team approves the specific action before it runs, and only on the write scopes you have granted. Isolating a device is high blast-radius, so this is exactly the kind of action that stays human-approved. Read-only by default, every action logged, and reversible actions undoable.",
          "This is a synthetic scenario for illustration; the host, command and indicators are not real customer data. On your tenant, the investigation runs on your own Defender for Endpoint signals."
        ]
      }
    ],
    "faqs": [
      {
        "q": "Is encoded PowerShell always malicious?",
        "a": "No. Encoding is a common attacker technique but also used routinely by legitimate deployment, configuration and monitoring tools. The alert is a signal to investigate, not a verdict — deciding whether it matters requires decoding the command and understanding what it did."
      },
      {
        "q": "How does OwlSOC investigate an encoded-PowerShell alert?",
        "a": "It decodes the command, examines the process tree and host context, and checks for downloads, in-memory execution, persistence or follow-on network activity, then returns a hedged verdict with an evidence-linked timeline and MITRE ATT&CK mapping. Every claim traces back to the source Defender record."
      },
      {
        "q": "Will OwlSOC isolate the device automatically?",
        "a": "No. Isolating a device is a high blast-radius action, so it stays human-approved: OwlSOC recommends it, and a person on your team approves before it runs, only on the write scopes you have granted. OwlSOC is read-only by default and logs every action."
      },
      {
        "q": "Which tool does this use?",
        "a": "OwlSOC connects read-only to Microsoft Defender for Endpoint, where encoded-PowerShell and process-execution signals surface. It also connects to Microsoft Sentinel and AWS Security Hub, investigating the alerts those tools raise."
      }
    ],
    "related": [
      { "label": "Microsoft Defender investigation", "href": "/microsoft-defender/" },
      { "label": "Investigating AiTM token theft", "href": "/investigate-aitm-token-theft/" },
      { "label": "Is an autonomous SOC safe?", "href": "/is-an-autonomous-soc-safe/" },
      { "label": "How we evaluate OwlSOC", "href": "/evaluation/" }
    ]
  },
  "evaluation": {
    "slug": "evaluation",
    "eyebrow": "Evaluation",
    "metaTitle": "How We Evaluate OwlSOC, Including Where It Falls Short",
    "metaDescription": "How OwlSOC is evaluated before it touches your tenant: the scenario set, how we score, and current results including a false-positive bar we do not yet meet.",
    "h1": "How we evaluate OwlSOC, including where it falls short",
    "lede": "Most security vendors publish the numbers that flatter them. We would rather show you how we test OwlSOC, what it gets right, and where it currently falls short — because a tool you are about to give access to your tenant deserves that. This is the durable version; the running commentary lives on our blog.",
    "sections": [
      {
        "h2": "Why we publish this",
        "paragraphs": [
          "Every AI SOC claims accuracy. Almost none show their working, and none we have seen publish a bar they fail. We think that is backwards. If you are evaluating a tool that will read your security data and recommend containment, you should be able to see how it is tested and where its limits are before you commit.",
          "So we publish our evaluation method and our current results, including the parts that are not finished. It is the same standard we would want from a vendor asking for access to our environment."
        ]
      },
      {
        "h2": "The evaluation set",
        "paragraphs": [
          "Before any release, we validate OwlSOC against a fixed set of real-world attack scenarios built from the kinds of alerts our connectors actually surface. They are synthetic — no customer data — but modelled on real techniques across identity, endpoint and cloud."
        ],
        "bullets": [
          "Adversary-in-the-middle (AiTM) token theft",
          "Encoded and obfuscated PowerShell execution",
          "Malicious OAuth consent grants",
          "Mass exfiltration and unusual data access",
          "Impossible-travel and anomalous sign-ins, including benign look-alikes",
          "And other identity, endpoint and AWS scenarios"
        ]
      },
      {
        "h2": "How we score it",
        "paragraphs": [
          "For each scenario there is an expected outcome: the right hedged verdict — likely true positive, likely false positive, or uncertain and needs review — supported by a correctly sourced timeline. We check both. A right verdict for the wrong reasons, or with a timeline that does not trace back to real evidence, does not pass.",
          "We also care about false positives specifically — flagging benign activity as malicious — because a tool that cries wolf is a tool teams learn to ignore. So the benign look-alikes in the set matter as much as the attacks."
        ]
      },
      {
        "h2": "The current results, including the bar we fail",
        "paragraphs": [
          "Most scenarios reach the expected verdict with a sourced timeline behind them. But we run OwlSOC in two tiers, and they do not perform equally. The AI investigation tier does the deeper reasoning; the standard deterministic tier scores every alert with repeatable rules and no calibrated confidence.",
          "As of today, the deterministic tier does not yet meet our own false-positive target — it flags more benign cases than we are willing to accept as the finished bar. We are not rounding that up. It is on the roadmap, it is measured every release, and we would rather you knew it now than discovered it later."
        ]
      },
      {
        "h2": "What this does and does not tell you",
        "paragraphs": [
          "A fixed test set proves the reasoning works on known scenarios. It does not prove anything about your environment, your alerts, or your baseline — no benchmark can. That is not a hedge to duck the question; it is the reason the pilot exists.",
          "The £495, 30-day, fully-refundable pilot is the real test: OwlSOC runs on your own alerts for a month, and if it does not earn its keep, you ask for the money back. The evaluation set is how we hold ourselves to a standard between releases; the pilot is how you hold us to one on your data."
        ]
      }
    ],
    "faqs": [
      {
        "q": "How is OwlSOC evaluated before it connects to my environment?",
        "a": "Each release is validated against a fixed set of synthetic, real-world attack scenarios across identity, endpoint and cloud. For each, OwlSOC must reach the expected hedged verdict with a correctly sourced timeline. It is a defined test set, not a guarantee about any specific environment, which is why the refundable pilot exists."
      },
      {
        "q": "Does OwlSOC pass every scenario in the evaluation set?",
        "a": "Most scenarios reach the expected verdict with a sourced timeline. But the standard deterministic tier does not yet meet our own false-positive target, and we publish that rather than hide it. The AI investigation tier does the deeper reasoning; the deterministic bar is measured every release and is on the roadmap."
      },
      {
        "q": "Why publish a bar you currently fail?",
        "a": "Because a tool you are about to give access to your tenant deserves an honest account of its limits, and because no other AI SOC we have seen publishes one. Showing where OwlSOC falls short is how we earn the trust to say where it does well."
      },
      {
        "q": "What if OwlSOC gets an investigation wrong on my data?",
        "a": "It will sometimes, the same way an analyst will, which is why every verdict is hedged and every claim is sourced. Your team can open the exact log line behind any conclusion and disagree with it. Ambiguous cases are flagged as needs review rather than miscalled, and the refundable pilot means the proof sits on your data before you commit."
      }
    ],
    "related": [
      { "label": "How we test OwlSOC (blog)", "href": "/blog/how-we-test-our-ai-soc/" },
      { "label": "Is an autonomous SOC safe?", "href": "/is-an-autonomous-soc-safe/" },
      { "label": "What is an AI SOC?", "href": "/ai-soc/" },
      { "label": "AI SOC vs MDR", "href": "/ai-soc-vs-mdr/" }
    ]
  },
  "is-an-autonomous-soc-safe": {
    "slug": "is-an-autonomous-soc-safe",
    "eyebrow": "Autonomy & safety",
    "metaTitle": "Is an Autonomous SOC Safe? The Case for a Human | OwlSOC",
    "metaDescription": "Autonomous and agentic SOC tools promise to investigate and act alone. The honest safety case for a human in the loop, and how OwlSOC draws the line.",
    "h1": "Is an autonomous SOC safe?",
    "lede": "Autonomous, or agentic, SOC tools promise to investigate alerts and take action without a human. The investigation part is a genuine step forward. The action part is where safety is won or lost. This is the honest case for keeping a human in the loop on anything that changes your environment, and how OwlSOC draws that line by default.",
    "sections": [
      {
        "h2": "What people mean by an autonomous SOC",
        "paragraphs": [
          "\"Autonomous SOC\" and \"agentic SOC\" usually describe a tool that triages an alert, investigates it, decides what it is, and then acts on that decision — isolating a device, revoking a session, blocking an indicator — without waiting for a person. The pitch is speed and scale: no analyst bottleneck, no queue, response in seconds.",
          "It is worth separating the two halves of that claim. Autonomous investigation — reading the logs, correlating signals, writing up a verdict — is low-risk and genuinely valuable, because getting it wrong costs you a second opinion, not an outage. Autonomous action is a different risk category, because getting it wrong can lock out a real user, isolate a production host, or break a business process at 3am with nobody watching."
        ]
      },
      {
        "h2": "Where autonomy helps, and where it bites",
        "paragraphs": [
          "The useful question is not \"autonomous or not\" but \"autonomous at which step\". Investigation is bounded: the worst case is a wrong verdict a human can overrule. Containment is unbounded: the worst case is real-world disruption that is hard to undo and happens while everyone is asleep.",
          "That asymmetry is why a blanket \"it acts on its own\" is a red flag, not a feature. The blast radius of an automated action is the whole point to reason about: how reversible is it, who is affected if it fires on a false positive, and can you get it back."
        ],
        "bullets": [
          "Low blast radius, safe to automate: reading logs, correlating, writing a verdict, opening a case.",
          "High blast radius, needs a human: isolating a device, disabling an account, revoking sessions, blocking at the edge.",
          "The test for any action: if it fired right now on a false positive, what breaks, and how fast can you reverse it?"
        ]
      },
      {
        "h2": "The safety case for a human in the loop",
        "paragraphs": [
          "Keeping a person on the approval step is not nostalgia for manual work. It is three concrete safeguards. Reversibility: a human can weigh whether an action can be undone before it runs. Least privilege: the tool can only do what you have explicitly granted, so an over-confident verdict cannot reach beyond its scope. Accountability: every recommended and approved action is logged, so there is an audit trail rather than a black-box decision.",
          "Done well, the human step does not cost you much time. The investigation is already finished and written up; the person is approving a recommended action with the evidence in front of them, not redoing the work. The slow part of security is the investigation, and that is the part the AI removes."
        ]
      },
      {
        "h2": "How OwlSOC draws the line",
        "paragraphs": [
          "OwlSOC investigates autonomously and stops at the point of action. It connects read-only by default, so out of the box it cannot change anything in your environment at all. It produces a hedged verdict — likely true positive, likely false positive, or uncertain and needs review — with an evidence-linked timeline, and recommends a next action.",
          "That action only runs after a human on your team approves the specific action, and only on the write scopes you have explicitly granted. The API enforces this, not the interface. Everything is logged. Reversible actions can be undone in one click; the few that cannot be reversed are flagged and need an explicit extra confirmation before approval. It is not autonomous at the point where autonomy would be dangerous."
        ]
      },
      {
        "h2": "Questions to ask any \"autonomous\" vendor",
        "paragraphs": [
          "If you are evaluating a tool that markets autonomy, these questions separate a safe design from a risky one. The answers matter more than the demo."
        ],
        "bullets": [
          "By default, can the tool change my environment, or is it read-only until I grant more?",
          "Which actions can it take without a human, and what is the blast radius of each?",
          "Is every action scoped to permissions I explicitly grant, and enforced server-side?",
          "Which actions are reversible, and how do I undo one?",
          "Is there a complete, exportable audit trail of what it did and why?",
          "When it is unsure, does it act anyway or flag for review?"
        ]
      },
      {
        "h2": "The honest limits",
        "paragraphs": [
          "A human-in-the-loop design does not make the investigation infallible. OwlSOC will get cases wrong, the same way an analyst will, which is why the verdict stays hedged and ambiguous cases are surfaced as needs review rather than miscalled. The safeguard is not that it is always right; it is that a person decides before anything changes, and can trace every claim back to the source log.",
          "It also depends on that person acting. Keeping a human in the loop means the loop has to close — someone reviews the recommendation and approves or rejects it. OwlSOC shortens the path from alert to an informed decision; it does not, by design, make the containment decision for you."
        ]
      }
    ],
    "faqs": [
      {
        "q": "Is an autonomous SOC safe?",
        "a": "Autonomous investigation is safe and useful — the worst case is a wrong verdict a human can overrule. Autonomous action is the risk: a tool that isolates devices or disables accounts on its own can disrupt real users on a false positive, at a time when nobody is watching. The safe pattern is autonomous investigation with a human approving anything that changes your environment. OwlSOC works this way and is read-only by default."
      },
      {
        "q": "What is the difference between an autonomous and a human-in-the-loop SOC?",
        "a": "An autonomous (or agentic) SOC investigates and then acts on its decision without a person. A human-in-the-loop SOC investigates autonomously but requires a human to approve any action that changes your environment. The investigation speed is the same; the difference is who authorises containment. OwlSOC is human-in-the-loop: it recommends, a person approves, and execution is limited to the write scopes you have granted."
      },
      {
        "q": "Can OwlSOC take actions without my approval?",
        "a": "No. OwlSOC connects read-only by default, so it cannot change anything until you grant write access. Even then, an action only runs after a human on your team approves that specific action, and only on the scopes you granted. Everything is logged, reversible actions can be undone, and non-reversible ones are flagged before approval."
      },
      {
        "q": "Does keeping a human in the loop make response slower?",
        "a": "Not meaningfully. The slow part of security is the investigation, and that is done autonomously in minutes. By the time a human is involved, the case is fully written up with a hedged verdict and a recommended action, so they are approving with the evidence in front of them rather than redoing the work."
      },
      {
        "q": "Is OwlSOC an autonomous SOC?",
        "a": "OwlSOC is autonomous at investigation and human-approved at action. It triages and investigates every alert on its own and returns a sourced verdict, but it does not contain threats by itself: a human approves any action, execution is write-grant-gated, and the default connection is read-only. It is deliberately not autonomous at the point where autonomy carries real-world risk."
      }
    ],
    "related": [
      { "label": "What is an AI SOC?", "href": "/ai-soc/" },
      { "label": "AI SOC vs MDR", "href": "/ai-soc-vs-mdr/" },
      { "label": "Why we gave our AI SOC no write access", "href": "/blog/autonomous-soc-human-approval/" },
      { "label": "How we evaluate OwlSOC", "href": "/evaluation/" }
    ]
  },
  "ai-soc-pricing": {
    "slug": "ai-soc-pricing",
    "eyebrow": "Pricing",
    "metaTitle": "How Much Does an AI SOC Cost? Pricing Guide | OwlSOC",
    "metaDescription": "Most AI SOC vendors hide pricing behind a demo. An honest map of how AI SOC and MDR tools charge, and exactly what OwlSOC costs per environment.",
    "h1": "How much does an AI SOC cost?",
    "lede": "Most AI SOC vendors will not show you a price until you have sat through a demo. That makes the category hard to compare and easy to overspend in. Here is an honest map of how these tools actually charge, what drives the number, and exactly what OwlSOC costs — published, because we think you should be able to see it before you talk to us.",
    "sections": [
      {
        "h2": "Why AI SOC pricing is hard to compare",
        "paragraphs": [
          "Two things make it difficult. First, most vendors do not publish a price at all — the pricing page says \"book a demo\", so you cannot compare without entering a sales process. Second, the ones that do publish price on different units: per investigation, per endpoint, per asset, per user, or per environment. A cheap-looking per-endpoint price and a cheap-looking per-investigation price can invert completely depending on your estate.",
          "The result is that a like-for-like comparison is real work. The best you can do is understand the pricing models, work out which unit matches your environment, and push every shortlisted vendor for a real number against your actual volume."
        ]
      },
      {
        "h2": "The pricing models you will encounter",
        "paragraphs": [
          "Across AI SOC and adjacent MDR tools, most pricing falls into a handful of shapes. None is inherently better; each just rewards a different estate."
        ],
        "bullets": [
          "Per investigation or usage-based: you pay per alert investigated. Predictable if your volume is steady, punishing on a noisy day.",
          "Per endpoint or per asset: common in MDR and EDR-led tools. Scales with your fleet, not your alert volume.",
          "Per user or per seat: scales with headcount, which may or may not track your risk.",
          "Per monitored environment: a flat price per tenant or connected environment, regardless of alert volume.",
          "\"Contact sales\": no published price, negotiated per deal — the most common, and the hardest to compare."
        ]
      },
      {
        "h2": "What actually drives the cost",
        "paragraphs": [
          "Whatever the unit, the number tends to move with a few things: how many environments or endpoints you are covering, how many alerts you generate, which integrations you need, and how much of the response workflow the tool is expected to own. Add-ons like long log retention, compliance reporting, or a managed human layer are where an advertised \"from\" price and the real invoice tend to diverge.",
          "The honest advice is to price against your real volume, not a headline. Ask what a typical month looks like for an estate like yours, and what makes the number go up."
        ]
      },
      {
        "h2": "What OwlSOC costs",
        "paragraphs": [
          "OwlSOC is priced per monitored environment, per month, billed monthly with no minimum term. We publish it because hiding it does not help you.",
          "Standalone is £495 a month per environment: AI investigation on every alert, evidence-linked timelines, MITRE ATT&CK mapping, and the read-only client portal. Core is £1,495 a month per environment: everything in Standalone plus multi-environment support, baseline-deviation signals, recommended actions with human approval, and a full audit trail with undo. Compliance is £2,995 a month per environment: everything in Core plus exportable case reports for your SOC 2, ISO 27001 or GDPR evidence, audit log export, a monthly executive review, and direct founder access.",
          "Every tier starts with a £495, 30-day, fully-refundable pilot on one environment. That is not free — it is a real, refundable commitment — but if OwlSOC does not earn its keep in 30 days, you ask for the money back, by email, with no clause about why."
        ]
      },
      {
        "h2": "AI SOC cost versus the alternatives",
        "paragraphs": [
          "Two comparisons come up most. Against traditional MDR: MDR is commonly priced in five figures a year and structured around annual or multi-year contracts, in exchange for a managed human service. Against building an in-house 24/7 SOC: a genuine round-the-clock team runs north of £500k a year fully loaded and takes months to hire. An AI SOC sits between those on cost and commitment — monthly, no headcount, live in days.",
          "These are cost comparisons, not savings promises. What OwlSOC is worth on your estate depends on your alert volume and what a missed or mishandled alert costs you, which is exactly what the refundable pilot is for."
        ]
      }
    ],
    "faqs": [
      {
        "q": "How much does an AI SOC cost?",
        "a": "It varies widely by pricing model and vendor, and most do not publish a price. Published examples range from a few thousand pounds a month upward, charged per investigation, per endpoint, or per environment. OwlSOC is £495, £1,495 or £2,995 per monitored environment per month, billed monthly with no minimum term, starting with a £495 30-day refundable pilot."
      },
      {
        "q": "Why don't most AI SOC vendors publish pricing?",
        "a": "Usually because pricing is negotiated per deal and depends on volume, integrations and add-ons, so a single published number is hard to commit to. The downside for buyers is that you cannot compare without entering a sales process. OwlSOC publishes its prices so you can decide whether it is worth a conversation before having one."
      },
      {
        "q": "Is an AI SOC cheaper than MDR?",
        "a": "Often, on headline price and commitment: MDR is commonly five figures a year on an annual contract, while an AI SOC like OwlSOC starts at £495 a month with no minimum term. But they are not identical services — MDR includes a managed human team that owns response end to end. Which is better value depends on whether you want to outsource response or keep it in-house with faster investigation."
      },
      {
        "q": "How does OwlSOC charge?",
        "a": "Per monitored environment, per month, billed monthly with no minimum term. Standalone is £495, Core £1,495 and Compliance £2,995 per environment. There is no per-alert or per-endpoint metering, so a noisy day does not change your bill."
      },
      {
        "q": "Is there a free trial?",
        "a": "Not a free one, but a refundable one. OwlSOC starts with a £495, 30-day pilot on one environment. If it does not earn its keep, you ask for a full refund by email, with no clause about why. We chose a refundable paid pilot over a free trial so the engagement is real on both sides."
      }
    ],
    "related": [
      { "label": "AI SOC vs MDR", "href": "/ai-soc-vs-mdr/" },
      { "label": "AI SOC vs hiring a SOC team", "href": "/ai-soc-vs-soc-team/" },
      { "label": "What is an AI SOC?", "href": "/ai-soc/" },
      { "label": "UK AI SOC & data residency", "href": "/uk-ai-soc/" }
    ]
  },
  "uk-ai-soc": {
    "slug": "uk-ai-soc",
    "eyebrow": "UK & data residency",
    "metaTitle": "UK AI SOC with UK/EU Data Residency | OwlSOC",
    "metaDescription": "A UK-based AI SOC for Microsoft Sentinel, Defender and AWS, with UK/EU data residency and no model training. What that means for UK GDPR and procurement.",
    "h1": "A UK-based AI SOC, with UK/EU data residency",
    "lede": "OwlSOC is a UK-based, founder-led AI SOC that investigates alerts from Microsoft Sentinel, Microsoft Defender and AWS. Data stays in the UK or EU, access is read-only by default, and we do not train models on your data. If your security or procurement team cares where alerts are processed and by whom, here is exactly how OwlSOC handles it.",
    "sections": [
      {
        "h2": "Why residency and location matter",
        "paragraphs": [
          "For a UK organisation, where security data is processed is not a detail — it shows up in your UK GDPR obligations, your procurement questionnaires, and often your own customers' requirements. Many of the AI SOC tools on the market are US-based and process data in US regions by default, which can turn a quick evaluation into a data-transfer and due-diligence exercise.",
          "OwlSOC is built to make that part boring. UK-based team, UK/EU data residency, and a data-handling posture designed to answer a procurement questionnaire honestly rather than around it."
        ]
      },
      {
        "h2": "Where your data lives",
        "paragraphs": [
          "OwlSOC processes your alert data in the UK or EU, encrypted in transit and at rest. It connects to your Microsoft and AWS tooling read-only by default, reading only the security signal needed to investigate an alert — the alert, the surrounding logs, and the identity, device and network context — and nothing outside that scope.",
          "There are no agents to install and nothing sits in your traffic path. What OwlSOC can access is exactly what you grant when you onboard, and it is auditable from your side."
        ],
        "bullets": [
          "UK / EU data residency",
          "Encrypted in transit and at rest",
          "Read-only by default; write access is a separate, explicit grant",
          "Access scoped to the security signal, auditable from your side"
        ]
      },
      {
        "h2": "We do not train models on your data",
        "paragraphs": [
          "OwlSOC does not train any model on customer data — ours or a third party's — and that is a contractual commitment that extends to every sub-processor in our pipeline. Investigation happens against your data without learning from it. This is the question that most often trips up AI tooling in procurement, and the answer here is a plain no.",
          "We are happy to walk your security or procurement team through the architecture, the sub-processor list, and the data-processing agreement before you sign anything."
        ]
      },
      {
        "h2": "How this maps to UK GDPR and procurement",
        "paragraphs": [
          "Residency, read-only access, a no-training commitment, and a DPA cover most of what a UK data-protection review asks about a processor. If your organisation works to frameworks like Cyber Essentials, or falls under regimes such as NIS2 or DORA, OwlSOC's posture is designed to slot into that evidence rather than complicate it.",
          "To be clear about what those frameworks are: they are your obligations and your context, not certifications OwlSOC is claiming on your behalf. We will support your evidence-gathering, and we are straight about our own certification status below."
        ]
      },
      {
        "h2": "What OwlSOC is, and is not, certified for",
        "paragraphs": [
          "Honesty matters more than a badge here. OwlSOC is not yet SOC 2 or ISO 27001 certified, and we will not imply otherwise. What we can do today is share our current security posture, our sub-processor list, and our data-processing agreement, and answer your questionnaire directly.",
          "On the Compliance tier, OwlSOC also produces exportable case reports and audit-log exports you can fold into your own SOC 2, ISO 27001 or GDPR evidence — helping you meet your obligations, on the tools you already run."
        ]
      }
    ],
    "faqs": [
      {
        "q": "Is OwlSOC UK-based?",
        "a": "Yes. OwlSOC is a UK-based, founder-led team, and it processes alert data in the UK or EU. It investigates alerts from Microsoft Sentinel, Microsoft Defender and AWS Security Hub for UK and EU organisations."
      },
      {
        "q": "Where is my data stored?",
        "a": "In the UK or EU, encrypted in transit and at rest. OwlSOC connects read-only by default and reads only the security signal needed to investigate an alert. Access is scoped to what you grant at onboarding and is auditable from your side."
      },
      {
        "q": "Do you train AI models on our data?",
        "a": "No. OwlSOC does not train any model on customer data, ours or a third party's, and that is a contractual commitment across every sub-processor in our pipeline. Your data is investigated, not learned from."
      },
      {
        "q": "Is OwlSOC SOC 2 or ISO 27001 certified?",
        "a": "Not yet, and we say so plainly rather than imply otherwise. We are glad to share our current security posture, sub-processor list and data-processing agreement before you sign. On the Compliance tier, OwlSOC also exports case reports and audit logs to support your own SOC 2, ISO 27001 or GDPR evidence."
      },
      {
        "q": "Can you sign a DPA?",
        "a": "Yes. A data-processing agreement is available on request, and we will walk your security or procurement team through it, along with the architecture and sub-processor list, before any paid pilot begins."
      }
    ],
    "related": [
      { "label": "What is an AI SOC?", "href": "/ai-soc/" },
      { "label": "AI SOC vs MDR", "href": "/ai-soc-vs-mdr/" },
      { "label": "Microsoft Sentinel alert triage", "href": "/microsoft-sentinel/" },
      { "label": "How we evaluate OwlSOC", "href": "/evaluation/" }
    ]
  },
  "ai-soc": {
    "slug": "ai-soc",
    "dateModified": "2026-12-03",
    "eyebrow": "AI SOC",
    "metaTitle": "What Is an AI SOC? Definition & How It Works | OwlSOC",
    "metaDescription": "An AI SOC triages and investigates every alert at machine speed; a human approves any action. What it is, how it differs from a traditional SOC, and its limits.",
    "h1": "What is an AI SOC?",
    "lede": "An AI SOC is a security operations capability that uses AI to triage and investigate every security alert at machine speed, then hands a human a clear verdict and a recommended action to approve. The AI does the investigation work; a person stays in control of anything that changes your environment.",
    "sections": [
      {
        "h2": "AI SOC, defined",
        "paragraphs": [
          "An AI SOC (AI security operations centre) is an AI-driven layer over your existing security tools that does the first-pass work of a security operations centre: it triages alerts, correlates the surrounding logs, builds a timeline, and writes up what it found. A traditional SOC does this with analysts on shift. An AI SOC does it on every alert, in minutes, around the clock.",
          "The point is not to remove people. It is to change what the queue looks like by the time a person reads it. Instead of a raw alert with no context, an analyst gets a sourced investigation and a recommended next step, and decides from there."
        ]
      },
      {
        "h2": "How it differs from a traditional SOC and from plain automation",
        "paragraphs": [
          "A traditional SOC is constrained by analyst hours. Not every alert gets a full investigation; depth and consistency vary by shift and by how busy the queue is. An AI SOC removes the hours constraint from triage: every alert is investigated the same way, whether it fires at 11am on a Tuesday or 3am on a Sunday.",
          "It is also more than a SOAR playbook. Automation runs fixed if-this-then-that rules; it cannot reason about an alert it has not seen before or explain why a signal matters. An AI SOC reads the actual evidence, reasons across sources, and produces a narrative a human can check line by line. The difference that matters: automation executes predefined steps, while an AI SOC investigates and explains."
        ],
        "bullets": [
          "Coverage: every alert investigated, not a sample or a nine-second glance.",
          "Latency: a full write-up in minutes, not a place in a queue.",
          "Reasoning: it correlates and explains rather than matching a fixed rule.",
          "Evidence: every claim links back to a source log, so the work is auditable."
        ]
      },
      {
        "h2": "What a good AI SOC does on every alert",
        "paragraphs": [
          "A useful AI SOC turns a single alert into a decision-ready case. It should pull the relevant logs from across your sources, work out what is connected, and present it as something a human can act on without re-doing the investigation themselves."
        ],
        "bullets": [
          "Correlate signals across sources rather than judging the alert in isolation.",
          "Build an evidence-linked timeline where every step cites the source log or pivot.",
          "Map the activity to MITRE ATT&CK so the technique is named, not guessed.",
          "Resolve the affected entities — which user, device, session, and account.",
          "Give a plain-language, hedged verdict: likely true positive, likely false positive, or uncertain — needs review.",
          "Recommend a next action and let a human approve or reject it."
        ]
      },
      {
        "h2": "Where the human stays in the loop",
        "paragraphs": [
          "An AI SOC should investigate and recommend; a human approves anything that touches your environment. The verdict is deliberately hedged — likely true positive, likely false positive, or uncertain — because a calibrated maybe is more honest, and more useful, than a false certainty.",
          "Containment is the line that matters most. A safe AI SOC does not act on its own. Any action — isolating a device, revoking a session — runs only after a person approves that specific action, and only on the write access you have explicitly granted. Everything is logged. Reversible actions can be undone; the few that cannot are flagged before approval."
        ]
      },
      {
        "h2": "Where the limits are",
        "paragraphs": [
          "An AI SOC is not a guarantee and should not be sold as one. It will get cases wrong, the same way a human analyst will, which is why the verdict stays hedged and ambiguous cases are surfaced as needs review rather than miscalled. It reasons over the signals it can see, so its quality depends on the logs and connectors it has access to.",
          "It also depends on a human acting on the output. An AI SOC shortens the path from alert to informed decision; it does not make the decision to contain on your behalf. Treat it as a force multiplier for your team and your existing tooling, not a replacement for either."
        ]
      },
      {
        "h2": "How OwlSOC does it",
        "paragraphs": [
          "OwlSOC is an AI SOC that sits read-only on top of the tools you already run — Microsoft Sentinel, Microsoft Defender (Endpoint and Office), and AWS Security Hub — with no agents to install. (AWS GuardDuty and Entra ID are scoped on request, not shipped today.) It works in two tiers. Standard deterministic triage runs on every alert and returns a score. The AI investigation — calibrated confidence, a root-cause narrative, and the hedged true-positive/false-positive verdict — is the deeper step included in the paid tiers.",
          "Each AI investigation produces an evidence-linked timeline, MITRE ATT&CK mapping, resolved entities, a plain-language verdict, and a recommended action, typically in minutes, 24/7. A human on your team approves any containment before it runs; execution is write-grant-gated. You can review every case in the client portal, where each claim pivots back to its source log, and export case reports (incl. PDF) to support your own SOC 2, ISO 27001, or GDPR reporting.",
          "It starts with a £495, 30-day fully refundable pilot, then from £495 a month per monitored environment — monthly, no minimum term, read-only by default, and live within roughly 48 hours of access."
        ]
      }
    ],
    "faqs": [
      {
        "q": "What is an AI SOC?",
        "a": "An AI SOC is a security operations capability that uses AI to triage and investigate security alerts at machine speed — correlating logs, building an evidence-linked timeline, mapping MITRE ATT&CK, and returning a hedged verdict with a recommended action. Every alert gets a full investigation in minutes, day or night. A human approves any action before it touches your environment."
      },
      {
        "q": "Is an AI SOC the same as MDR?",
        "a": "Not quite. Managed detection and response (MDR) is usually a third-party team, often with its own tooling and a multi-year contract. An AI SOC is a capability that does the investigation work with AI and can sit on top of the security stack you already run. OwlSOC, for example, connects read-only to Microsoft Sentinel, Defender, and AWS rather than replacing them, and your team keeps full visibility into the reasoning behind every case."
      },
      {
        "q": "Does an AI SOC replace analysts?",
        "a": "No. An AI SOC does the first-pass triage and investigation so analysts spend their time on decisions rather than legwork. It produces a sourced verdict and a recommended action; a person reviews it and decides. If you have no analysts, it gives a small team investigation depth they could not otherwise staff; if you do, it clears the queue so they handle the cases that matter."
      },
      {
        "q": "Is an AI SOC safe, or does it act on its own?",
        "a": "A well-built AI SOC does not act on its own. It investigates and recommends; a human approves any containment before it runs, and execution is limited to the write access you have explicitly granted. With OwlSOC, the default connection is read-only, every action is logged, reversible actions can be undone, and the few that cannot are flagged before you approve them."
      },
      {
        "q": "How is an AI SOC different from a SOAR or automation playbook?",
        "a": "Automation and SOAR run fixed, predefined rules and cannot reason about an alert they have not been scripted for. An AI SOC reads the actual evidence, correlates across sources, and explains its reasoning in a way a human can check line by line. Automation executes steps; an AI SOC investigates and explains, then leaves the action to a human."
      },
      {
        "q": "How fast is an AI SOC?",
        "a": "A good AI SOC investigates each alert typically in minutes, 24/7, rather than leaving it in a queue for an analyst. Speed is not the only point — coverage is. Because there is no analyst-hours constraint on triage, every alert gets the same full investigation regardless of the time of day or how busy the queue is."
      }
    ],
    "related": [
      {
        "label": "AI SOC vs MDR",
        "href": "/ai-soc-vs-mdr/"
      },
      {
        "label": "AI SOC vs hiring a SOC team",
        "href": "/ai-soc-vs-soc-team/"
      },
      {
        "label": "Microsoft Sentinel alert triage",
        "href": "/microsoft-sentinel/"
      },
      {
        "label": "Why we gave our AI SOC no write access",
        "href": "/blog/autonomous-soc-human-approval/"
      },
      {
        "label": "AI SOC vs SOAR",
        "href": "/ai-soc-vs-soar/"
      },
      {
        "label": "AI SOC vs XDR",
        "href": "/ai-soc-vs-xdr/"
      }
    ]
  },
  "ai-soc-vs-mdr": {
    "slug": "ai-soc-vs-mdr",
    "dateModified": "2026-12-03",
    "eyebrow": "Comparison",
    "metaTitle": "AI SOC vs MDR: A Fair Comparison | OwlSOC",
    "metaDescription": "AI SOC vs MDR: coverage, latency, transparency, where it runs, who approves actions, and cost. An honest MDR alternative for Sentinel, Defender and AWS.",
    "h1": "AI SOC vs MDR: how the two models actually differ",
    "lede": "An AI SOC investigates every alert in minutes on top of the security tools you already run; traditional MDR pairs human analysts with a managed platform, often triaging a sample under an SLA. The right choice depends on whether you want full coverage and visible reasoning on your existing Sentinel, Defender or AWS estate, or a mature, human-led service you outsource end to end.",
    "sections": [
      {
        "h2": "What each model is",
        "paragraphs": [
          "MDR (Managed Detection and Response) is a mature, human-led service. A provider runs a SOC for you: analysts, often a managed detection platform, defined SLAs, and a contract. It is broad, proven, and has been the default outsourced-security answer for years.",
          "An AI SOC is a different shape. OwlSOC connects read-only to the tooling you already run and investigates the alerts it produces. When an alert fires, it pulls the relevant logs, builds an evidence-linked timeline, maps the activity to MITRE ATT&CK, and returns a plain-language verdict, typically in minutes, 24/7. It investigates and recommends; a human on your team approves any action before it runs."
        ]
      },
      {
        "h2": "Coverage: every alert vs sampled or SLA-queued",
        "paragraphs": [
          "This is the clearest difference. An AI SOC investigates every alert in full, not just the ones an analyst gets to. A mid-sized estate can fire hundreds of alerts a day, and human-led models commonly cope by tiering, sampling, or queuing lower-severity alerts under an SLA. That is a reasonable response to finite analyst hours, but it means quiet, low-scored alerts can sit in a queue.",
          "OwlSOC runs standard deterministic triage on every alert to score it. The AI investigation step, included in the paid tiers, then produces the calibrated confidence, the root-cause narrative, and the hedged verdict. Coverage does not depend on how busy the queue is that night."
        ]
      },
      {
        "h2": "Latency and transparency",
        "paragraphs": [
          "On latency, an AI SOC returns a full investigation typically in minutes, at any hour, because it does not wait for an analyst to pick the ticket up. MDR latency varies by tier and SLA, and human review adds judgement that automation cannot fully replace.",
          "Transparency is where the gap is widest. With MDR you usually receive a summary-level finding from the provider's platform. With OwlSOC you see the reasoning and the source logs: every claim in the timeline cites a source log line or pivot ID, so your team can open any step, check it, and disagree with the verdict. Verdicts stay hedged, likely true positive, likely false positive, or uncertain and needs review, rather than asserting a confirmed threat."
        ],
        "bullets": [
          "Coverage: every alert investigated vs sampled or SLA-queued",
          "Latency: typically in minutes, 24/7 vs varies by SLA and analyst availability",
          "Transparency: source-linked reasoning you can audit vs summary-level findings"
        ]
      },
      {
        "h2": "Where it runs, and who approves actions",
        "paragraphs": [
          "An AI SOC sits on top of your existing stack. OwlSOC connects to Microsoft Sentinel, Microsoft Defender (Endpoint and Office), and AWS Security Hub, read-only by default, with no agents to install and no migration. You are live within roughly 48 hours of granting access. MDR engagements more commonly involve onboarding the provider's tooling and a longer contract; this varies by vendor.",
          "On response, OwlSOC is human-approval-gated and write-grant-gated. It can execute an approved action, such as revoking a session or isolating a device, but only after a human on your team approves the specific action and only on the write scopes you have granted. It is not autonomous. MDR providers typically take defined response actions on your behalf under the terms of the engagement, with their analysts in the loop."
        ]
      },
      {
        "h2": "Cost shape",
        "paragraphs": [
          "The commercial models differ as much as the technical ones. MDR is commonly priced in five figures a year and structured around annual or multi-year contracts. That can be the right fit for an organisation that wants a full service it does not have to operate.",
          "OwlSOC starts from £495 a month per monitored environment, billed monthly with no minimum term. You begin with a £495, 30-day, fully-refundable pilot on one environment, so the proof sits on your own alerts before any commitment. Read-only by default, no agents, live within roughly 48 hours of access."
        ]
      },
      {
        "h2": "When MDR still makes sense",
        "paragraphs": [
          "MDR is the better answer in several cases, and it would be dishonest to pretend otherwise. If you want to fully outsource security operations and have a provider own response end to end, that is what MDR is built for. If your estate spans tooling well beyond Microsoft and AWS, or you need broad coverage across many heterogeneous sources today, a mature MDR may fit better.",
          "Human-led services also bring seasoned analyst judgement, threat-hunting, and relationships that a young product is still building. Some organisations have procurement or regulatory reasons to prefer an established, contracted managed service. The two models are not mutually exclusive: OwlSOC can do first-pass triage so analysts, in-house or via MDR, only handle the cases that warrant a human."
        ],
        "bullets": [
          "You want to fully outsource response, not just triage",
          "Your estate spans tooling well beyond Microsoft and AWS today",
          "You need broad coverage across many heterogeneous sources now",
          "Procurement or regulation favours an established, contracted service"
        ]
      }
    ],
    "faqs": [
      {
        "q": "Is an AI SOC an MDR alternative or a replacement?",
        "a": "It can be either, depending on your needs. For teams that mainly need fast, full investigation of Microsoft and AWS alerts on their existing stack, an AI SOC like OwlSOC can stand in for MDR. For teams that want a provider to fully own response end to end, MDR remains the better fit, and OwlSOC can run alongside it doing first-pass triage."
      },
      {
        "q": "Does an AI SOC replace human analysts?",
        "a": "No. OwlSOC does the first-pass investigation on every alert and recommends an action, but a human on your team approves anything before it touches your environment. It is human-approval-gated and write-grant-gated, not autonomous. If you have analysts, it handles triage so they focus on the cases that warrant a human."
      },
      {
        "q": "How is AI SOC pricing different from MDR pricing?",
        "a": "OwlSOC starts from £495 a month per monitored environment, billed monthly with no minimum term, beginning with a £495 30-day fully-refundable pilot. Traditional MDR is commonly priced in five figures a year and structured around annual or multi-year contracts, though this varies by provider."
      },
      {
        "q": "Do I have to migrate tools to use an AI SOC?",
        "a": "No. OwlSOC connects read-only to Microsoft Sentinel, Microsoft Defender (Endpoint and Office), and AWS Security Hub with no agents to install and no migration. You are typically live within roughly 48 hours of granting access. MDR engagements more often involve onboarding the provider's own tooling."
      },
      {
        "q": "Can I see the reasoning behind a verdict, or just a summary?",
        "a": "You see the reasoning. Every claim in the OwlSOC timeline cites a source log line or pivot ID, so your team can open any step, verify it, and disagree with the verdict. Verdicts are hedged as likely true positive, likely false positive, or uncertain and needs review. MDR findings are commonly summary-level by comparison."
      }
    ],
    "related": [
      {
        "label": "What is an AI SOC?",
        "href": "/ai-soc/"
      },
      {
        "label": "AI SOC vs hiring a SOC team",
        "href": "/ai-soc-vs-soc-team/"
      },
      {
        "label": "Microsoft Sentinel alert triage",
        "href": "/microsoft-sentinel/"
      },
      {
        "label": "Nobody is watching at 3am: four honest options",
        "href": "/blog/24-7-security-coverage-small-team/"
      }
    ]
  },
  "ai-soc-vs-soc-team": {
    "slug": "ai-soc-vs-soc-team",
    "dateModified": "2026-12-03",
    "eyebrow": "Comparison",
    "metaTitle": "AI SOC vs Hiring a SOC Team | OwlSOC",
    "metaDescription": "AI SOC vs building an in-house 24/7 SOC team: compare cost, time to live, and coverage. £500k+/year vs from £495/month, live in days.",
    "h1": "AI SOC vs hiring a SOC team: build vs buy",
    "lede": "An in-house 24/7 SOC team costs north of £500k a year fully loaded and takes 6 to 12 months to hire and ramp. An AI SOC gives you 24/7 alert coverage on top of your existing stack from £495 a month, live within days. For most small-to-mid teams, the AI SOC is the faster, cheaper way to get coverage, and if you already have analysts it hands them confirmed, evidence-linked cases instead of raw alerts.",
    "sections": [
      {
        "h2": "What a 24/7 in-house SOC team actually costs",
        "paragraphs": [
          "Running a security operations centre around the clock is a staffing problem before it is a tooling problem. Covering 168 hours a week with no single point of failure means five or more analysts on a shift rota, plus a SOC lead and a manager to set detections, run handovers, and own escalations. Add SIEM licensing, on-call, training, and recruitment, and a genuine 24/7 function lands north of £500k a year fully loaded.",
          "The cost is only half of it. Hiring and ramping a team typically takes 6 to 12 months, and SOC analyst churn is high, so you are re-hiring and re-training on a rolling basis. For a small-to-mid organisation, that is a large fixed commitment to stand up before a single alert is investigated."
        ],
        "bullets": [
          "Headcount: 5+ analysts on shift, a lead, and a manager for real 24/7 cover",
          "Fully loaded cost: north of £500k a year",
          "Time to live: 6 to 12 months to hire and ramp",
          "Retention: high churn means continuous re-hiring and re-training",
          "Tooling and licensing sit on top of the salary bill"
        ]
      },
      {
        "h2": "What an AI SOC does instead",
        "paragraphs": [
          "An AI SOC does the first-pass triage and investigation work at machine speed, on top of the tooling you already run. OwlSOC connects to Microsoft Sentinel, Microsoft Defender (Endpoint and Office), and AWS Security Hub, read-only by default, with no agents to install. When an alert fires, standard deterministic triage scores every alert, and the AI investigation step pulls the relevant logs, builds an evidence-linked timeline where every claim cites a source log or pivot ID, maps the activity to MITRE ATT&CK, and returns a plain-language verdict, typically in minutes, 24/7.",
          "Verdicts are hedged on purpose: likely true positive, likely false positive, or uncertain and needs review. The AI investigation, which carries the calibrated confidence and the root-cause narrative, is a separate step included in the paid tiers, not the base output. OwlSOC investigates and recommends; a human on your team approves any action before it runs, and execution is write-grant-gated through a write connector. It is not autonomous."
        ]
      },
      {
        "h2": "Build vs buy, side by side",
        "paragraphs": [
          "The honest comparison is not feature-for-feature, it is what you are committing to and how fast you get coverage. A team gives you deep human judgement and the ability to handle anything, at a high fixed cost and a long lead time. An AI SOC gives you consistent 24/7 triage and investigation across every alert, live in days, billed monthly with no minimum term."
        ],
        "bullets": [
          "Cost: £500k+/year for a team vs from £495/month per monitored environment",
          "Time to live: 6 to 12 months to hire vs within ~48 hours of access",
          "Coverage: depth and consistency vary by shift vs every alert triaged, with AI investigation on each",
          "Existing stack: a team works with it; OwlSOC sits on top of Sentinel, Defender, or AWS, read-only first",
          "Commitment: permanent headcount vs monthly billing, no minimum term, 30-day fully-refundable pilot",
          "Who approves containment: your team in both cases; with OwlSOC every action is human-approved and logged"
        ]
      },
      {
        "h2": "It augments a security function, it does not replace one",
        "paragraphs": [
          "Be clear-eyed about the boundary. An AI SOC does first-pass triage and investigation; it does not replace a security function, threat hunting, detection engineering, or incident command. If you have no security capability today, OwlSOC gives you 24/7 coverage you would otherwise have no way to afford, and a human still approves anything that touches your environment.",
          "If you already have analysts, the value is different. Instead of working a queue of raw alerts, your team receives confirmed, evidence-linked cases with the timeline, the MITRE mapping, the affected entities already resolved, and a recommended action ready for approval. The repetitive triage that burns out analysts gets handled before it reaches them, so their time goes to the cases that genuinely need a human."
        ]
      },
      {
        "h2": "When each option makes sense",
        "paragraphs": [
          "Build an in-house 24/7 SOC when the scale, regulatory posture, or risk profile justifies a permanent team and you can absorb the cost and the hiring timeline. Buy an AI SOC when you need coverage now, you run Sentinel, Defender, or AWS, and you want to prove value before committing budget. The two are not mutually exclusive: many teams run OwlSOC as the always-on first pass and keep their analysts for the work that needs them."
        ]
      }
    ],
    "faqs": [
      {
        "q": "Is an AI SOC cheaper than hiring a SOC team?",
        "a": "For most small-to-mid teams, yes. A genuine 24/7 in-house SOC runs north of £500k a year fully loaded once you account for 5+ analysts on a rota, a lead, a manager, and tooling. OwlSOC starts from £495 a month per monitored environment, billed monthly with no minimum term."
      },
      {
        "q": "Can an AI SOC replace my SOC analysts?",
        "a": "No. An AI SOC does first-pass triage and investigation; it does not replace a security function, threat hunting, or incident command. If you already have analysts, OwlSOC hands them confirmed, evidence-linked cases with a recommended action instead of raw alerts, so their time goes to the cases that need a human."
      },
      {
        "q": "How fast can an AI SOC be running compared with hiring?",
        "a": "Hiring and ramping a 24/7 team typically takes 6 to 12 months. OwlSOC is live within about 48 hours of being granted access, with no agents to install and read-only connections to your existing stack by default."
      },
      {
        "q": "Does the AI take containment actions on its own?",
        "a": "No. OwlSOC investigates and recommends; a human on your team approves any action before it runs, and execution is write-grant-gated through a write connector. Verdicts are hedged as likely true positive, likely false positive, or uncertain and needs review, never as a confirmed threat."
      },
      {
        "q": "Which tools does an AI SOC work with?",
        "a": "OwlSOC connects to Microsoft Sentinel, Microsoft Defender (Endpoint and Office), and AWS Security Hub, sitting on top of the stack you already run. Other sources such as AWS GuardDuty or Entra ID can be scoped on request but are not shipped today."
      }
    ],
    "related": [
      {
        "label": "What is an AI SOC?",
        "href": "/ai-soc/"
      },
      {
        "label": "AI SOC vs MDR",
        "href": "/ai-soc-vs-mdr/"
      },
      {
        "label": "Microsoft Defender investigation",
        "href": "/microsoft-defender/"
      },
      {
        "label": "Nobody is watching at 3am: four honest options",
        "href": "/blog/24-7-security-coverage-small-team/"
      }
    ]
  },
  "microsoft-sentinel": {
    "slug": "microsoft-sentinel",
    "dateModified": "2026-12-03",
    "eyebrow": "Use case",
    "metaTitle": "Automate Microsoft Sentinel Alert Triage | OwlSOC",
    "metaDescription": "AI triage and investigation for Microsoft Sentinel incidents. Read-only OAuth, MITRE ATT&CK mapping, evidence-linked verdicts, human-approved containment.",
    "h1": "Automate Microsoft Sentinel alert triage with OwlSOC",
    "lede": "OwlSOC connects to Microsoft Sentinel read-only over OAuth, then triages and investigates every incident it raises. For each one it pulls the relevant logs, correlates across your sources, resolves the affected entities, maps the activity to MITRE ATT&CK, and returns a hedged verdict with a recommended action, typically in minutes. A human on your team approves any containment before it runs.",
    "sections": [
      {
        "h2": "How OwlSOC connects to Microsoft Sentinel",
        "paragraphs": [
          "Read-only, over OAuth, with nothing to install. You grant OwlSOC delegated read access to the Sentinel workspace and the Log Analytics tables behind it. There are no agents, no collectors, and nothing in your traffic path. OwlSOC reads the incidents Sentinel already raises and the logs it already holds.",
          "Access is scoped to the security signal needed to investigate an alert, and it is auditable from your side. Most environments are live within roughly 48 hours of the OAuth grant being approved, which is usually the slowest part on your end."
        ],
        "bullets": [
          "OAuth delegated read access, no service accounts to manage",
          "No agents, sensors, or log forwarding to deploy",
          "Read-only by default; write access is a separate, explicit grant",
          "UK / EU data residency, encrypted in transit and at rest"
        ]
      },
      {
        "h2": "What OwlSOC does with each Sentinel incident",
        "paragraphs": [
          "Every incident gets two layers of work. First, standard deterministic triage runs on every alert and scores it, with no calibrated confidence. Then the AI investigation, included in the paid tiers, does the work an analyst would: it pulls the relevant logs from Sentinel and your other connected sources, correlates the signals, and resolves the user, device, and network entities involved.",
          "The output reads like an analyst's write-up, not a raw alert. You get a chronological, evidence-linked timeline, MITRE ATT&CK technique mapping, the resolved affected entities, and a plain-language verdict with a recommended next action. The verdict is hedged on purpose: likely true positive, likely false positive, or uncertain and flagged for review. The AI investigation also carries a calibrated confidence figure and a root-cause narrative."
        ],
        "bullets": [
          "Pulls and correlates the logs behind the incident, across sources",
          "Resolves affected users, devices, and network entities",
          "Maps observed activity to MITRE ATT&CK techniques",
          "Hedged verdict plus a recommended action, typically in minutes",
          "Runs 24/7, including the 3am alert nobody is awake for"
        ]
      },
      {
        "h2": "Every claim links back to the Sentinel console",
        "paragraphs": [
          "The timeline is evidence-linked. Each line cites the source log or pivot ID it came from, and those IDs trace back to the original record in the Sentinel console. Your analyst can click through from any claim in the verdict to the exact log line that supports it, then disagree with it if the evidence does not hold up.",
          "That matters because an investigation you cannot check is just another alert. OwlSOC shows its working so your team keeps full ownership of the decision."
        ]
      },
      {
        "h2": "How containment works",
        "paragraphs": [
          "OwlSOC investigates and recommends. A human approves. It does not take containment actions on its own. When an investigation suggests a response, the recommended action sits in the client portal until someone on your team approves or rejects it.",
          "Execution is write-grant gated. Approved actions run through a write connector only on the specific scopes you have granted, and only after that human approval. Everything is logged. Reversible actions can be undone; the few that cannot be reversed are flagged before you approve."
        ]
      },
      {
        "h2": "For a team drowning in Sentinel alerts",
        "paragraphs": [
          "A mid-sized estate can fire hundreds of Sentinel incidents a day. Most are noise, a few are not, and a small team cannot fully investigate all of them, so alerts get a nine-second glance or a place in a queue. OwlSOC investigates every one to the same depth, so triage stops being a sampling exercise.",
          "If you already have analysts, OwlSOC does the first-pass investigation and hands them a sourced write-up, so they spend their time on the cases that warrant a human rather than on clearing the queue. It sits on top of the Sentinel you already run, so there is no migration."
        ]
      },
      {
        "h2": "Try it on your own Sentinel alerts",
        "paragraphs": [
          "OwlSOC starts with a £495, 30-day fully-refundable pilot on one monitored environment, so the proof sits on your own data rather than a slide. After that it is from £495 per month per monitored environment, billed monthly with no minimum term. Read-only by default, no agents to install, and live within roughly 48 hours of access.",
          "Alongside Microsoft Sentinel, OwlSOC connects to Microsoft Defender for Endpoint and Office and to AWS Security Hub. If a source you depend on is not on that list, such as AWS GuardDuty or Entra ID, tell us and we will scope it."
        ]
      }
    ],
    "faqs": [
      {
        "q": "How does OwlSOC connect to Microsoft Sentinel?",
        "a": "Over OAuth with read-only delegated access to your Sentinel workspace and the underlying Log Analytics tables. There are no agents to install and nothing in your traffic path. Most environments are investigating live alerts within roughly 48 hours of the OAuth grant being approved."
      },
      {
        "q": "Does OwlSOC investigate every Sentinel incident or just a sample?",
        "a": "Every incident. Standard deterministic triage scores every alert, and the AI investigation, included in the paid tiers, runs a full investigation on each one: pulling the relevant logs, correlating across sources, resolving entities, mapping MITRE ATT&CK, and returning a hedged verdict, typically in minutes, 24/7."
      },
      {
        "q": "Can OwlSOC contain a threat in Sentinel automatically?",
        "a": "No. OwlSOC investigates and recommends; a human on your team approves any action before it runs. Approved actions execute through a write connector only on the write scopes you have explicitly granted, and everything is logged. Reversible actions can be undone, and the few that cannot are flagged before approval."
      },
      {
        "q": "Can I trace an OwlSOC verdict back to the original Sentinel logs?",
        "a": "Yes. The investigation timeline is evidence-linked: every claim cites the source log line or pivot ID it came from, and those IDs trace back to the original record in the Sentinel console. Your analyst can verify any line of the verdict and disagree with it if the evidence does not support it."
      }
    ],
    "related": [
      {
        "label": "What is an AI SOC?",
        "href": "/ai-soc/"
      },
      {
        "label": "Microsoft Defender investigation",
        "href": "/microsoft-defender/"
      },
      {
        "label": "AWS Security Hub triage",
        "href": "/aws-security-hub/"
      },
      {
        "label": "Investigating impossible-travel alerts",
        "href": "/impossible-travel-alert/"
      },
      {
        "label": "Investigating AiTM token theft",
        "href": "/investigate-aitm-token-theft/"
      },
      {
        "label": "SOC 2: what your auditor actually samples",
        "href": "/blog/soc-2-alert-triage-evidence/"
      }
    ]
  },
  "microsoft-defender": {
    "slug": "microsoft-defender",
    "dateModified": "2026-12-03",
    "eyebrow": "Use case",
    "metaTitle": "Automate Microsoft Defender Alert Triage | OwlSOC",
    "metaDescription": "Investigate Microsoft Defender for Endpoint and Office alerts in minutes. OwlSOC connects read-only, builds a sourced timeline, returns a hedged verdict.",
    "h1": "Microsoft Defender alert investigation, automated",
    "lede": "OwlSOC investigates every Microsoft Defender alert — Endpoint and Office — and returns an evidence-linked timeline, a MITRE ATT&CK mapping and a plain-language verdict, typically in minutes, 24/7. It connects read-only, and a human on your team approves any containment before it runs.",
    "sections": [
      {
        "h2": "The problem with Defender alerts",
        "paragraphs": [
          "Defender is good at firing alerts. It is less good at telling you which ones matter. A mid-sized estate running Defender for Endpoint and Defender for Office can surface hundreds of signals a day — encoded-PowerShell executions, suspicious child processes, OAuth consent grants, phishing and adversary-in-the-middle (AiTM) sign-ins. Most are noise. A few are not.",
          "Triaging that volume by hand means analysts skim, sample, or queue. The 3am alert waits until morning. OwlSOC investigates every alert the same way a careful analyst would, and does it in minutes rather than leaving it in a queue."
        ]
      },
      {
        "h2": "How OwlSOC investigates a Defender alert",
        "paragraphs": [
          "When a Defender alert fires, OwlSOC pulls the surrounding signal — process trees, identity and device context, mail events, sign-in logs — and reasons over it. It resolves the affected entities, maps the activity to MITRE ATT&CK, and builds a timeline where every claim cites its source. You can click from any line of the narrative to the exact Defender record behind it.",
          "The output is written in plain language: what happened, why it matters, and how sure we are. No screen of raw JSON to interpret under pressure."
        ],
        "bullets": [
          "Endpoint signals: encoded or obfuscated PowerShell, suspicious Office child processes, credential-access and lateral-movement behaviour",
          "Office signals: phishing and AiTM sign-ins, malicious OAuth consent grants, mailbox and forwarding-rule abuse",
          "Affected-entity resolution across account, device, IP and indicator",
          "MITRE ATT&CK technique mapping for every case",
          "An evidence-linked timeline — each step references a source Defender record or pivot ID"
        ]
      },
      {
        "h2": "Verdicts you can check, not just trust",
        "paragraphs": [
          "Every case gets standard deterministic triage: a score and a one-line summary on each alert. The AI investigation — a calibrated confidence percentage, a root-cause narrative, alternative hypotheses and the verdict — is a separate step included in the paid tiers.",
          "Verdicts are hedged on purpose. OwlSOC returns likely true positive, likely false positive, or uncertain — needs review. There is no green tick that says confirmed. Ambiguous cases are flagged for review rather than miscalled, and because the timeline is fully sourced, your team can disagree with any conclusion and see exactly why OwlSOC reached it."
        ]
      },
      {
        "h2": "Containment stays under your control",
        "paragraphs": [
          "OwlSOC does not act on your tenant by itself. It investigates and recommends; a human approves. For a confirmed phishing-driven compromise it might recommend revoking the session and blocking the indicator — but those actions only execute through a write connector after someone on your team approves the specific action, and only if you have granted the write scope. The API enforces this regardless of what the portal shows.",
          "By default OwlSOC connects read-only. Every recommended and approved action is logged in an action trail; reversible actions can be undone, and the few that cannot are flagged before approval."
        ]
      },
      {
        "h2": "Connecting Defender to OwlSOC",
        "paragraphs": [
          "Connection is an OAuth grant — read-only by default, no agents to install and nothing to deploy to your endpoints. OwlSOC reads the security signal it needs to investigate an alert and nothing outside that scope; it does not read mail content or files.",
          "Most pilots are investigating live Defender alerts within about 48 hours of the grant. The slowest part is usually getting the grant approved on your side."
        ],
        "bullets": [
          "Read-only by default; no agents, no migration",
          "Live within roughly 48 hours of access",
          "£495 for a 30-day, fully-refundable pilot on one environment",
          "From £495 per month per monitored environment after that — monthly, no minimum term"
        ]
      }
    ],
    "faqs": [
      {
        "q": "Does OwlSOC cover both Defender for Endpoint and Defender for Office?",
        "a": "Yes. OwlSOC investigates Microsoft Defender for Endpoint and Defender for Office signals — for example encoded-PowerShell execution and suspicious Office child processes on the endpoint side, and phishing, adversary-in-the-middle sign-ins and malicious OAuth consent grants on the Office side."
      },
      {
        "q": "Will OwlSOC isolate a device or revoke a session automatically?",
        "a": "No. OwlSOC investigates and recommends; a human on your team approves any action. Containment executes through a write connector only after someone approves the specific action, and only if you have granted the write scope. By default the connection is read-only."
      },
      {
        "q": "How does OwlSOC connect to Microsoft Defender?",
        "a": "Through a read-only OAuth grant, with no agents to install. OwlSOC reads only the security signal needed to investigate an alert and nothing outside that scope. Most pilots are investigating live Defender alerts within about 48 hours of the grant being approved."
      },
      {
        "q": "How fast does an investigation complete?",
        "a": "Typically in minutes per alert, running 24/7. Every alert is investigated rather than sampled, so a 3am Defender alert is worked through at 3am instead of waiting in a queue until morning."
      }
    ],
    "related": [
      {
        "label": "Investigating encoded PowerShell alerts",
        "href": "/encoded-powershell-alert/"
      },
      {
        "label": "Investigating AiTM token theft",
        "href": "/investigate-aitm-token-theft/"
      },
      {
        "label": "Investigating malicious OAuth consent grants",
        "href": "/oauth-consent-grant-abuse/"
      },
      {
        "label": "Microsoft Sentinel alert triage",
        "href": "/microsoft-sentinel/"
      },
      {
        "label": "What is an AI SOC?",
        "href": "/ai-soc/"
      },
      {
        "label": "How we test OwlSOC, including the bar we fail",
        "href": "/blog/how-we-test-our-ai-soc/"
      }
    ]
  },
  "aws-security-hub": {
    "slug": "aws-security-hub",
    "dateModified": "2026-12-03",
    "eyebrow": "Use case",
    "metaTitle": "AWS Security Hub Alert Triage with AI | OwlSOC",
    "metaDescription": "OwlSOC connects read-only to AWS Security Hub, investigates findings, maps MITRE ATT&CK, and returns a hedged verdict plus a human-approved action.",
    "h1": "AI triage and investigation for AWS Security Hub",
    "lede": "OwlSOC connects read-only to AWS Security Hub, investigates each finding, and returns a hedged verdict with a recommended action, typically in minutes, 24/7. A human on your team approves any containment before it runs.",
    "sections": [
      {
        "h2": "What OwlSOC does with an AWS Security Hub finding",
        "paragraphs": [
          "When a finding lands in AWS Security Hub, OwlSOC reads it, pulls the surrounding signals, and works it like an analyst would. It correlates related events, resolves the affected entities, maps the activity to MITRE ATT&CK, and writes an evidence-linked timeline where every claim cites a source log or pivot ID. You get a plain-language verdict and a recommended action, not a higher-priority queue.",
          "It runs on every finding, not a sample. A mid-sized AWS estate can fire hundreds of findings a day across config drift, IAM, and threat detections, and most teams triage by gut feel under load. OwlSOC investigates each one and tells you which ones actually warrant attention."
        ],
        "bullets": [
          "IAM anomalies — unusual role assumption, new access keys, privilege changes",
          "Exposed resources — public S3 buckets, open security groups, exposed snapshots",
          "Suspicious API calls — from unfamiliar regions, principals, or sources",
          "Affected-entity resolution across accounts, principals, and resources"
        ]
      },
      {
        "h2": "Two tiers: standard triage and AI investigation",
        "paragraphs": [
          "Standard deterministic triage runs on every finding. It scores the finding and applies repeatable rules; the default verdict is \"uncertain — needs review\" rather than a guess. This is the baseline on every alert.",
          "The AI investigation is a separate step included in the paid tiers. It produces a calibrated confidence percentage, a root-cause narrative, and a hedged verdict: likely true positive, likely false positive, or uncertain — needs review. It never returns \"confirmed threat\". Confidence is deliberately conservative, and ambiguous cases are flagged for a human rather than miscalled."
        ]
      },
      {
        "h2": "Verdict, then human-approved containment",
        "paragraphs": [
          "OwlSOC investigates and recommends; a human approves. For a Security Hub finding it will tell you what it thinks happened, how confident it is, and the action it would take, but it does not act on its own.",
          "Containment is human-approval-gated and write-grant-gated. An action only runs after someone on your team approves the specific action, and only on the write scopes you have granted. Everything is logged. Reversible actions can be undone; the few that cannot are flagged before you approve. By default OwlSOC is read-only and takes no action at all."
        ]
      },
      {
        "h2": "Which AWS sources are supported",
        "paragraphs": [
          "AWS Security Hub is the supported AWS connector. It aggregates findings from across your AWS security tooling, so connecting it read-only gives OwlSOC a single, normalised view to investigate against.",
          "Other AWS sources are scoped on request, not shipped. If a source such as AWS GuardDuty matters to you and you want it investigated directly rather than via Security Hub, tell us and we will scope it. We add connectors against real pilot demand, not a roadmap slide."
        ],
        "bullets": [
          "Supported now: AWS Security Hub (read-only)",
          "Scoped on request: AWS GuardDuty and other AWS sources — not yet shipped",
          "Also supported: Microsoft Sentinel and Microsoft Defender (Endpoint and Office)"
        ]
      },
      {
        "h2": "What you get and how it runs",
        "paragraphs": [
          "The output is built to be checked, not trusted blindly. Your team can open any line of the timeline and see the exact log or finding behind it, disagree with the verdict, and follow the reasoning in the client portal. OwlSOC can also export case reports (incl. PDF) to support your own SOC 2, ISO 27001, or GDPR reporting.",
          "Setup is light. Connection is read-only by default, there are no agents to install, and most pilots run their first investigations within about 48 hours of access. It starts with a £495, 30-day fully-refundable pilot, then from £495 per month per monitored environment, billed monthly with no minimum term."
        ]
      }
    ],
    "faqs": [
      {
        "q": "Does OwlSOC support AWS GuardDuty?",
        "a": "Not as a direct connector yet. AWS Security Hub is the supported AWS connector, and it aggregates findings from across your AWS security tooling. AWS GuardDuty is scoped on request rather than shipped — tell us if you need it investigated directly and we will scope it against real pilot demand."
      },
      {
        "q": "How does OwlSOC connect to AWS Security Hub?",
        "a": "Read-only by default, with no agents to install. You grant the access OwlSOC needs to read findings and the surrounding signals, and it is auditable from your side. Most pilots run their first investigations within about 48 hours of access."
      },
      {
        "q": "Will OwlSOC take action on an AWS finding automatically?",
        "a": "No. OwlSOC investigates and recommends; a human on your team approves any containment before it runs. Actions are human-approval-gated and only execute on the write scopes you have granted. By default OwlSOC is read-only and takes no action at all."
      },
      {
        "q": "What kind of verdict does OwlSOC give on a Security Hub finding?",
        "a": "A hedged one: likely true positive, likely false positive, or uncertain — needs review. The AI investigation adds a calibrated confidence percentage and a root-cause narrative, with every claim in the timeline citing a source log or pivot ID. It never returns \"confirmed threat\"."
      }
    ],
    "related": [
      {
        "label": "What is an AI SOC?",
        "href": "/ai-soc/"
      },
      {
        "label": "Microsoft Sentinel alert triage",
        "href": "/microsoft-sentinel/"
      },
      {
        "label": "Microsoft Defender investigation",
        "href": "/microsoft-defender/"
      },
      {
        "label": "SOC 2: what your auditor actually samples",
        "href": "/blog/soc-2-alert-triage-evidence/"
      }
    ]
  }
}

export const SEO_SLUGS = Object.keys(SEO_PAGES)

export function seoMetadata(slug: string): Metadata {
  const p = SEO_PAGES[slug]
  const path = `/${slug}/`
  return {
    title: p.metaTitle,
    description: p.metaDescription,
    alternates: { canonical: path },
    openGraph: {
      title: p.metaTitle,
      description: p.metaDescription,
      url: path,
      // Evergreen reference pages, not dated posts — 'website', not 'article'.
      type: 'website',
      images: [{ url: BRAND.ogCard, width: BRAND.ogCardWidth, height: BRAND.ogCardHeight, alt: p.h1 }],
    },
    twitter: { card: 'summary_large_image', title: p.metaTitle, description: p.metaDescription, images: [BRAND.ogCard] },
  }
}
