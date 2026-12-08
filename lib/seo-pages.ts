// Content/SEO pages, assembled from in-brand drafts (honesty-reviewed). Edit prose here.
import type { Metadata } from 'next'
import type { ArticleContent } from '@/components/ArticlePage'
import { BRAND } from './site'

export type SeoPage = ArticleContent & { metaTitle: string; metaDescription: string }

export const SEO_PAGES: Record<string, SeoPage> = {
  "about": {
    "slug": "about",
    "eyebrow": "About",
    "metaTitle": "About OwlSOC — a UK AI SOC for Sentinel & AWS",
    "metaDescription": "OwlSOC (owl + SOC, for Security Operations Centre) is a UK-based AI SOC that investigates every Microsoft Sentinel and AWS Security Hub alert. Who we are.",
    "h1": "About OwlSOC",
    "lede": "OwlSOC is a UK-based AI SOC: it investigates every alert from Microsoft Sentinel and AWS Security Hub, including the Microsoft Defender alerts Sentinel collects, and hands your team a sourced verdict with a recommended action. The name is \"owl\" plus SOC, as in Security Operations Centre. We are a small, founder-led team, and this page is the plain account of who we are and what we build.",
    "sections": [
      {
        "h2": "What OwlSOC is",
        "paragraphs": [
          "OwlSOC is an AI Security Operations Center delivered as a service. It connects read-only to Microsoft Sentinel and AWS Security Hub, with no agents to install and nothing in your traffic path. Alerts from Microsoft Defender for Endpoint and Defender for Office 365 are investigated once Microsoft's Defender XDR data connector sends them into your Sentinel workspace. OwlSOC does not read Defender alerts directly, so Defender coverage needs Sentinel.",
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
          "Being straight with you matters more to us than sounding certain, because security tooling is full of confident claims that do not survive contact with a real environment.",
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
          "Email info@owlsoc.com with enquiries, security questions, a DPA request or procurement paperwork, and you will get a reply from someone who works on the product."
        ]
      }
    ],
    "faqs": [
      {
        "q": "What is OwlSOC?",
        "a": "OwlSOC is a UK-based AI SOC (Security Operations Center) delivered as a service. It connects read-only to Microsoft Sentinel and AWS Security Hub and investigates every alert they raise, including Microsoft Defender alerts that reach Sentinel. For each one it returns a hedged verdict with an evidence-linked timeline and a recommended action, typically in minutes, 24/7. A human on your team approves any action before it runs."
      },
      {
        "q": "What does the name OwlSOC mean?",
        "a": "OwlSOC is \"owl\" plus SOC, where SOC stands for Security Operations Centre — the function that watches an organisation's security alerts. The owl represents the night watch, the 3am alert nobody is awake to investigate. It is written as one word, OwlSOC, with SOC capitalised because it is an acronym."
      },
      {
        "q": "How is OwlSOC spelled?",
        "a": "OwlSOC is one word, with SOC in capitals, as in Security Operations Centre. It is sometimes written as \"Owl SOC\", which refers to the same product. The website is owlsoc.com and enquiries go to info@owlsoc.com."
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
      {
        "label": "What is an AI SOC?",
        "href": "/ai-soc/"
      },
      {
        "label": "How we evaluate OwlSOC",
        "href": "/evaluation/"
      },
      {
        "label": "UK AI SOC & data residency",
        "href": "/uk-ai-soc/"
      },
      {
        "label": "How much does an AI SOC cost?",
        "href": "/ai-soc-pricing/"
      }
    ],
    "dateModified": "2026-12-08"
  },
  "ai-soc-vs-soar": {
    "slug": "ai-soc-vs-soar",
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
          "Automation executes predefined steps; an AI SOC investigates and explains. A SOAR playbook is deterministic and blind to anything off its path. An AI SOC reads the evidence and reasons about it, which is what a novel or ambiguous alert needs."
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
          "SOAR is the better tool for deterministic, repeatable orchestration: standardised enrichment, ticket routing, notifications, and well-understood response steps that you genuinely want to run the same way every time. An AI SOC does not replace any of that.",
          "The two are complementary. An AI SOC does the investigation and hands a human a sourced verdict and a recommended action; SOAR can carry out the mechanical steps around that decision. A common shape is AI SOC for triage and investigation, SOAR for the orchestrated response once a human approves."
        ]
      },
      {
        "h2": "How OwlSOC fits",
        "paragraphs": [
          "OwlSOC is an AI SOC, not a SOAR platform. It connects read-only to Microsoft Sentinel and AWS Security Hub, and covers Microsoft Defender alerts once they reach Sentinel. It investigates every alert and returns a hedged verdict — likely true positive, likely false positive, or uncertain and needs review — with an evidence-linked timeline. It recommends an action; a human on your team approves it before anything runs, and only on the write scopes you have granted.",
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
        "a": "Yes. OwlSOC connects read-only to Microsoft Sentinel and AWS Security Hub and does the investigation, returning a hedged verdict and a recommended action for a human to approve. It does not replace your SOAR; it does the reasoning-heavy triage SOAR cannot, and leaves orchestration to it."
      },
      {
        "q": "Why can't a SOAR playbook just do the investigation?",
        "a": "Because a playbook only runs the branches someone wrote for it. Investigating a novel or unclear alert means reasoning over the actual logs and weighing ambiguous evidence, which an AI SOC does and a deterministic playbook cannot."
      }
    ],
    "related": [
      {
        "label": "What is an AI SOC?",
        "href": "/ai-soc/"
      },
      {
        "label": "AI SOC vs XDR",
        "href": "/ai-soc-vs-xdr/"
      },
      {
        "label": "AI SOC vs MDR",
        "href": "/ai-soc-vs-mdr/"
      },
      {
        "label": "Is an autonomous SOC safe?",
        "href": "/is-an-autonomous-soc-safe/"
      }
    ],
    "dateModified": "2026-12-08"
  },
  "ai-soc-vs-xdr": {
    "slug": "ai-soc-vs-xdr",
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
          "A strong XDR raises higher-quality alerts; an AI SOC then investigates every one of them consistently, at any hour, without the analyst-hours constraint that leaves lower-priority alerts in a queue. You get XDR's signal quality and an investigation on every alert it raises."
        ],
        "bullets": [
          "XDR improves what gets alerted on; an AI SOC investigates what was alerted.",
          "XDR correlates across endpoint, identity, email and cloud; an AI SOC pulls the logs behind each alert, resolves entities and maps MITRE ATT&CK.",
          "Together: high-quality detections, each fully investigated and explained.",
          "Neither removes the human decision on containment."
        ]
      },
      {
        "h2": "How OwlSOC fits",
        "paragraphs": [
          "OwlSOC is the investigation layer, and it sits on top of the detection you already run. It connects read-only to Microsoft Sentinel and AWS Security Hub, then investigates the alerts they raise. Defender for Endpoint and Defender for Office 365 alerts are covered once Microsoft's Defender XDR data connector sends them into your Sentinel workspace. OwlSOC has no direct Defender alert connector, so if you run Defender without Sentinel it cannot receive those alerts today. There is no rip-and-replace of your detection stack and no agents to install.",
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
        "a": "Yes, through Microsoft Sentinel. OwlSOC reads alerts from Sentinel and AWS Security Hub with read-only access. Defender XDR alerts, including those from Defender for Endpoint and Defender for Office 365, are investigated once Microsoft's Defender XDR data connector sends them into your Sentinel workspace. If you run Defender without Sentinel, OwlSOC cannot receive those alerts today. It is an investigation layer on top of your detection stack, with no agents to install."
      },
      {
        "q": "If I have XDR, do I still need an AI SOC?",
        "a": "XDR raises the alerts; someone still has to investigate each one. If your team cannot fully investigate every alert XDR raises, around the clock, an AI SOC fills that gap by investigating each one to a sourced verdict. The two work together rather than one replacing the other."
      }
    ],
    "related": [
      {
        "label": "What is an AI SOC?",
        "href": "/ai-soc/"
      },
      {
        "label": "AI SOC vs SOAR",
        "href": "/ai-soc-vs-soar/"
      },
      {
        "label": "Microsoft Defender investigation",
        "href": "/microsoft-defender/"
      },
      {
        "label": "AI SOC vs MDR",
        "href": "/ai-soc-vs-mdr/"
      }
    ],
    "dateModified": "2026-12-08"
  },
  "microsoft-security-copilot-alternative": {
    "slug": "microsoft-security-copilot-alternative",
    "eyebrow": "Comparison",
    "metaTitle": "Microsoft Security Copilot Alternative: an AI SOC | OwlSOC",
    "metaDescription": "Microsoft Security Copilot (Copilot for Security) alternative: OwlSOC investigates every Sentinel and AWS alert unprompted. Read-only, published prices.",
    "h1": "A Microsoft Security Copilot alternative that investigates every alert",
    "lede": "If you are weighing alternatives to Microsoft Security Copilot (also known as Microsoft Copilot for Security), start with who does the investigating. Copilot is an assistant an analyst prompts for help across Microsoft's security products. OwlSOC is an AI SOC: it investigates every alert from Microsoft Sentinel and AWS Security Hub without being asked, and hands your team a hedged, sourced verdict. Below is how the two compare on scope, pricing and data handling, and where Copilot may be the better choice.",
    "sections": [
      {
        "h2": "What Microsoft Security Copilot is",
        "paragraphs": [
          "Microsoft Security Copilot is a generative-AI assistant embedded across Microsoft's security products. An analyst prompts it to summarise an incident, draft a query, or get guided next steps, and it draws on Microsoft's security signal to help. It is a capable assistant, tightly integrated with Microsoft's own security products.",
          "The model is analyst-led: Copilot helps a person work faster. Its value shows up when someone is already sitting with an incident and wants assistance. For Microsoft-centric teams with analysts to drive it, Copilot can be the right tool."
        ]
      },
      {
        "h2": "What OwlSOC is",
        "paragraphs": [
          "OwlSOC is an AI SOC. Rather than waiting to be prompted, it investigates every alert as it fires — pulling the relevant logs, correlating across sources, mapping MITRE ATT&CK, and returning a hedged verdict with an evidence-linked timeline, typically in minutes, 24/7. The first-pass investigation is done by the time a human looks, not driven by one.",
          "An assistant helps an analyst investigate. An AI SOC does the first-pass investigation itself, then hands the analyst a sourced verdict and a recommended action to approve."
        ]
      },
      {
        "h2": "How the two differ",
        "paragraphs": [
          "Neither is simply better; they assume different things about who does the investigating."
        ],
        "bullets": [
          "Interaction: Copilot is prompted by an analyst; OwlSOC investigates every alert without being asked.",
          "Coverage: Copilot helps with the incident in front of a person; OwlSOC investigates all of them, including the 3am alert nobody is awake for.",
          "Scope: Copilot is Microsoft-centric; OwlSOC investigates alerts from Microsoft Sentinel and AWS Security Hub, including Defender alerts that reach Sentinel through the Defender XDR data connector.",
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
          "OwlSOC connects read-only to Microsoft Sentinel and AWS Security Hub, with no agents to install, and is usually investigating live alerts within about 48 hours of access. Defender for Endpoint and Defender for Office 365 alerts are covered once they reach your Sentinel workspace. OwlSOC does not read Defender alerts directly, so a Defender-only estate needs Sentinel first. Every verdict is hedged and every claim is sourced. Containment stays human-approved, so the decision is always your team's.",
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
        "a": "No. OwlSOC connects read-only to Microsoft Sentinel and AWS Security Hub, so it investigates alerts across Microsoft and AWS. Microsoft Defender alerts are covered once they reach Sentinel; OwlSOC does not read them from Defender directly. It sits on top of the tools you already run rather than being tied to a single ecosystem."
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
        "label": "UK AI SOC & data residency",
        "href": "/uk-ai-soc/"
      }
    ],
    "dateModified": "2026-12-08"
  },
  "investigate-aitm-token-theft": {
    "slug": "investigate-aitm-token-theft",
    "eyebrow": "Alert runbook",
    "metaTitle": "How to Investigate AiTM Token Theft: KQL Runbook | OwlSOC",
    "metaDescription": "Triage AiTM token theft in Entra ID: four KQL queries for session reuse and follow-on activity, benign causes to rule out and a decision path.",
    "h1": "How to investigate AiTM token theft and stolen session cookie sign-ins",
    "lede": "Adversary-in-the-middle (AiTM) token theft usually appears in the Microsoft Entra sign-in logs as one session ID used from two unrelated networks, with MFA on the second satisfied by a claim already in the token. Follow that session ID through the interactive and non-interactive logs, then check the account for new inbox rules, MFA methods, OAuth grants and device registrations. The queries for each step are below, with a decision path at the end.",
    "sections": [
      {
        "h2": "What AiTM token theft leaves in the Entra sign-in logs",
        "paragraphs": [
          "An AiTM phishing kit is a reverse proxy between the user and the real Microsoft sign-in page. The user enters a password and completes MFA, and the proxy keeps the password and the session cookie Entra ID issues at the end. Entra treats the proxy as the client, so that interactive sign-in is logged with the proxy's IP address and usually no device ID.",
          "The attacker then loads the cookie into their own browser. More sign-in events appear under the same session ID from another IP address and often another ASN. Nobody is prompted again, so Authentication Details shows MFA as \"satisfied by claim in the token\". Token refreshes follow in the non-interactive sign-in log, often from hosting infrastructure new to the user.",
          "That MFA text also appears on ordinary single sign-on, and Microsoft notes it can display incorrectly when an event is first logged. The session ID is the stronger thread because Entra stamps it on every token and cookie issued from one original sign-in."
        ]
      },
      {
        "h2": "Step 1: find sessions used from more than one network",
        "paragraphs": [
          "Start with the affected user and a seven-day window. This query runs in Microsoft Sentinel, or any Log Analytics workspace that receives the Entra sign-in logs, and it only reads data. It groups successful interactive and non-interactive sign-ins by session ID and returns sessions seen on more than one ASN. Grouping on ASN keeps most home connections that flip between IPv4 and IPv6 out of the results. The account and IP address values in these queries are synthetic placeholders. Replace them with the ones from your alert."
        ],
        "code": {
          "caption": "KQL: Microsoft Sentinel / Log Analytics (SigninLogs, AADNonInteractiveUserSignInLogs)",
          "content": "// Runs in: Microsoft Sentinel / Log Analytics. Read-only.\n// Sessions for one user that succeeded from more than one ASN in the last 7 days.\nlet targetUser = \"user@example.com\"; // illustrative placeholder\nlet lookback = 7d;\nunion isfuzzy=true\n    (SigninLogs\n     | where TimeGenerated > ago(lookback)\n     | where UserPrincipalName =~ targetUser and ResultType == \"0\"\n     | project EventTime = coalesce(CreatedDateTime, TimeGenerated), SignInType = \"interactive\",\n               SessionId, IPAddress, AutonomousSystemNumber, AppDisplayName, UserAgent,\n               DeviceId = tostring(DeviceDetail.deviceId)),\n    (AADNonInteractiveUserSignInLogs\n     | where TimeGenerated > ago(lookback)\n     | where UserPrincipalName =~ targetUser and ResultType == \"0\"\n     | project EventTime = coalesce(CreatedDateTime, TimeGenerated), SignInType = \"non-interactive\",\n               SessionId, IPAddress, AutonomousSystemNumber, AppDisplayName, UserAgent,\n               DeviceId = tostring(parse_json(DeviceDetail).deviceId))\n| where isnotempty(SessionId)\n| summarize FirstSeen = min(EventTime), LastSeen = max(EventTime),\n            SignIns = count(),\n            ASNs = make_set_if(AutonomousSystemNumber, isnotempty(AutonomousSystemNumber), 20),\n            IPs = make_set(IPAddress, 50),\n            DeviceIds = make_set_if(DeviceId, isnotempty(DeviceId), 10),\n            Apps = make_set(AppDisplayName, 20),\n            UserAgents = make_set(UserAgent, 10),\n            SignInTypes = make_set(SignInType)\n          by SessionId\n| where array_length(ASNs) > 1 // remove this line to list single-network sessions too\n| order by LastSeen desc"
        },
        "bullets": [
          "A replayed session tends to show two ASNs and an empty DeviceIds set.",
          "A cookie replayed from the proxy host keeps the session on one ASN, and this query will not return it. Remove the final array_length filter to list every session, then compare that ASN with the user's earlier sessions.",
          "For confidential clients, the non-interactive log records the IP address of the original token issuance. A server-side token refresh will not show where the request came from.",
          "Widen lookback for an older alert, because the session may predate the window.",
          "The union uses isfuzzy=true, so the query still runs where the workspace does not collect AADNonInteractiveUserSignInLogs. SignInTypes then lists only interactive, and token refreshes are missing from the results."
        ]
      },
      {
        "h2": "Step 2: scope the suspect IP address across the tenant",
        "paragraphs": [
          "Phishing campaigns rarely stop at one mailbox. Take the unfamiliar IP address from step 1 and list every account that signed in from it over 14 days. A few other accounts with successful sign-ins belong in the same incident. Dozens of staff on one address usually means it is your own egress or a shared proxy. Check that it appears in your named locations or that staff were using it before the alert window. Many accounts appearing on a hosting-provider address for the first time on the same day points to a wider phishing campaign."
        ],
        "code": {
          "caption": "KQL: Microsoft Sentinel / Log Analytics (SigninLogs, AADNonInteractiveUserSignInLogs)",
          "content": "// Runs in: Microsoft Sentinel / Log Analytics. Read-only.\n// Every account that signed in from the suspect IP address in the last 14 days.\nlet suspectIp = \"203.0.113.45\"; // illustrative placeholder (documentation range)\nlet lookback = 14d;\nunion isfuzzy=true\n    (SigninLogs\n     | where TimeGenerated > ago(lookback)\n     | where IPAddress == suspectIp\n     | project EventTime = coalesce(CreatedDateTime, TimeGenerated), SignInType = \"interactive\",\n               UserPrincipalName, SessionId, AppDisplayName, ResultType),\n    (AADNonInteractiveUserSignInLogs\n     | where TimeGenerated > ago(lookback)\n     | where IPAddress == suspectIp\n     | project EventTime = coalesce(CreatedDateTime, TimeGenerated), SignInType = \"non-interactive\",\n               UserPrincipalName, SessionId, AppDisplayName, ResultType)\n| summarize FirstSeen = min(EventTime), LastSeen = max(EventTime),\n            Successes = countif(ResultType == \"0\"),\n            Failures = countif(ResultType != \"0\"),\n            Sessions = dcount(SessionId),\n            Apps = make_set(AppDisplayName, 20),\n            SignInTypes = make_set(SignInType)\n          by UserPrincipalName = tolower(UserPrincipalName)\n| order by FirstSeen asc"
        }
      },
      {
        "h2": "Benign causes to rule out",
        "paragraphs": [
          "Ordinary activity can put one session on two networks or leave the device ID blank."
        ],
        "bullets": [
          "A phone leaving office Wi-Fi for mobile data keeps its session and changes ASN. Expect the same registered device ID on both sides.",
          "Split-tunnel VPNs and cloud proxies can move a device between corporate and local egress during one session. Microsoft lists both as normal sources of IP address variation, which also explains a mailbox event in step 4 showing a different address from the sign-in.",
          "Entra logs a device ID only for registered or joined devices, so a blank value means little where personal devices are allowed.",
          "Microsoft says Anomalous Token detections at low and medium risk have a higher than normal chance of being false positives."
        ]
      },
      {
        "h2": "Step 3: check the audit log for MFA, OAuth and device changes",
        "paragraphs": [
          "A stolen cookie expires, so attackers try to make their access outlast it. They register an MFA method of their own or consent to an OAuth app, and some register a device. The query below returns those audit log operations from the last seven days where the user is the initiator or the target."
        ],
        "code": {
          "caption": "KQL: Microsoft Sentinel / Log Analytics (AuditLogs)",
          "content": "// Runs in: Microsoft Sentinel / Log Analytics. Read-only.\n// MFA, OAuth and device changes involving one user in the last 7 days.\nlet targetUser = \"user@example.com\"; // illustrative placeholder\nlet persistenceOps = dynamic([\n    \"User registered security info\", \"User changed default security info\",\n    \"User updated security info\", \"User deleted security info\",\n    \"Admin registered security info\", \"Admin updated security info\",\n    \"Consent to application\", \"Add delegated permission grant\",\n    \"Add service principal\", \"Add device\", \"Register device\",\n    \"Add registered owner to device\", \"Add registered users to device\"]);\nAuditLogs\n| where TimeGenerated > ago(7d)\n| where OperationName in~ (persistenceOps)\n| where tostring(InitiatedBy) has targetUser or tostring(TargetResources) has targetUser\n| extend Initiator = tostring(InitiatedBy.user.userPrincipalName),\n         InitiatorIP = tostring(InitiatedBy.user.ipAddress)\n| project TimeGenerated, OperationName, Result, Initiator, InitiatorIP,\n          LoggedByService, TargetResources\n| order by TimeGenerated asc"
        },
        "bullets": [
          "Compare InitiatorIP and the timestamp with the suspect session. A security info registration from that address minutes after the sign-in is hard to explain innocently.",
          "For a consent event, open the app under Enterprise apps > All applications and read its Permissions page."
        ]
      },
      {
        "h2": "Step 4: check for inbox rules and mailbox forwarding",
        "paragraphs": [
          "Business email compromise is the usual goal, so look at the mailbox next. The query below runs in Microsoft Defender XDR advanced hunting and needs CloudAppEvents, which holds Microsoft 365 activity only where the Microsoft 365 connector is enabled in Defender for Cloud Apps. EventSessionId is read from RawEventData, from SessionId or from AADSessionId inside AppAccessContext, and can be blank. Where it is present, match it to the session ID from step 1."
        ],
        "code": {
          "caption": "KQL: Microsoft Defender XDR advanced hunting (CloudAppEvents)",
          "content": "// Runs in: Microsoft Defender XDR advanced hunting. Read-only.\n// Inbox rule and mailbox setting changes for one account in the last 7 days.\n// Illustrative placeholder: replace with the user's Entra object ID.\nlet targetObjectId = \"00000000-0000-0000-0000-000000000000\";\nCloudAppEvents\n| where Timestamp > ago(7d)\n| where AccountObjectId =~ targetObjectId\n| where ActionType in (\"New-InboxRule\", \"Set-InboxRule\", \"UpdateInboxRules\", \"Set-Mailbox\")\n| project Timestamp, ActionType, AccountDisplayName, IPAddress, CountryCode, City,\n          IsAnonymousProxy, UserAgent,\n          RuleParameters = RawEventData.Parameters,\n          OperationProperties = RawEventData.OperationProperties,\n          EventSessionId = coalesce(tostring(RawEventData.SessionId),\n                                    tostring(RawEventData.AppAccessContext.AADSessionId))\n| order by Timestamp asc"
        },
        "bullets": [
          "Read RuleParameters for the rule's conditions and actions on New-InboxRule, Set-InboxRule and Set-Mailbox rows. UpdateInboxRules rows come from the Outlook client and keep the rule detail in OperationProperties, so RuleParameters is empty for them. On Set-Mailbox rows, look for ForwardingSmtpAddress or ForwardingAddress. Microsoft's guidance flags rules that mark messages as read and move them to Archive.",
          "If CloudAppEvents is not available, search the audit log in the Microsoft Purview portal, where Exchange Online records carry the Entra session ID."
        ]
      },
      {
        "h2": "Decision: likely true positive, likely false positive or needs review",
        "paragraphs": [
          "Sign-in logs record where a session was used but cannot identify the person using it, so treat each outcome below as a leaning."
        ],
        "bullets": [
          "If one session ID is used from two unrelated ASNs within minutes and a new inbox rule or MFA method follows → lean likely true positive.",
          "If the session's first sign-in came from a hosting provider with no device ID and the user recalls following an email link to a sign-in page → lean likely true positive.",
          "If ID Protection raised Attacker in the Middle, or Defender XDR raised \"Stolen session cookie was used\" or \"Authentication request from AiTM-related phishing page\" → lean likely true positive. A second network in step 1 adds weight, but its absence does not clear the alert because the proxy holds the password and the cookie before any replay happens.",
          "If both networks trace to the same registered device ID or to a sanctioned VPN egress, and the audit log and mailbox show nothing new → lean likely false positive. A matching device ID is good evidence against an AiTM proxy sign-in but leaves open a token copied from that device by malware, so check the endpoint if the second network is a hosting provider.",
          "If the only finding is a low-risk Anomalous Token detection or the \"satisfied by claim in the token\" text, and the IP address and user agent on the detection are ones the user has used before → lean likely false positive. If they are new to the user, treat it as needs review even when steps 1 to 4 are clean. Microsoft notes that an Anomalous Token detection does not always have a matching sign-in log entry.",
          "If the session spans two networks, nothing followed and the user cannot be reached → needs review."
        ]
      },
      {
        "h2": "Containment steps for a likely true positive",
        "paragraphs": [
          "The proxy captured the password along with the cookie, and the attacker may have registered an MFA method. Reset the password first. For accounts synced from on-premises Active Directory, Microsoft advises resetting it twice in Active Directory to limit pass-the-hash. In the Microsoft Entra admin center, delete unrecognised methods on the user's Authentication methods page, then select Revoke sessions on the Overview page.",
          "Revocation invalidates refresh tokens and browser session cookies. Access tokens already issued stay valid until they expire, which by default is 60 to 90 minutes after issue. Services that support continuous access evaluation, such as Exchange Online, reject them within minutes of the revocation. Sessions an application issued for itself, such as a SAML-federated SaaS app's own cookie, are outside Entra's reach and have to be ended in that application.",
          "Remove the inbox rules and any forwarding address. Revoke unfamiliar OAuth grants and delete devices registered during the suspect session. In ID Protection, select Confirm user compromised in the Risky users report. Repeat for any accounts step 2 turned up."
        ]
      },
      {
        "h2": "Prevention and tuning in Conditional Access",
        "paragraphs": [
          "These Conditional Access settings in the Microsoft Entra admin center reduce exposure to AiTM. Microsoft recommends running a new policy in report-only mode before enforcing it."
        ],
        "bullets": [
          "Grant > Require authentication strength > Phishing-resistant MFA strength. FIDO2 security keys and Windows Hello for Business need an interaction with the real sign-in surface, which a relay proxy cannot reproduce.",
          "Grant > Require device to be marked as compliant. The proxy cannot present the device's identity, so a relayed sign-in should fail even after a correct password and MFA approval.",
          "Session > Require token protection for sign-in sessions. Enforcement covers native apps reaching Exchange Online, SharePoint Online and Teams. Browser sessions to those services still depend on the two Grant controls.",
          "Conditions > Sign-in risk at High and Medium, with Grant > Require authentication strength and Session > Sign-in frequency set to Every time. Needs Entra ID P2.",
          "Named locations. Add egress ranges for sanctioned VPNs and proxies that are dedicated to your organisation and mark them as trusted, which improves ID Protection's risk calculation. Leave out cloud proxy ranges shared with other customers, because Microsoft warns that trusting them can weaken security."
        ]
      },
      {
        "h2": "How OwlSOC handles this alert",
        "paragraphs": [
          "AiTM and token-theft alerts that land in your Microsoft Sentinel workspace, including those forwarded from Microsoft Defender XDR and Entra ID Protection, reach OwlSOC through a connector that is read-only by default. A direct Entra ID connector is not shipped today and is scoped on request. Deterministic triage scores every alert. On the paid tiers, OwlSOC's AI investigates further and writes a narrative of what it found. It returns a hedged verdict with a calibrated confidence: likely true positive, likely false positive, or uncertain and needs review. Any containment action waits for a person on your team to approve it and runs only on write scopes you have granted. Reversible actions can be undone, and those that cannot are flagged before approval."
        ]
      }
    ],
    "faqs": [
      {
        "q": "How do I tell if a session cookie was stolen in Entra ID?",
        "a": "Filter the interactive and non-interactive Entra sign-in logs on the session ID. One session used from two unrelated networks, where the second has no history for the user and no registered device, suggests the cookie was replayed. Corroborate with the audit log and mailbox activity before deciding, because a phone changing networks or a split-tunnel VPN produces a similar picture."
      },
      {
        "q": "Does revoking sessions stop an AiTM attacker?",
        "a": "Only in part. Revoke sessions invalidates the user's refresh tokens and browser session cookies, which cuts off the stolen session. Access tokens already issued remain valid until they expire unless the service supports continuous access evaluation. Their default lifetime is 60 to 90 minutes. The attacker also has the password, so reset it and remove any MFA method the user does not recognise."
      },
      {
        "q": "Why does the sign-in log say MFA was satisfied by claim in the token?",
        "a": "Entra ID accepted an MFA claim already carried by the session and did not prompt the user again. That is normal for single sign-on. It becomes relevant to an AiTM investigation when the sign-in comes from a network the user has never used, because a replayed session cookie brings the victim's MFA claim along with it."
      },
      {
        "q": "Which Microsoft alerts point to AiTM token theft?",
        "a": "In Microsoft Defender XDR, look for \"Stolen session cookie was used\" and \"Authentication request from AiTM-related phishing page\". In Entra ID Protection the relevant detections are Attacker in the Middle and Anomalous Token. Microsoft describes Anomalous Token as noisier at low and medium risk, so check the session in the sign-in logs before acting on that detection alone."
      }
    ],
    "related": [
      {
        "label": "All alert runbooks",
        "href": "/alert-playbooks/"
      },
      {
        "label": "OAuth consent grant abuse runbook",
        "href": "/oauth-consent-grant-abuse/"
      },
      {
        "label": "Impossible travel alert runbook",
        "href": "/impossible-travel-alert/"
      },
      {
        "label": "Microsoft Sentinel alert triage",
        "href": "/microsoft-sentinel/"
      }
    ],
    "dateModified": "2026-12-08"
  },
  "oauth-consent-grant-abuse": {
    "slug": "oauth-consent-grant-abuse",
    "eyebrow": "Alert runbook",
    "metaTitle": "Investigate Illicit OAuth Consent Grants in Entra | OwlSOC",
    "metaDescription": "Triage a suspicious app consent in Microsoft Entra ID: KQL for the consent trail, risky scopes, benign causes, a decision path and removal steps.",
    "h1": "How to investigate an illicit OAuth consent grant in Microsoft Entra ID",
    "lede": "To investigate a suspected illicit consent grant in Microsoft Entra ID, start with the Consent to application event in the audit log, which records who approved the app and which scopes they granted. Check the app's publisher and how many people in your tenant use it, then trace what the app did with its tokens. Resetting the user's password leaves the grant in place, so removal means revoking the permissions and disabling the service principal.",
    "sections": [
      {
        "h2": "Find the Consent to application event",
        "paragraphs": [
          "Entra ID logs each approval as the activity Consent to application, in the ApplicationManagement category, from the Core Directory service. In the Microsoft Entra admin center it is under Entra ID > Monitoring & health > Audit logs. Microsoft Sentinel and Log Analytics workspaces that receive Entra audit data hold the same record in the AuditLogs table.",
          "InitiatedBy carries the consenting user's UPN and IP address. TargetResources carries the app's service principal, and its modifiedProperties array includes ConsentContext.IsAdminConsent and ConsentAction.Permissions. The query below reads 14 days of AuditLogs and returns one row per consent with those values side by side. Like the other three queries on this page, it only reads data.",
          "A failed event with the status reason Risky application detected means risk-based step-up consent blocked the request, so no permission was granted. Microsoft's monitoring guide gives the raw reason as Microsoft.online.Security.userConsentBlockedForRiskyAppsExceptions. If ResultReason is empty, check the FailureDetail column, which comes from the modified property that Microsoft's own Sentinel rule for this event reads. The user still reached a consent prompt for an app Microsoft judged risky, so find the message that sent them there.",
          "Example values on this page are synthetic: the application ID in the queries is a placeholder, and the user counts in later sections are illustrative."
        ],
        "code": {
          "caption": "KQL: Microsoft Sentinel / Log Analytics (AuditLogs)",
          "content": "// Read-only. Runs in Microsoft Sentinel / Log Analytics.\nAuditLogs\n| where TimeGenerated > ago(14d)\n| where OperationName == \"Consent to application\"\n| extend ConsentedBy = tostring(InitiatedBy.user.userPrincipalName),\n         SourceIP = tostring(InitiatedBy.user.ipAddress),\n         AppName = tostring(TargetResources[0].displayName),\n         ServicePrincipalId = tostring(TargetResources[0].id),\n         Props = TargetResources[0].modifiedProperties\n// Keep events that carry no modified properties (some failed attempts)\n| mv-expand Property = iff(array_length(Props) > 0, Props, dynamic(null))\n| extend PropertyName = tostring(Property.displayName),\n         PropertyValue = trim('\"', tostring(Property.newValue))\n| summarize\n    IsAdminConsent = take_anyif(PropertyValue, PropertyName == \"ConsentContext.IsAdminConsent\"),\n    Permissions = take_anyif(PropertyValue, PropertyName == \"ConsentAction.Permissions\"),\n    FailureDetail = take_anyif(PropertyValue, PropertyName == \"MethodExecutionResult.\")\n    by TimeGenerated, ConsentedBy, SourceIP, AppName, ServicePrincipalId, Result, ResultReason, CorrelationId\n| order by TimeGenerated desc"
        }
      },
      {
        "h2": "Read the granted scopes: delegated or application",
        "paragraphs": [
          "ConsentAction.Permissions holds the scopes that were granted. A delegated permission lets the app act for a signed-in user, so its reach stops at what that user can open. An application permission works with no user present, and in general only an administrator can consent to one. The same name carries different exposure in each form. Delegated Mail.Read covers the consenting user's mailbox. As an application permission, Mail.Read covers every mailbox in the tenant.",
          "Entra records the underlying grants as separate audit activities: Add delegated permission grant, and Add app role assignment to service principal for application permissions. On a delegated grant, a consentType of AllPrincipals means it applies to every user in the tenant, while Principal means one user.",
          "Microsoft's guidance reads ConsentContext.IsAdminConsent set to True as a sign that someone may have granted broad access to data, so check that case first. Its incident response playbook lists the delegated permission families seen in consent phishing: Mail (apart from Mail.ReadBasic), Contacts, MailboxSettings, People, Files and Notes. Five scopes to recognise on sight:"
        ],
        "bullets": [
          "Mail.Read: read the signed-in user's mailbox.",
          "Mail.ReadWrite: create, read, update and delete the user's mail. That is enough to hide replies from the mailbox owner. Sending needs a separate scope.",
          "Mail.Send: send mail as the user, which can put phishing or payment-fraud messages behind a trusted address.",
          "Files.Read.All: as a delegated scope, read every file the user can access. As an application permission, read all files in all site collections.",
          "offline_access: keep access while the user is away, through refresh tokens. Microsoft ranks it among the lowest-risk scopes, in the same group as sign-in scopes such as User.Read. Paired with a mail or files scope, it gives the app standing access. It is implicitly granted with any delegated permission, so its absence from the list proves little."
        ]
      },
      {
        "h2": "Check the publisher and tenant prevalence",
        "paragraphs": [
          "Open the app under Enterprise apps and look for the blue verified badge. It means Microsoft has verified the publishing organisation as authentic. Microsoft's FAQ adds that the badge implies nothing about the app's quality or certifications, so a verified app can still ask for more than it needs. Microsoft has also reported a campaign in which attackers impersonated real companies to obtain verified status for consent-phishing apps. Weigh the badge alongside the scopes and the app's prevalence.",
          "Risk-based step-up consent treats a newly registered multitenant app as risky when it is not publisher verified and asks for more than basic permissions. If an app with that profile holds a grant in your tenant, find out who approved it and how. AppOwnerTenantId in the sign-in logs gives the tenant that registered the app.",
          "Defender for Cloud Apps lists delegated-permission apps on its OAuth apps page, under Cloud Apps in the Microsoft Defender portal. Each row shows the Publisher and an Authorized by count of users, plus a Community use rating (common, uncommon or rare). Tenants with app governance turned on manage these apps from the App governance page instead.",
          "Prevalence in your own tenant is the cheapest test. An app that 180 colleagues consented to over several months is unlikely to be a lure. A single consent first seen today deserves the full check, and a cluster of first-time consents inside an hour suggests a phishing wave.",
          "The next query counts consenting users per app over 90 days, so shorten the window if your workspace retains less. Tenant-wide admin consent appears as one event from the administrator, so the query also counts admin consents per app. FirstConsent reaches back only as far as the workspace keeps AuditLogs. For an app that looks new, the Admin consent and User consent tabs on its Permissions page show the grants that exist today."
        ],
        "code": {
          "caption": "KQL: Microsoft Sentinel / Log Analytics (AuditLogs)",
          "content": "// Read-only. Runs in Microsoft Sentinel / Log Analytics.\nAuditLogs\n| where TimeGenerated > ago(90d)\n| where OperationName == \"Consent to application\"\n| where Result =~ \"success\"\n| extend ConsentedBy = tostring(InitiatedBy.user.userPrincipalName),\n         AppName = tostring(TargetResources[0].displayName),\n         ServicePrincipalId = tostring(TargetResources[0].id),\n         Props = TargetResources[0].modifiedProperties\n| mv-expand Property = iff(array_length(Props) > 0, Props, dynamic(null))\n| summarize IsAdminConsent = take_anyif(trim('\"', tostring(Property.newValue)),\n                                        tostring(Property.displayName) == \"ConsentContext.IsAdminConsent\")\n    by Id, TimeGenerated, ConsentedBy, AppName, ServicePrincipalId\n| summarize ConsentingUsers = dcount(ConsentedBy),\n            AdminConsents = countif(IsAdminConsent =~ \"True\"),\n            FirstConsent = min(TimeGenerated),\n            LastConsent = max(TimeGenerated),\n            Users = make_set(ConsentedBy, 20)\n    by AppName, ServicePrincipalId\n| order by FirstConsent desc"
        }
      },
      {
        "h2": "Trace the app's token use in the sign-in logs",
        "paragraphs": [
          "The first sign-in to the app is interactive, and consent normally happens there. After that, a delegated app redeems its refresh token in the background, and Entra logs each redemption as a non-interactive user sign-in with the app's ID in AppId. Apps holding application permissions authenticate with their own credential and appear in the service principal sign-in log.",
          "Copy the Application ID shown for the app under Enterprise apps > All applications into the query. It runs in Microsoft Sentinel or Log Analytics. Set the lookback so the window starts before the consent time. The non-interactive and service principal tables fill only if the Entra diagnostic setting exports the NonInteractiveUserSignInLogs and ServicePrincipalSignInLogs categories.",
          "Compare the IP addresses and ASNs with the user's usual sign-ins. Token use from a hosting provider minutes after consent is the pattern to worry about. Microsoft documents one caveat: for confidential clients, the IP on a non-interactive sign-in is the address of the original token issuance, which may be the user's own. A familiar address in these rows therefore does not clear the app."
        ],
        "code": {
          "caption": "KQL: Microsoft Sentinel / Log Analytics (SigninLogs, AADNonInteractiveUserSignInLogs, AADServicePrincipalSignInLogs)",
          "content": "// Read-only. Runs in Microsoft Sentinel / Log Analytics.\n// Placeholders: paste the Application ID of the app under review\n// and set lookback to start before the consent time.\nlet targetAppId = tolower(\"00000000-0000-0000-0000-000000000000\");\nlet lookback = 14d;\nunion isfuzzy=true\n    (SigninLogs\n     | where TimeGenerated > ago(lookback)\n     | where AppId == targetAppId\n     | project TimeGenerated, SignInType = \"Interactive user\",\n               Principal = UserPrincipalName, ResourceDisplayName,\n               IPAddress, AutonomousSystemNumber, ResultType),\n    (AADNonInteractiveUserSignInLogs\n     | where TimeGenerated > ago(lookback)\n     | where AppId == targetAppId\n     | project TimeGenerated, SignInType = \"Non-interactive user (delegated)\",\n               Principal = UserPrincipalName, ResourceDisplayName,\n               IPAddress, AutonomousSystemNumber, ResultType),\n    (AADServicePrincipalSignInLogs\n     | where TimeGenerated > ago(lookback)\n     | where AppId == targetAppId\n     | project TimeGenerated, SignInType = \"Service principal (app-only)\",\n               Principal = ServicePrincipalName, ResourceDisplayName,\n               IPAddress, AutonomousSystemNumber, ResultType)\n| summarize SignIns = count(), FirstSeen = min(TimeGenerated), LastSeen = max(TimeGenerated)\n    by SignInType, Principal, ResourceDisplayName, IPAddress, AutonomousSystemNumber, ResultType\n| order by FirstSeen asc"
        }
      },
      {
        "h2": "Check what the app touched in Microsoft 365",
        "paragraphs": [
          "The sign-in logs show that tokens were issued. To see what the app read, use the CloudAppEvents table in Defender XDR advanced hunting, which has an OAuthAppId column for the app's registered ID. Defender for Cloud Apps populates the table once Microsoft 365 activities is ticked on its Microsoft 365 app connector. Summarise by ActionType first, looking for values such as MailItemsAccessed and FileDownloaded.",
          "An empty result does not show the app was idle, because CloudAppEvents holds only what the Microsoft 365 connector ingests and advanced hunting keeps 30 days. If your Entra diagnostic setting exports the MicrosoftGraphActivityLogs category, that table in Log Analytics records each request the app made to Microsoft Graph and can be filtered on AppId.",
          "Inbox rules and forwarding created in this window need their own check, because they keep working after the app is removed. Without CloudAppEvents, search the Microsoft Purview audit log for the affected users across the period the app had access. Microsoft notes that this depends on mailbox auditing having been on before the grant."
        ],
        "code": {
          "caption": "KQL: Defender XDR advanced hunting (CloudAppEvents)",
          "content": "// Read-only. Runs in Microsoft Defender XDR advanced hunting.\n// Placeholders: paste the Application ID of the app under review\n// and set lookback to start before the consent time (30 days at most).\nlet targetAppId = \"00000000-0000-0000-0000-000000000000\";\nlet lookback = 14d;\nCloudAppEvents\n| where Timestamp > ago(lookback)\n| where OAuthAppId =~ targetAppId\n| summarize Events = count(), FirstSeen = min(Timestamp), LastSeen = max(Timestamp)\n    by Application, ActionType, AccountDisplayName, IPAddress, CountryCode\n| order by Events desc"
        }
      },
      {
        "h2": "Decide: routine app or malicious grant",
        "paragraphs": [
          "Consenting to an app is an everyday action, and Microsoft's monitoring guide rates end-user consent as low risk by itself. Common benign causes are a mail client on a new phone, a meeting scheduler, a CRM add-in and a developer trying Graph Explorer. Read the lines below together, since one alone seldom settles it."
        ],
        "bullets": [
          "If dozens of colleagues consented in earlier months and the scopes stop at sign-in and profile → lean likely false positive.",
          "If an administrator consented during a documented rollout and the scopes match the change record → lean likely false positive.",
          "If an unverified app first seen today holds a mail or files scope → lean likely true positive.",
          "If the consent came minutes after a sign-in by the same user that ID Protection scored as risky, or that came from an unfamiliar network → lean likely true positive. Treat the account as suspect as well.",
          "If the app's tokens are redeemed from a hosting-provider ASN, or CloudAppEvents shows bulk mail access soon after consent → lean likely true positive.",
          "If several users consented to the same new app within the same hour → lean likely true positive. Look for the message they all received.",
          "If the event failed with Risky application detected → needs review. Nothing was granted, but the user reached the prompt.",
          "If the publisher is plausible but the scopes exceed what the app's purpose needs, or the user cannot recall approving it → needs review. Disable sign-in for the app while you ask."
        ]
      },
      {
        "h2": "Remove the grant and disable the app",
        "paragraphs": [
          "Disable first. In the Microsoft Entra admin center go to Enterprise apps > All applications, open the app, select Properties and set Enabled for users to sign-in? to No. Entra then issues no further tokens for the app. Microsoft advises disabling over deleting, because a deleted app can return the next time a user consents to it.",
          "Next, revoke the permissions on the app's Permissions page. Grants on the Admin consent tab, which is where application permissions sit, come off with Revoke permission. Grants on the User consent tab cannot be revoked in the portal, so remove those delegated grants with Remove-MgOauth2PermissionGrant. When you script the clean-up, Remove-MgServicePrincipalAppRoleAssignment removes application permissions.",
          "Access tokens already issued stay valid until they expire. The default lifetime is 60 to 90 minutes, but a client that negotiates continuous access evaluation (CAE) can hold a token for up to 28 hours. Select Revoke sessions on the Overview page of each user who consented. That invalidates the refresh tokens the app holds for them, and CAE-aware services such as Exchange Online and SharePoint Online then reject the long-lived tokens. Microsoft puts the delay at up to 15 minutes.",
          "If the consent followed a suspicious sign-in, treat the account as suspect as well. Remove any inbox rules or forwarding created during the window, then report the app to Microsoft Support."
        ]
      },
      {
        "h2": "Tuning and prevention",
        "paragraphs": [
          "Check which user consent setting the tenant has before you tune anything. New tenants start on Let Microsoft manage your consent settings, a Microsoft-managed policy that blocks user consent to a published list of delegated scopes. At the time of writing the list includes Mail.Read, Mail.ReadWrite, Files.Read.All and Sites.Read.All. A second default policy exempts named mail clients such as Apple Mail and Thunderbird. Mail.Send is absent from the list, so users on the managed policy can still grant it. Tenants on the older Allow user consent for apps setting let every user grant mailbox access and any other permission that does not require admin consent.",
          "In the Microsoft Entra admin center, open Enterprise apps > Consent and permissions > User consent settings. For tighter control select Allow user consent for apps from verified publishers, for selected permissions, then mark the delegated scopes you accept as low impact under Permission classifications. The setting affects future consents only, so existing grants still need a review.",
          "Blocked users need a way to ask. Under Admin consent settings, set Users can request admin consent to apps they are unable to consent to to Yes, then name reviewers under Who can review admin consent requests.",
          "Risk-based step-up consent is on by default. It is controlled by the BlockUserConsentForRiskyApps directory setting through Microsoft Graph PowerShell, so confirm it has not been switched off. For detection, Microsoft's monitoring guide suggests reviewing end-user consents (ConsentContext.IsAdminConsent false) and consents stopped by step-up. To reduce noise, alert when the granted scopes include mail or files permissions. Suppress reviewed apps by service principal ID, because a display name can be copied."
        ]
      },
      {
        "h2": "How OwlSOC handles this alert",
        "paragraphs": [
          "When a Microsoft Sentinel analytics rule raises a consent-grant alert, it reaches OwlSOC through the Sentinel connector, which is read-only by default. An Entra ID connector is scoped on request and has not shipped. Deterministic triage scores the alert, as it does every alert. In the paid tiers an AI investigation follows. It writes up the case as a narrative and gives a hedged verdict with calibrated confidence: likely true positive, likely false positive, or uncertain and needs review.",
          "If OwlSOC recommends a containment action, a person on your team approves it before it runs, and it runs only within the write scopes you have granted. Reversible actions can be undone, and non-reversible ones are flagged before approval."
        ]
      }
    ],
    "faqs": [
      {
        "q": "Does resetting the user's password remove a malicious OAuth app's access?",
        "a": "No. Microsoft's guidance states that password resets and MFA are not effective against illicit consent grants, because the app is external to the organisation and holds its own permission grant. The grant stays until someone removes it. Disable sign-in for the enterprise application and revoke its permission grants. Then revoke the sessions of each user who consented, because the app may still hold an access token that lasts up to 28 hours."
      },
      {
        "q": "Which audit log event shows an OAuth consent grant in Entra ID?",
        "a": "Look for the activity Consent to application in the Entra audit log, in the ApplicationManagement category and logged by Core Directory. In Microsoft Sentinel it is in the AuditLogs table under that OperationName. The target resource's modified properties include ConsentContext.IsAdminConsent and ConsentAction.Permissions, which holds the granted scopes. Related grants appear as Add delegated permission grant and Add app role assignment to service principal."
      },
      {
        "q": "Which OAuth scopes are high risk in a consent phishing attack?",
        "a": "Microsoft's incident response playbook lists the delegated Mail, Contacts, MailboxSettings, People, Files and Notes families as those misused in consent phishing. In mailbox cases, watch for Mail.Read, Mail.ReadWrite, Mail.Send and Files.Read.All. offline_access matters when it sits beside them because it supplies refresh tokens. Application permissions reach across the whole tenant and need an administrator's consent."
      },
      {
        "q": "Should I delete or disable a malicious enterprise application?",
        "a": "Disable it. Microsoft's playbook says a deleted app can return if another user grants consent, while a disabled app cannot obtain new tokens and other users cannot sign in or consent to it. Set Enabled for users to sign-in? to No on the app's Properties page, then revoke its permission grants. Grants on the User consent tab need PowerShell or Microsoft Graph."
      },
      {
        "q": "How do I stop users consenting to unverified apps in Microsoft 365?",
        "a": "In the Microsoft Entra admin center, open Enterprise apps > Consent and permissions > User consent settings and select Allow user consent for apps from verified publishers, for selected permissions. Classify the scopes you accept as low impact under Permission classifications, then turn on the admin consent workflow under Admin consent settings. Existing grants are unaffected and need a separate review."
      }
    ],
    "related": [
      {
        "label": "All alert runbooks",
        "href": "/alert-playbooks/"
      },
      {
        "label": "AiTM token theft runbook",
        "href": "/investigate-aitm-token-theft/"
      },
      {
        "label": "Microsoft Defender investigation",
        "href": "/microsoft-defender/"
      },
      {
        "label": "Microsoft Sentinel alert triage",
        "href": "/microsoft-sentinel/"
      }
    ],
    "dateModified": "2026-12-08"
  },
  "impossible-travel-alert": {
    "slug": "impossible-travel-alert",
    "eyebrow": "Alert runbook",
    "metaTitle": "Impossible travel alert false positives: KQL triage",
    "metaDescription": "Triage Entra atypical travel and Defender for Cloud Apps impossible travel alerts: benign causes, four KQL queries, a decision path and tuning settings.",
    "h1": "How to investigate an impossible travel alert and rule out a false positive",
    "lede": "An impossible travel alert is often a false positive caused by the network path, which can place a sign-in in a country the user is not in. Pull both sign-ins and check whether the far-side IP is a VPN, proxy, mobile carrier or cloud range the user or your organisation already uses. The alert leans towards a likely true positive when one session appears on two unrelated networks, or when a new inbox rule or MFA method change follows the far-side sign-in.",
    "sections": [
      {
        "h2": "Atypical travel and Impossible travel are two detections",
        "paragraphs": [
          "Entra ID Protection raises Atypical travel, risk event type unlikelyTravel. It needs an Entra ID P2 licence and is calculated in real time from two sign-ins in distant places, where at least one location may also be unusual for the user.",
          "Defender for Cloud Apps runs a separate Impossible travel policy over user activity in connected apps. It compares locations at country or region level, so events in the same or bordering countries raise nothing. Failed and non-interactive sign-ins are excluded. A replayed refresh token is logged as a non-interactive sign-in, so query that table yourself whichever alert you start from."
        ]
      },
      {
        "h2": "Impossible travel false positives: the usual causes, ranked",
        "paragraphs": [
          "This order is a starting assumption. A field workforce will see more carrier noise than VPN noise."
        ],
        "bullets": [
          "VPN and proxy egress. Entra records the address of the VPN or cloud proxy in place of the user's own, so a laptop on the corporate VPN can exit in another country while the phone stays on a local network. Expect many colleagues on the same far-side IP. A consumer VPN looks the same without the colleagues.",
          "Mobile carrier NAT. Operators place many subscribers behind shared gateways, and geolocation for those ranges is coarse. Roaming data is usually routed back through the home operator, so a phone abroad can appear to be at home.",
          "Cloud-hosted clients. Azure Virtual Desktop and Windows 365 sessions sign in from a data-centre region, and third-party apps acting for the user call Microsoft 365 from the vendor's cloud. Entra logs a confidential client's token refresh under the IP of the original sign-in, so the vendor's address tends to appear in Defender for Cloud Apps activity more often than in the sign-in tables. Attackers rent hosting too, so accept a hosting ASN only when you recognise the app and it recurs in the user's history.",
          "Shared mailboxes and ActiveSync. A shared mailbox account that allows direct sign-in gets used by several people in different places. Phones on Exchange ActiveSync reconnect wherever they land. Microsoft's example is a phone in flight mode that reconnects to Exchange Online after the user lands."
        ]
      },
      {
        "h2": "Pull both sign-ins, interactive and non-interactive",
        "paragraphs": [
          "Start with every sign-in for the user over the last two days. If the alert is older than that, raise lookback here and widen the window in the later queries so they cover both sign-ins. The user and IP address in these queries are synthetic placeholders, so replace them with the values from your alert."
        ],
        "code": {
          "caption": "KQL: Microsoft Sentinel / Log Analytics (SigninLogs, AADNonInteractiveUserSignInLogs)",
          "content": "// Read-only. Run in the Microsoft Defender portal under Investigation & response > Advanced hunting,\n// in Microsoft Sentinel > Logs in the Azure portal, or in the Log Analytics workspace that receives your Entra sign-in logs.\nlet targetUser = \"sample.user@example.com\";   // synthetic placeholder\nlet lookback = 2d;\nunion isfuzzy=true\n    ( SigninLogs\n      | where TimeGenerated > ago(lookback)\n      | where UserPrincipalName =~ targetUser\n      | extend SignInType = \"interactive\",\n               DeviceId = tostring(DeviceDetail.deviceId) ),\n    ( AADNonInteractiveUserSignInLogs\n      | where TimeGenerated > ago(lookback)\n      | where UserPrincipalName =~ targetUser\n      | extend SignInType = \"non-interactive\",\n               DeviceId = tostring(parse_json(DeviceDetail).deviceId) )\n| project TimeGenerated, SignInType, IPAddress, Location, AutonomousSystemNumber,\n          DeviceId, AppDisplayName, ResourceDisplayName, ClientAppUsed, UserAgent,\n          ResultType, ConditionalAccessStatus, AuthenticationRequirement,\n          IncomingTokenType, RiskEventTypes_V2, NetworkLocationDetails, SessionId\n| sort by TimeGenerated asc"
        },
        "bullets": [
          "Location is a two-letter country code. AutonomousSystemNumber identifies the network operator, which you can look up in a public registry.",
          "ResultType 0 is a successful sign-in. A far side that only ever failed received no token.",
          "DeviceId is filled for registered and joined devices. The same DeviceId on both sides usually means one device changing networks. A refresh token stolen from that device may carry its device ID to another machine, so read it together with the session query below.",
          "RiskEventTypes_V2 contains unlikelyTravel when Entra raised Atypical travel on that row. NetworkLocationDetails names any named location the IP matched.",
          "If no row shows SignInType non-interactive, that table is probably not reaching this workspace. isfuzzy=true lets every query here run without it, so the session query would miss a replayed refresh token. Check that the NonInteractiveUserSignInLogs category is enabled in the Entra diagnostic setting."
        ]
      },
      {
        "h2": "Check whether the far-side network is new for this user",
        "paragraphs": [
          "This query summarises 30 days of the user's successful sign-ins by country and ASN. It also counts the accounts in the tenant that signed in from the suspect IP, and shows when that IP was first seen and on how many days. Shorten the window if the non-interactive table is large in your workspace."
        ],
        "code": {
          "caption": "KQL: Microsoft Sentinel / Log Analytics (30-day baseline for the user and the suspect IP)",
          "content": "// Read-only. Same workspace as the first query.\nlet targetUser = \"sample.user@example.com\";   // synthetic placeholder\nlet suspectIp = \"203.0.113.45\";               // synthetic placeholder (documentation range)\nlet signIns = union isfuzzy=true SigninLogs, AADNonInteractiveUserSignInLogs\n    | where TimeGenerated > ago(30d)\n    | where ResultType == \"0\";\nlet ipUse = materialize(\n    signIns\n    | where IPAddress == suspectIp\n    | summarize UserCount = dcount(UserId),\n                IpFirstSeen = min(TimeGenerated),\n                IpActiveDays = dcount(bin(TimeGenerated, 1d)));\nlet usersOnSuspectIp = toscalar(ipUse | project UserCount);\nlet suspectIpFirstSeen = toscalar(ipUse | project IpFirstSeen);\nlet suspectIpActiveDays = toscalar(ipUse | project IpActiveDays);\nsignIns\n| where UserPrincipalName =~ targetUser\n| summarize SignIns = count(),\n            ActiveDays = dcount(bin(TimeGenerated, 1d)),\n            FirstSeen = min(TimeGenerated),\n            LastSeen = max(TimeGenerated),\n            Apps = make_set(AppDisplayName, 10)\n    by Location, AutonomousSystemNumber\n| extend UsersOnSuspectIp = usersOnSuspectIp,\n         SuspectIpFirstSeen = suspectIpFirstSeen,\n         SuspectIpActiveDays = suspectIpActiveDays\n| sort by FirstSeen desc"
        },
        "bullets": [
          "A row with FirstSeen on the day of the alert and an ActiveDays of 1 is a network the user had not used in the previous month.",
          "UsersOnSuspectIp in the dozens, with SuspectIpActiveDays covering most of the month, points to shared egress such as a VPN gateway or an office.",
          "Dozens of accounts on an IP whose SuspectIpFirstSeen falls within a day or two of the alert fits a phishing proxy relaying many victims. Microsoft's token theft playbook runs the same lookup to find other compromised accounts.",
          "A count of one fits home broadband and fits an attacker equally well."
        ]
      },
      {
        "h2": "Token reuse: one session ID on two networks",
        "paragraphs": [
          "Entra generates a session ID at interactive authentication, and the tokens and session cookies issued from that sign-in inherit it. A token copied from the user's device and replayed elsewhere carries that session ID onto the far-side network. In an adversary-in-the-middle phish the session begins on the proxy's address. The query lists every network used by sessions that touched the suspect IP."
        ],
        "code": {
          "caption": "KQL: Microsoft Sentinel / Log Analytics (networks used by sessions seen on the suspect IP)",
          "content": "// Read-only. Same workspace as the first query.\nlet targetUser = \"sample.user@example.com\";   // synthetic placeholder\nlet suspectIp = \"203.0.113.45\";               // synthetic placeholder (documentation range)\nlet signIns = union isfuzzy=true SigninLogs, AADNonInteractiveUserSignInLogs\n    | where TimeGenerated > ago(3d)\n    | where UserPrincipalName =~ targetUser\n    | where ResultType == \"0\" and isnotempty(SessionId);\nlet suspectSessions = signIns\n    | where IPAddress == suspectIp\n    | distinct SessionId;\nsignIns\n| where SessionId in (suspectSessions)\n| summarize SignIns = count(),\n            FirstSeen = min(TimeGenerated),\n            LastSeen = max(TimeGenerated),\n            Apps = make_set(AppDisplayName, 10),\n            UserAgents = make_set(UserAgent, 5)\n    by SessionId, IPAddress, AutonomousSystemNumber, Location\n| sort by SessionId asc, FirstSeen asc"
        },
        "bullets": [
          "One session on the user's usual ASN and the suspect ASN, with overlapping FirstSeen and LastSeen windows, suggests two machines sharing a session.",
          "A split-tunnel VPN produces the same overlap. So does a phone moving between Wi-Fi and mobile data, because apps signed in through the device's primary refresh token share one session ID. Compare the suspect ASN with your own egress and the user's mobile operator first.",
          "A session seen only on the suspect IP means someone authenticated there. Read AuthenticationRequirement and DeviceId on that row in the first query.",
          "A far-side UserAgent for a browser or operating system the user's device does not run adds weight."
        ]
      },
      {
        "h2": "Inbox rules and MFA method changes after the sign-in",
        "paragraphs": [
          "Microsoft's token theft playbook lists the persistence to look for after a suspicious sign-in, including inbox rules and newly registered authentication methods. This query covers the last seven days. It returns security info changes from Entra, together with inbox rules and mailbox forwarding from Exchange. Detail falls back to OperationProperties when Parameters is empty."
        ],
        "code": {
          "caption": "KQL: Microsoft Sentinel / Log Analytics (AuditLogs, OfficeActivity)",
          "content": "// Read-only. Needs Entra audit logs (AuditLogs) and Exchange audit records (OfficeActivity) in the workspace.\n// isfuzzy=true skips a table that is missing, so an empty result can also mean AuditLogs or OfficeActivity is not connected.\nlet targetUser = \"sample.user@example.com\";   // synthetic placeholder\nlet lookback = 7d;\nlet securityInfoActions = dynamic([\n    \"User registered security info\", \"User changed default security info\",\n    \"User deleted security info\", \"Admin registered security info\",\n    \"Admin updated security info\", \"Admin deleted security info\"]);\nunion isfuzzy=true\n    ( AuditLogs\n      | where TimeGenerated > ago(lookback)\n      | where ActivityDisplayName in (securityInfoActions)\n      | where tostring(TargetResources[0].userPrincipalName) =~ targetUser\n      | project TimeGenerated, LogSource = \"AuditLogs\", Action = ActivityDisplayName,\n                Outcome = Result, SourceIp = tostring(InitiatedBy.user.ipAddress),\n                Detail = ResultReason ),\n    ( OfficeActivity\n      | where TimeGenerated > ago(lookback)\n      | where Operation in (\"New-InboxRule\", \"Set-InboxRule\", \"UpdateInboxRules\")\n           or (Operation == \"Set-Mailbox\" and Parameters has_any (\"ForwardingSmtpAddress\", \"ForwardingAddress\"))\n      | where UserId =~ targetUser or MailboxOwnerUPN =~ targetUser\n      | project TimeGenerated, LogSource = \"OfficeActivity\", Action = Operation,\n                Outcome = ResultStatus,\n                SourceIp = iff(isempty(ClientIP), Client_IPAddress, ClientIP),\n                Detail = iff(isempty(Parameters), tostring(OperationProperties), Parameters) )\n| sort by TimeGenerated asc"
        },
        "bullets": [
          "Compare SourceIp and the timestamps with the far-side sign-in. SourceIp on the Exchange rows may carry a port suffix. Exchange sometimes records a Microsoft service address in place of the client's, so a different IP on a rule row does not clear it.",
          "A rule that deletes or forwards mail soon after the far-side sign-in pushes the alert towards a likely true positive. Security info registered from the far-side IP does the same."
        ]
      },
      {
        "h2": "Decide: likely false positive, likely true positive or needs review",
        "paragraphs": [
          "Each bullet pairs evidence from the queries with a hedged call. Where two conflict, record both in the ticket and choose needs review."
        ],
        "bullets": [
          "If the far-side IP is in a range you operate, and the DeviceId matches the user's usual device → lean likely false positive.",
          "If dozens of accounts have signed in from the far-side IP on many separate days → lean likely false positive, and find out why that egress is untagged. If they all first appeared on it around the time of the alert → needs review, and check those accounts too.",
          "If one side is a mobile operator's ASN already in the user's 30-day history, and the client is a mail or chat app → lean likely false positive.",
          "If the user says they travelled, and the far-side rows carry a DeviceId registered to them → lean likely false positive.",
          "If every far-side attempt failed or was blocked by Conditional Access → needs review. No session was issued, but someone may hold the password.",
          "If a sign-in succeeded from a hosting or consumer VPN ASN new to the user, and nothing has followed yet → needs review. Ask the user through a channel other than their mailbox.",
          "If one session ID is active on two ASNs in the same minutes, and the far side is neither your own egress nor a mobile operator in the user's history → lean likely true positive.",
          "If a new inbox rule or mailbox forwarding follows the far-side sign-in, or the account's security info changes after it → lean likely true positive, more so when the change comes from the same IP. Hand it to whoever can revoke sessions and reset the password."
        ]
      },
      {
        "h2": "Tuning: named locations, IP address ranges and sensitivity",
        "paragraphs": [
          "Entra and Defender for Cloud Apps keep separate lists of known networks, and Microsoft's guidance is to add sanctioned VPN ranges to both. Tag only ranges you control, because marking a consumer VPN provider's addresses as corporate also hides anyone else on that provider."
        ],
        "bullets": [
          "Entra named locations. In the Microsoft Entra admin center, go to Entra ID > Conditional Access > Named locations, add the public IP ranges for your VPN and office egress, and select Mark as trusted location. Microsoft says trusted locations improve the accuracy of ID Protection's risk calculation.",
          "Defender for Cloud Apps. In the Microsoft Defender portal, go to Settings > Cloud Apps > IP address ranges and select Add IP address range. Use the Corporate category for office ranges and VPN for remote-access egress. Override the location corrects a wrong geolocation.",
          "Both sides. The Impossible travel policy trusts a jump only when both IPs are considered safe and the sensitivity slider is below High.",
          "Sensitivity. Under Cloud Apps > Policies > Policy management, filter to Anomaly detection policy and open Impossible travel. Low suppresses the most and High the least.",
          "Feedback. In the Risky sign-ins report, use Confirm sign-in safe for a false positive and Dismiss sign-in risk for activity that was real but harmless.",
          "Prevention. A Conditional Access sign-in risk policy requiring MFA at medium and high risk makes a stolen password less useful. Token Protection accepts only device-bound sign-in session tokens from supported applications, which today are mainly native Exchange Online, SharePoint Online and Teams clients on registered devices. Most browser sessions are outside its scope."
        ]
      },
      {
        "h2": "How OwlSOC handles this alert",
        "paragraphs": [
          "OwlSOC reads impossible travel alerts from your Microsoft Sentinel workspace through a read-only connector. Alerts from Entra ID Protection and Defender for Cloud Apps reach Sentinel through Microsoft's data connectors. A direct Entra ID connector is scoped on request. Deterministic triage scores each alert. The AI investigation included in the paid tiers is the deeper step and adds a written narrative.",
          "The verdict is hedged: likely true positive, likely false positive, or uncertain and needs review. It comes with calibrated confidence. Any containment action OwlSOC recommends waits for a person on your team to approve it, and it runs only within the write scopes you have granted. Notifications are sent by email."
        ]
      }
    ],
    "faqs": [
      {
        "q": "Why does a VPN trigger impossible travel alerts?",
        "a": "Both detections place a sign-in by its public IP address. A VPN or cloud proxy replaces the user's address with the gateway's, which may be registered in another country, while the user's phone signs in from a local network. Microsoft's guidance is to add sanctioned VPN ranges to named locations in Entra and to IP address ranges in Defender for Cloud Apps."
      },
      {
        "q": "What is the difference between atypical travel and impossible travel in Microsoft Entra?",
        "a": "Atypical travel is Entra ID Protection's own detection, calculated in real time from two sign-ins and licensed with Entra ID P2. Impossible travel is a Defender for Cloud Apps anomaly detection policy that compares user activity at country or region level and excludes failed and non-interactive sign-ins. Entra ID Protection also lists it as an offline risk detection sourced from Defender for Cloud Apps."
      },
      {
        "q": "How do I tell an impossible travel false positive from token theft?",
        "a": "Follow the session ID on the far-side sign-in. A token copied from the user's device carries the same session ID onto the attacker's network. The user's own device is often still active on that session. Then check the following hours for a new inbox rule or a newly registered authentication method. A far-side network already in the user's 30-day history, with no follow-on changes, leans likely false positive."
      },
      {
        "q": "Should I revoke sessions on every impossible travel alert?",
        "a": "Revoking sessions makes every device the user owns sign in again, which is disruptive when the cause turns out to be a VPN or a mobile carrier. Keep it for alerts that lean likely true positive and for privileged accounts you cannot resolve quickly. Where the evidence points to compromise, Microsoft's guidance adds a password reset, and blocking the user if the attacker can pass MFA."
      }
    ],
    "related": [
      {
        "label": "All alert runbooks",
        "href": "/alert-playbooks/"
      },
      {
        "label": "AiTM token theft runbook",
        "href": "/investigate-aitm-token-theft/"
      },
      {
        "label": "OAuth consent grant abuse runbook",
        "href": "/oauth-consent-grant-abuse/"
      },
      {
        "label": "Microsoft Sentinel alert triage",
        "href": "/microsoft-sentinel/"
      }
    ],
    "dateModified": "2026-12-08"
  },
  "encoded-powershell-alert": {
    "slug": "encoded-powershell-alert",
    "eyebrow": "Alert runbook",
    "metaTitle": "Investigate Encoded PowerShell Alerts in Defender | OwlSOC",
    "metaDescription": "Decode -EncodedCommand safely, hunt it with KQL in DeviceProcessEvents, rule out benign sources and follow a decision path to a hedged verdict.",
    "h1": "How to investigate an encoded PowerShell alert in Defender for Endpoint",
    "lede": "To investigate an encoded PowerShell alert in Microsoft Defender for Endpoint, decode the -EncodedCommand value without running it (it is base64 over UTF-16LE text), then read the parent process chain and what the process did next. Many of these alerts trace back to automation that encodes commands to avoid quoting problems. The ones worth escalating usually pair a suspicious parent with a payload that downloads code and runs it in memory.",
    "sections": [
      {
        "h2": "Decode the -EncodedCommand value without running it",
        "paragraphs": [
          "The -EncodedCommand parameter takes a base64 string built from UTF-16LE text. Microsoft documents it as a way to pass commands that need complex quoting. On a command line it is usually shortened to -enc, -ec or -e, and the value shows a capital A every few characters because UTF-16LE stores a zero byte after each ASCII letter. RwBlAHQALQBEAGEAdABlAA== decodes to Get-Date.",
          "Decode the string away from the affected device. The first query below does it inside KQL, where nothing executes. For a long payload, run [Text.Encoding]::Unicode.GetString([Convert]::FromBase64String($blob)) on an analysis workstation; the call only turns bytes into text. CyberChef does the same with From Base64, then Decode text set to UTF-16LE (1200). Never pass the string back to powershell.exe or pipe the decoded text into Invoke-Expression.",
          "A decoded command often holds a second base64 string that goes through GZipStream or DeflateStream before it runs. Unpack each layer in turn: base64-decode it, then decompress it with Gunzip or Raw Inflate in CyberChef. If one will not unpack, record that and treat the payload as unexplained. Example values on this page are synthetic and for illustration only."
        ]
      },
      {
        "h2": "Find the execution in DeviceProcessEvents",
        "paragraphs": [
          "Start with the alert story in the Defender portal. It shows the process tree. Where Defender captured the script through AMSI, the alert may also list the decoded script as evidence.",
          "Then pull the raw events. This query runs in Defender XDR advanced hunting and only reads data. It selects PowerShell by file name and by original file name, so a renamed copy of powershell.exe is included. The regular expression matches -EncodedCommand in full or shortened form, followed by a base64 run. It also accepts the Unicode dashes that PowerShell treats as a parameter prefix.",
          "DecodedCommand comes back empty or garbled when the script has non-ASCII characters or the payload is binary, because base64_decode_tostring reads the bytes as UTF-8 and returns nothing when they are invalid. Smart quotes pasted from a document are one cause of garbled output.",
          "The pattern also misses parameter names broken up with quotes, such as -e\"nc\". Caret escapes are removed by cmd.exe before PowerShell starts, so look for them in InitiatingProcessCommandLine when cmd.exe is the parent. If the alert fired and the query finds nothing, search ProcessCommandLine for FromBase64String."
        ],
        "code": {
          "caption": "KQL: Defender XDR advanced hunting (DeviceProcessEvents)",
          "content": "// Encoded PowerShell launches in the last 7 days, decoded in the results. Read-only.\nlet EncodedParam = @'(?i)\\s[-/\\x{2013}\\x{2014}\\x{2015}]e[ncodema]*\\s+\"?([A-Za-z0-9+/=]{20,})';\nDeviceProcessEvents\n| where Timestamp > ago(7d)\n| where FileName in~ (\"powershell.exe\", \"pwsh.exe\")\n    or ProcessVersionInfoOriginalFileName in~ (\"powershell.exe\", \"pwsh.dll\")\n| where ProcessCommandLine matches regex EncodedParam\n| extend EncodedBlob = extract(EncodedParam, 1, ProcessCommandLine)\n| extend DecodedCommand = replace_regex(base64_decode_tostring(EncodedBlob), @'\\x00', '')\n| project Timestamp, DeviceName, AccountDomain, AccountName,\n    InitiatingProcessParentFileName, InitiatingProcessFileName,\n    InitiatingProcessFolderPath, InitiatingProcessSignatureStatus,\n    InitiatingProcessCommandLine, ProcessCommandLine, DecodedCommand,\n    ProcessId, ProcessCreationTime,\n    InitiatingProcessId, InitiatingProcessCreationTime, DeviceId, ReportId\n| top 200 by Timestamp desc"
        }
      },
      {
        "h2": "Read the parent process chain",
        "paragraphs": [
          "Each row carries two generations above PowerShell: InitiatingProcessFileName is the parent and InitiatingProcessParentFileName the grandparent. When cmd.exe sits in between, judge the grandparent. To climb higher, find the parent's own creation event: the row on the same DeviceId whose ProcessId and ProcessCreationTime equal this row's InitiatingProcessId and InitiatingProcessCreationTime. Match on both because Windows recycles process IDs.",
          "Check the binary as well as its name. InitiatingProcessFolderPath shows whether the direct parent runs from a user-writable location such as AppData, and InitiatingProcessSignatureStatus shows whether its image is signed. Both columns describe the direct parent only, and the grandparent appears by file name alone. When cmd.exe sits in between, pull the creation event for cmd.exe before trusting the grandparent's name. In that row the grandparent is the initiating process, so the same two columns describe it."
        ],
        "bullets": [
          "winword.exe, excel.exe or outlook.exe: a document or attachment started PowerShell. Legitimate add-ins rarely do that with an encoded command.",
          "wscript.exe, cscript.exe or mshta.exe: a script or .hta file is the launcher. Find out where it came from.",
          "explorer.exe under an interactive user with a hidden window: consistent with a shortcut file, or a command the user was persuaded to paste into the Run box.",
          "wsmprovhost.exe or winrshost.exe: the command came in over WinRM, normally from another host. Administrators and intruders both work this way, so find the source host and account in DeviceLogonEvents.",
          "wmiprvse.exe or services.exe: PowerShell was started through WMI or as a service. Lateral movement tools do that from another host, and persistence such as a WMI event subscription or a planted service does it locally. Check DeviceLogonEvents for an inbound logon first. If none explains the launch, find what created the service or subscription on the device.",
          "CcmExec.exe (Configuration Manager), AgentExecutor.exe (Intune Management Extension) or another signed agent running as SYSTEM: expected on a managed estate once tied to a named deployment."
        ]
      },
      {
        "h2": "Common benign sources",
        "paragraphs": [
          "Before judging one alert, find out what normally launches encoded PowerShell in your estate. The query below groups 30 days of launches by parent process. It runs in Microsoft Sentinel, or any Log Analytics workspace that receives DeviceProcessEvents through the Defender XDR connector. There the time column is TimeGenerated, where advanced hunting uses Timestamp.",
          "A parent seen across much of the estate at a steady rate is usually tooling. A parent on one device, first seen today, is the row to open. The sources after the query are common ones. Check them against your own results."
        ],
        "code": {
          "caption": "KQL: Microsoft Sentinel / Log Analytics (DeviceProcessEvents)",
          "content": "// Which parent processes launch encoded PowerShell, and how widely. Read-only.\nDeviceProcessEvents\n| where TimeGenerated > ago(30d)\n| where FileName in~ (\"powershell.exe\", \"pwsh.exe\")\n    or ProcessVersionInfoOriginalFileName in~ (\"powershell.exe\", \"pwsh.dll\")\n| where ProcessCommandLine matches regex @'(?i)\\s[-/\\x{2013}\\x{2014}\\x{2015}]e[ncodema]*\\s+\"?[A-Za-z0-9+/=]{20,}'\n| summarize Launches = count(), Devices = dcount(DeviceId), Accounts = dcount(AccountName),\n    FirstSeen = min(TimeGenerated), LastSeen = max(TimeGenerated)\n    by InitiatingProcessFileName, InitiatingProcessFolderPath,\n       InitiatingProcessParentFileName, InitiatingProcessSignatureStatus\n| order by Devices desc, Launches desc"
        },
        "bullets": [
          "Remote automation over WinRM. Ansible typically wraps task execution in -EncodedCommand. With its default WinRM connection the parent is cmd.exe and the grandparent is winrshost.exe.",
          "Authenticated vulnerability scanners and inventory tools running short collection scripts on a schedule.",
          "Vendor agents for remote management or monitoring, where the parent is the vendor's signed service.",
          "Administrators' own scripts. When PowerShell starts powershell.exe with a script block it encodes the block itself, and the command line carries -inputFormat xml followed by -outputFormat xml or -outputFormat text after the blob.",
          "Configuration Manager and Intune deployments where the packager encoded a command. These agents normally run script files, so expect fewer of these.",
          "Scheduled tasks written by administrators. Intruders use them for persistence too, so check who created the task and when."
        ]
      },
      {
        "h2": "Indicators that point to a likely true positive",
        "paragraphs": [
          "These patterns in the command line or the decoded text should move you towards escalation. Most also appear in authorised security testing, so weigh each with the parent and the account."
        ],
        "bullets": [
          "Download cradles: Net.WebClient with DownloadString, or Invoke-RestMethod and Invoke-WebRequest (irm, iwr), passed straight to Invoke-Expression (iex).",
          "AMSI tampering: references to AmsiUtils and amsiInitFailed, or a patch to AmsiScanBuffer, often split into fragments.",
          "In-memory loading: Reflection.Assembly Load on a decoded byte array, or Add-Type importing VirtualAlloc and CreateThread.",
          "-WindowStyle Hidden with -ExecutionPolicy Bypass. Automation uses the same flags, so they count only next to a suspicious parent.",
          "Defender tampering, such as Set-MpPreference -DisableRealtimeMonitoring or Add-MpPreference -ExclusionPath on a user-writable folder."
        ]
      },
      {
        "h2": "Check what the process did next",
        "paragraphs": [
          "Next, check whether the command did anything observable, starting with network connections from the PowerShell process itself. The query below runs in Defender XDR advanced hunting and reads three days of events for one device.",
          "A public address or domain that nothing else in the estate contacts deserves a reputation check, as does a URL built on a raw IP. An empty result is weak evidence either way: Defender for Endpoint may not record every connection, and a child process may have done the fetching.",
          "For child processes, rerun the first query with its filters moved to InitiatingProcessFileName, InitiatingProcessVersionInfoOriginalFileName and InitiatingProcessCommandLine. Discovery commands such as whoami and nltest soon after the launch raise the likelihood of hands-on activity."
        ],
        "code": {
          "caption": "KQL: Defender XDR advanced hunting (DeviceNetworkEvents)",
          "content": "// Network connections made by encoded PowerShell on one device. Read-only.\n// \"lon-ws-0142.example.test\" is a synthetic device name; replace it.\nDeviceNetworkEvents\n| where Timestamp > ago(3d)\n| where DeviceName =~ \"lon-ws-0142.example.test\"\n| where InitiatingProcessFileName in~ (\"powershell.exe\", \"pwsh.exe\")\n    or InitiatingProcessVersionInfoOriginalFileName in~ (\"powershell.exe\", \"pwsh.dll\")\n| where InitiatingProcessCommandLine matches regex @'(?i)\\s[-/\\x{2013}\\x{2014}\\x{2015}]e[ncodema]*\\s+\"?[A-Za-z0-9+/=]{20,}'\n| project Timestamp, ActionType, RemoteUrl, RemoteIP, RemotePort, RemoteIPType, Protocol,\n    InitiatingProcessFileName, InitiatingProcessId, InitiatingProcessCreationTime,\n    InitiatingProcessAccountName, InitiatingProcessParentFileName\n| order by Timestamp asc"
        }
      },
      {
        "h2": "Decision path",
        "paragraphs": [
          "Record these as leanings in the ticket, beside the evidence. Process telemetry rarely proves intent, so the wording stays hedged."
        ],
        "bullets": [
          "If the parent is a signed management or automation agent and the same decoded command, which reads as routine administration, has a history across many devices over the last 30 days → lean likely false positive.",
          "If a signed management agent pushes a command with no history in the last 30 days to many devices, especially one that downloads code or changes Defender settings → needs review. Intruders who take over a management tool deploy this way.",
          "If the parent is an Office application, wscript.exe, cscript.exe or mshta.exe → lean likely true positive until the launching file is explained.",
          "If the decoded command downloads and executes content from a domain or IP with no history in the estate → lean likely true positive.",
          "If the decoded text touches AmsiUtils or AmsiScanBuffer and no authorised test is under way → lean likely true positive.",
          "If the parent is explorer.exe and the user remembers pasting a command from a web page → lean likely true positive.",
          "If the command was launched through WinRM, WMI or a service and you cannot tie it to your automation platform, whether the source is another host or the device itself → needs review.",
          "If the payload will not decode, or looks harmless but was first seen today on one device → needs review."
        ]
      },
      {
        "h2": "Tuning and prevention",
        "paragraphs": [
          "Fix benign volume at the source where you can. A signed script file called with -File produces no encoded command line, and detection stays untouched.",
          "Otherwise tune narrowly. In the Microsoft Defender portal go to Settings > Microsoft Defender XDR > Alert tuning, or choose Tune alert on the alert. Build the conditions on the evidence that triggered the alert, such as the process and its exact command line. Add the parent process where the rule builder lists it as evidence. Resolve alert keeps a record in the queue; Hide alert stops an incident being created. Microsoft's guidance is to reserve alert tuning for known internal applications and security tests."
        ],
        "bullets": [
          "Attack surface reduction rules, set in Intune under Endpoint security > Attack surface reduction: Block all Office applications from creating child processes, Block Office communication application from creating child processes (the rule that covers Outlook) and Block execution of potentially obfuscated scripts, which needs cloud-delivered protection turned on. Start in Audit, add what your tools need under ASR only per rule exclusions, then switch to Block.",
          "Enable Turn on PowerShell Script Block Logging (Administrative Templates > Windows Components > Windows PowerShell). Event 4104 in the Microsoft-Windows-PowerShell/Operational log then records the script text PowerShell processed, including commands that arrived encoded. PowerShell 7 (pwsh.exe) has its own copy of the policy under Administrative Templates > PowerShell Core and logs to PowerShellCore/Operational.",
          "Constrained Language mode, enforced through App Control for Business, restricts the .NET and Win32 calls that in-memory loaders depend on."
        ]
      },
      {
        "h2": "How OwlSOC handles this alert",
        "paragraphs": [
          "Defender for Endpoint alerts reach OwlSOC through your Microsoft Sentinel workspace. Microsoft's Defender XDR data connector sends them to Sentinel, and OwlSOC reads them from the SecurityAlert table through a connector that is read-only by default. If you run Defender without Sentinel, OwlSOC cannot receive these alerts today. Deterministic triage scores this alert, as it does every alert. On the paid tiers, OwlSOC's AI investigation then goes deeper and writes a narrative of what it found.",
          "The result is a hedged verdict with calibrated confidence: likely true positive, likely false positive, or uncertain and needs review. If OwlSOC recommends a containment action, a person on your team approves it before it runs, within the write scopes you have granted. Reversible actions can be undone, and any that cannot are flagged before approval."
        ]
      }
    ],
    "faqs": [
      {
        "q": "How do I decode a PowerShell -EncodedCommand string safely?",
        "a": "Base64-decode it and read the bytes as UTF-16LE text. On an analysis machine, [Text.Encoding]::Unicode.GetString([Convert]::FromBase64String($blob)) converts the string without executing anything, and CyberChef's From Base64 plus Decode text (UTF-16LE) gives the same result. Never pass the string back to powershell.exe or into Invoke-Expression."
      },
      {
        "q": "Is encoded PowerShell always malicious?",
        "a": "No. Microsoft documents -EncodedCommand as a way to pass commands with complex quoting, and automation such as Ansible uses it routinely. Treat encoding as a reason to read the command, and base the verdict on the decoded content, the parent process, the account and what the process did afterwards."
      },
      {
        "q": "Why does base64_decode_tostring return an empty value for an encoded PowerShell command?",
        "a": "The KQL function returns only valid UTF-8. An ASCII-only script still decodes, leaving null characters you can strip with replace_regex. If the script contains non-ASCII characters, or the blob is compressed or binary, the function returns nothing or garbled text. Copy the string out and decode it offline as UTF-16LE."
      },
      {
        "q": "Should I suppress encoded PowerShell alerts from our management tools?",
        "a": "Only narrowly. An alert tuning rule in the Defender portal (Settings > Microsoft Defender XDR > Alert tuning) can resolve or hide alerts whose evidence matches a specific process and command line. Scope it to the one tool you have verified. A broad rule on any encoded PowerShell would also hide intrusions that use the same technique."
      }
    ],
    "related": [
      {
        "label": "All alert runbooks",
        "href": "/alert-playbooks/"
      },
      {
        "label": "AiTM token theft runbook",
        "href": "/investigate-aitm-token-theft/"
      },
      {
        "label": "Microsoft Defender investigation",
        "href": "/microsoft-defender/"
      },
      {
        "label": "How we evaluate OwlSOC",
        "href": "/evaluation/"
      }
    ],
    "dateModified": "2026-12-08"
  },
  "evaluation": {
    "slug": "evaluation",
    "eyebrow": "Evaluation",
    "metaTitle": "OwlSOC Evaluation Results: 30 Cases, One Failed Bar",
    "metaDescription": "OwlSOC's published evaluation: 30 labelled cases, 15 of 15 true positives escalated, and a false-positive bar we fail at 20% against a 15% target.",
    "h1": "OwlSOC evaluation results, including the bar we fail",
    "lede": "We run OwlSOC's triage against 30 labelled cases before each release and publish what comes back. On the latest run the deterministic triage tier escalated 15 of 15 true positives and missed no criticals. It also escalated 2 of 10 false positives, a 20% rate against our own 15% target, so that bar is currently failed.",
    "sections": [
      {
        "h2": "What was tested",
        "paragraphs": [
          "The evaluation set is 30 synthetic cases. Each one is labelled in advance with the outcome a careful analyst would expect: a priority band, the MITRE ATT&CK technique families involved, and notes on why. OwlSOC is pre-customer, so no customer data is used. The cases are modelled on the alert types our connectors surface."
        ],
        "bullets": [
          "15 true positives, including credential stuffing that ends in a successful sign-in, impossible travel on a privileged account, encoded PowerShell launched from an Office process, a high-risk OAuth consent, anomalous data egress, MFA fatigue ending in an accepted prompt, and a ransomware precursor pattern.",
          "10 false positives, including a business traveller already in the baseline, an administrator running an approved bulk operation, a scheduled scanner, vendor single sign-on, an expected OAuth renewal, and shared-inbox polling.",
          "5 ambiguous cases, such as a first sign-in with no baseline, gradual location drift, and an unknown file hash with only partial indicators."
        ]
      },
      {
        "h2": "The bars, fixed before the run",
        "paragraphs": [
          "Each metric has a pass mark set in advance. Missing a real attack is the costliest failure, so the recall bar is 95% and the bar for missed criticals is zero. Escalating a false positive wastes analyst time but is recoverable, so that bar is 15%.",
          "A case counts as escalated when triage places it in one of the top two priority bands. An ambiguous case passes when it is held below that line for review, neither escalated nor closed as benign."
        ]
      },
      {
        "h2": "Results for the deterministic triage tier",
        "paragraphs": [
          "These figures come from the latest run of the deterministic tier, the rules-based triage that scores every alert. They were last checked against the run output on 7 December 2026."
        ],
        "bullets": [
          "Every alert produced a case: 30 of 30 (bar 100%). Pass.",
          "True positives escalated: 15 of 15 (bar 95%). Pass.",
          "Missed criticals: 0 (bar 0). Pass.",
          "False positives escalated: 2 of 10, a 20% rate (bar 15% or lower). Fail.",
          "Ambiguous cases held for review: 5 of 5 (bar 100%). Pass.",
          "MITRE ATT&CK family recall on true positives: 15 of 15 (bar 90%). Pass.",
          "Time to a deterministic verdict: 43 ms median, 56 ms at the 95th percentile.",
          "Run with the AI tier unavailable: 30 of 30 cases still produced, none dropped and none closed as benign."
        ]
      },
      {
        "h2": "The bar we fail, and why",
        "paragraphs": [
          "Two of the ten false-positive cases were escalated when they should have stayed low priority. One is a domain administrator running an approved bulk user-provisioning operation. The other is an administrator signing in from a country already in their baseline.",
          "The same rule fires in both. A privileged identity raises the potential blast radius, so triage raises the priority. That rule is sound in general and wrong in these two cases, because it cannot know that the bulk operation was approved or that this administrator signs in from that country every week.",
          "For a buyer, a 20% false-positive rate on this tier means an analyst will sometimes be asked to look at privileged-account activity that turns out to be routine. We have left the number as it is."
        ]
      },
      {
        "h2": "What has not been measured",
        "paragraphs": [
          "The AI investigation tier produces the calibrated confidence, the written narrative and the hedged verdict of likely true positive, likely false positive, or uncertain and needs review. It has not yet been run against this set. We publish no accuracy figures for it, and nothing on this page should be read as one. When that run is complete, the results will be added here, including any bar it fails.",
          "The set is also small and synthetic. Thirty cases show how triage behaves on known patterns. They cannot show how it behaves on your alerts, your baseline or your mix of sources."
        ]
      },
      {
        "h2": "Checking it on your own alerts",
        "paragraphs": [
          "The pilot is the test that counts. OwlSOC runs read-only against one of your environments for 30 days at £495, refunded in full on request. Every verdict is hedged and every claim in a timeline cites its source log, so your team can check the reasoning case by case and disagree with it.",
          "If you are comparing vendors, the same questions work on any of them: ask for the labelled set, ask which bars were fixed before the run, and ask which cases failed.",
          "You can also run a smaller version of this test yourself on any AI triage tool:"
        ],
        "bullets": [
          "Start with two weeks of alerts your team has already dispositioned. Their outcomes are your ground truth.",
          "For each alert, record what your team concluded and what the tool concluded. Agreement with your own analysts tells you more than any vendor accuracy figure.",
          "Count the disagreements in each direction separately. A tool that escalates everything has a different problem from one that misses attacks. A single accuracy figure hides which one you have.",
          "Note how many alerts came back uncertain and read two of them. If none did, ask what happened to the alerts where the evidence was thin.",
          "Trace one claim in each verdict back to its source log. If you cannot check the reasoning, you are being asked to trust a score."
        ]
      }
    ],
    "faqs": [
      {
        "q": "What are OwlSOC's evaluation results?",
        "a": "On the latest run against 30 labelled synthetic cases, the deterministic triage tier escalated 15 of 15 true positives, missed no criticals, matched MITRE ATT&CK technique families on 15 of 15, and held 5 of 5 ambiguous cases for review. It escalated 2 of 10 false positives, a 20% rate against a 15% target, which is a failed bar."
      },
      {
        "q": "Which evaluation bar does OwlSOC currently fail?",
        "a": "The false-positive bar. The deterministic triage tier escalated 2 of 10 false-positive cases, a 20% rate against its own 15% target. Both cases involve a privileged account doing legitimate work: an approved bulk user-provisioning operation, and a sign-in from a country already in the administrator's baseline."
      },
      {
        "q": "Has the AI investigation tier been evaluated?",
        "a": "Not yet. The published figures cover the deterministic triage tier only. The AI investigation tier, which produces the calibrated confidence, narrative and hedged verdict, has not been run against the evaluation set, so OwlSOC publishes no accuracy figures for it. Results will be added to the evaluation page when that run is complete."
      },
      {
        "q": "Does the evaluation use real customer data?",
        "a": "No. The 30 cases are synthetic and labelled in advance: 15 true positives, 10 false positives and 5 ambiguous cases. OwlSOC is pre-customer. The set shows how triage behaves on known patterns and is not a guarantee about any specific environment, which is what the 30-day refundable pilot is for."
      },
      {
        "q": "How fast is OwlSOC's triage verdict?",
        "a": "On the evaluation set, the deterministic triage verdict took 43 ms at the median and 56 ms at the 95th percentile. The AI investigation, which pulls the surrounding logs and writes up the case, typically completes in minutes. It has not been timed end to end, so no figure is published for it."
      },
      {
        "q": "Can you tell whether an AI SOC works before connecting it?",
        "a": "Only partly, because a fixed test set says nothing about your own alert mix. Before connecting anything, check whether the vendor publishes its labelled test set with pass marks fixed before the run, whether it can show you a case its tool got wrong, and whether every verdict traces back to a source log. Then test it on your own alerts. OwlSOC's pilot runs read-only against one of your environments for 30 days at £495, refunded in full on request."
      }
    ],
    "related": [
      {
        "label": "Impossible travel alert runbook",
        "href": "/impossible-travel-alert/"
      },
      {
        "label": "Is an autonomous SOC safe?",
        "href": "/is-an-autonomous-soc-safe/"
      },
      {
        "label": "Alert triage runbooks",
        "href": "/alert-playbooks/"
      },
      {
        "label": "What is an AI SOC?",
        "href": "/ai-soc/"
      }
    ],
    "dateModified": "2026-12-08"
  },
  "is-an-autonomous-soc-safe": {
    "slug": "is-an-autonomous-soc-safe",
    "eyebrow": "Autonomy & safety",
    "metaTitle": "Is an Autonomous SOC Safe? The Case for a Human | OwlSOC",
    "metaDescription": "Autonomous and agentic SOC tools promise to investigate and act alone. The honest safety case for a human in the loop, and how OwlSOC draws the line.",
    "h1": "Is an autonomous SOC safe?",
    "lede": "Autonomous, or agentic, SOC tools promise to investigate alerts and take action without a human. Investigating alerts without a human is a step forward. Acting on them without one is where the risk sits. This is the honest case for keeping a human in the loop on anything that changes your environment, and how OwlSOC draws that line by default.",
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
          "The question is which step the autonomy applies to. Investigation is bounded: the worst case is a wrong verdict a human can overrule. Containment is unbounded: the worst case is real-world disruption that is hard to undo and happens while everyone is asleep.",
          "That asymmetry is why a blanket \"it acts on its own\" is a red flag, not a feature. What matters for any automated action is its blast radius: how reversible it is, and who is affected if it fires on a false positive."
        ],
        "bullets": [
          "Low blast radius, safe to automate: reading logs, correlating, writing a verdict, opening a case.",
          "High blast radius, needs a human: isolating a device, disabling an account, revoking sessions, blocking at the edge.",
          "Never safe to automate: closing a case as benign without a person ever seeing it. Nobody reviews that decision afterwards.",
          "The test for any action: if it fired right now on a false positive, what breaks, and how fast can you reverse it?"
        ]
      },
      {
        "h2": "The safety case for a human in the loop",
        "paragraphs": [
          "Keeping a person on the approval step buys three safeguards. Reversibility: a human can weigh whether an action can be undone before it runs. Least privilege: the tool can only do what you have explicitly granted, so an over-confident verdict cannot reach beyond its scope. Accountability: every recommended and approved action is logged, so there is an audit trail rather than a black-box decision.",
          "Done well, the human step does not cost you much time. The investigation is already finished and written up; the person is approving a recommended action with the evidence in front of them, not redoing the work. The slow part of security is the investigation, and that is the part the AI removes."
        ]
      },
      {
        "h2": "How OwlSOC draws the line",
        "paragraphs": [
          "OwlSOC investigates autonomously and stops at the point of action. It connects read-only by default, so out of the box it cannot change anything in your environment at all. It produces a hedged verdict — likely true positive, likely false positive, or uncertain and needs review — with an evidence-linked timeline, and recommends a next action.",
          "That action only runs after a human on your team approves the specific action, and only on the write scopes you have explicitly granted. The API enforces this, not the interface. Everything is logged. Reversible actions can be undone in one click; the few that cannot be reversed are flagged and need an explicit extra confirmation before approval."
        ]
      },
      {
        "h2": "Questions to ask any \"autonomous\" vendor",
        "paragraphs": [
          "If you are evaluating a tool that markets autonomy, ask these questions before you watch the demo."
        ],
        "bullets": [
          "By default, can the tool change my environment, or is it read-only until I grant more?",
          "Which actions can it take without a human, and what is the blast radius of each?",
          "Is every action scoped to permissions I explicitly grant, and enforced server-side?",
          "Which actions are reversible, and how do I undo one?",
          "Is there a complete, exportable audit trail of what it did and why?",
          "When it is unsure, does it act anyway or flag for review?",
          "Can you show me an investigation where the tool was wrong, and what would have happened if it had been allowed to act?"
        ]
      },
      {
        "h2": "The honest limits",
        "paragraphs": [
          "A human-in-the-loop design does not make the investigation infallible. OwlSOC will get cases wrong, the same way an analyst will, which is why the verdict stays hedged and ambiguous cases are surfaced as needs review rather than miscalled. The safeguard is procedural: a person decides before anything changes, and can trace every claim back to the source log.",
          "It also depends on that person acting. Someone has to review the recommendation and approve or reject it. OwlSOC shortens the path from alert to an informed decision. By design, it does not make the containment call for you."
        ]
      }
    ],
    "faqs": [
      {
        "q": "Is an autonomous SOC safe?",
        "a": "Autonomous investigation is safe and useful — the worst case is a wrong verdict a human can overrule. Autonomous action is the risk: a tool that isolates devices or disables accounts on its own can disrupt real users out of hours on a false positive. The safe pattern is autonomous investigation with a human approving anything that changes your environment. OwlSOC works this way and is read-only by default."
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
        "a": "Not meaningfully. The slow part of security is the investigation, and that is done autonomously, typically in minutes. By the time a human is involved, the case is fully written up with a hedged verdict and a recommended action, so they are approving with the evidence in front of them rather than redoing the work."
      },
      {
        "q": "Is OwlSOC an autonomous SOC?",
        "a": "OwlSOC is autonomous at investigation and human-approved at action. It triages and investigates every alert on its own and returns a sourced verdict, but it does not contain threats by itself: a human approves any action, execution is write-grant-gated, and the default connection is read-only. It is deliberately not autonomous at the point where autonomy carries real-world risk."
      },
      {
        "q": "Is read-only access enough to investigate an alert?",
        "a": "Yes. Investigating an alert is a reading job: the alert itself, the surrounding logs, and the identity, device and network signals needed to reconstruct what happened. All of that is available with read-only access. Write access is only needed to change something, and that is the step a person should approve anyway. You can grant it later and limit it to specific scopes."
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
        "label": "AI SOC vs SOAR",
        "href": "/ai-soc-vs-soar/"
      },
      {
        "label": "How we evaluate OwlSOC",
        "href": "/evaluation/"
      }
    ],
    "dateModified": "2026-12-08"
  },
  "ai-soc-pricing": {
    "slug": "ai-soc-pricing",
    "eyebrow": "Pricing",
    "metaTitle": "AI SOC Pricing: How It's Charged and What It Costs | OwlSOC",
    "metaDescription": "AI SOC pricing explained: per-alert, per-endpoint and per-environment models, what drives cost, and OwlSOC's prices, from £495 per environment a month.",
    "h1": "How much does an AI SOC cost?",
    "lede": "Most AI SOC vendors will not show you a price until you have sat through a demo. That makes AI SOC pricing hard to compare and easy to overspend on. This page covers the pricing models you will meet, what drives the cost, and what OwlSOC charges: £495, £1,495 or £2,995 per monitored environment per month, billed monthly with no minimum term. We publish it so you can see the number before you talk to us.",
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
          "Price against your real volume rather than a headline figure. Ask what a typical month looks like for an estate like yours, and what makes the number go up."
        ]
      },
      {
        "h2": "What OwlSOC costs",
        "paragraphs": [
          "OwlSOC is priced per monitored environment, per month, billed monthly with no minimum term. We publish it because hiding it does not help you.",
          "Standalone is £495 a month per environment: AI investigation on every alert, evidence-linked timelines, MITRE ATT&CK mapping, and the read-only client portal. Core is £1,495 a month per environment: everything in Standalone plus multi-environment support, baseline-deviation signals, recommended actions with human approval, and a full audit trail with undo. Compliance is £2,995 a month per environment: everything in Core plus exportable case reports for your SOC 2, ISO 27001 or GDPR evidence, audit log export, a monthly executive review, and direct founder access.",
          "Every tier starts with a £495, 30-day, fully-refundable pilot on one environment. It is not free: you pay £495, and you get all of it back if you ask within 30 days. One email, no reason required."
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
      {
        "label": "AI SOC vs MDR",
        "href": "/ai-soc-vs-mdr/"
      },
      {
        "label": "AI SOC vs hiring a SOC team",
        "href": "/ai-soc-vs-soc-team/"
      },
      {
        "label": "What is an AI SOC?",
        "href": "/ai-soc/"
      },
      {
        "label": "UK AI SOC & data residency",
        "href": "/uk-ai-soc/"
      }
    ],
    "dateModified": "2026-12-08"
  },
  "uk-ai-soc": {
    "slug": "uk-ai-soc",
    "eyebrow": "UK & data residency",
    "metaTitle": "UK AI SOC with UK/EU Data Residency | OwlSOC",
    "metaDescription": "A UK-based AI SOC for Microsoft Sentinel and AWS Security Hub, with UK/EU data residency and no model training. What it means for UK GDPR and procurement.",
    "h1": "A UK-based AI SOC, with UK/EU data residency",
    "lede": "OwlSOC is a UK-based, founder-led AI SOC that investigates alerts from Microsoft Sentinel and AWS Security Hub, including the Microsoft Defender alerts Sentinel collects. Data stays in the UK or EU, access is read-only by default, and we do not train models on your data. If your security or procurement team cares where alerts are processed and by whom, here is exactly how OwlSOC handles it.",
    "sections": [
      {
        "h2": "Why residency and location matter",
        "paragraphs": [
          "For a UK organisation, where security data is processed shows up in your UK GDPR obligations, your procurement questionnaires, and often your own customers' requirements. Many of the AI SOC tools on the market are US-based and process data in US regions by default, which can turn a quick evaluation into a data-transfer and due-diligence exercise.",
          "OwlSOC is built to make that part boring. UK-based team, UK/EU data residency, and a data-handling posture designed to answer a procurement questionnaire honestly rather than around it."
        ]
      },
      {
        "h2": "Where your data lives",
        "paragraphs": [
          "OwlSOC processes your alert data in the UK or EU, encrypted in transit and at rest. It connects read-only by default to Microsoft Sentinel and AWS Security Hub. Microsoft Defender alerts reach OwlSOC through your Sentinel workspace, so you need Sentinel for those. For each alert it reads only the security signal needed to investigate it — the alert, the surrounding logs, and the identity, device and network context — and nothing outside that scope. If you also grant read access to Microsoft Defender for Endpoint, OwlSOC reads your device inventory and internet exposure to build an asset view.",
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
          "OwlSOC does not train any model on customer data — ours or a third party's — and that is a contractual commitment that extends to every sub-processor in our pipeline. Investigation happens against your data without learning from it. This is the question that most often trips up AI tooling in procurement.",
          "Bring your security or procurement team to the intro call and we will go through the architecture, the sub-processor list and the data-processing agreement before anything is signed."
        ]
      },
      {
        "h2": "How this maps to UK GDPR and procurement",
        "paragraphs": [
          "Residency, read-only access, a no-training commitment, and a DPA cover most of what a UK data-protection review asks about a processor. If your organisation works to frameworks like Cyber Essentials, or falls under regimes such as NIS2 or DORA, OwlSOC's posture is designed to slot into that evidence rather than complicate it.",
          "Those frameworks are your obligations, not certifications OwlSOC claims on your behalf. We will support your evidence-gathering, and we are straight about our own certification status below."
        ]
      },
      {
        "h2": "What OwlSOC is, and is not, certified for",
        "paragraphs": [
          "OwlSOC is not yet SOC 2 or ISO 27001 certified, and we will not imply otherwise. What we can do today is share our current security posture, our sub-processor list, and our data-processing agreement, and answer your questionnaire directly.",
          "On the Compliance tier, OwlSOC also produces exportable case reports and audit-log exports you can fold into your own SOC 2, ISO 27001 or GDPR evidence."
        ]
      }
    ],
    "faqs": [
      {
        "q": "Is OwlSOC UK-based?",
        "a": "Yes. OwlSOC is a UK-based, founder-led team, and it processes alert data in the UK or EU. It investigates alerts from Microsoft Sentinel and AWS Security Hub, including the Microsoft Defender alerts Sentinel collects, for UK and EU organisations."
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
        "a": "No, neither certification is in place yet. We are glad to share our current security posture, sub-processor list and data-processing agreement before you sign. On the Compliance tier, OwlSOC also exports case reports and audit logs to support your own SOC 2, ISO 27001 or GDPR evidence."
      },
      {
        "q": "Can you sign a DPA?",
        "a": "Yes. A data-processing agreement is available on request, and we will walk your security or procurement team through it, along with the architecture and sub-processor list, before any paid pilot begins."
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
        "label": "Microsoft Sentinel alert triage",
        "href": "/microsoft-sentinel/"
      },
      {
        "label": "How we evaluate OwlSOC",
        "href": "/evaluation/"
      }
    ],
    "dateModified": "2026-12-08"
  },
  "ai-soc": {
    "slug": "ai-soc",
    "eyebrow": "AI SOC",
    "metaTitle": "What Is an AI SOC? Definition & How It Works | OwlSOC",
    "metaDescription": "An AI SOC (AI security operations centre) investigates every alert, typically in minutes, and a human approves any action. How it works, and its limits.",
    "h1": "What is an AI SOC?",
    "lede": "An AI SOC (AI security operations centre) uses AI to triage and investigate every security alert, typically in minutes, then hands your team a hedged verdict and a recommended action to approve. The AI does the investigation work; a person stays in control of anything that changes your environment.",
    "sections": [
      {
        "h2": "AI SOC, defined",
        "paragraphs": [
          "An AI SOC (AI security operations centre) is an AI-driven layer over your existing security tools that does the first-pass work of a security operations centre: it triages alerts, correlates the surrounding logs, builds a timeline, and writes up what it found. A traditional SOC does this with analysts on shift. An AI SOC does it on every alert, in minutes, around the clock.",
          "The aim is to change what the queue looks like by the time a person reads it. Instead of a raw alert with no context, an analyst gets a sourced investigation and a recommended next step, and decides from there."
        ]
      },
      {
        "h2": "How it differs from a traditional SOC and from plain automation",
        "paragraphs": [
          "A traditional SOC is constrained by analyst hours. Not every alert gets a full investigation; depth and consistency vary by shift and by how busy the queue is. An AI SOC removes the hours constraint from triage: every alert is investigated the same way, whether it fires at 11am on a Tuesday or 3am on a Sunday.",
          "It is also more than a SOAR playbook. Automation runs fixed if-this-then-that rules; it cannot reason about an alert it has not seen before or explain why a signal matters. An AI SOC reads the actual evidence, reasons across sources, and produces a narrative a human can check line by line."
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
          "An AI SOC should investigate and recommend; a human approves anything that touches your environment. The verdict is deliberately hedged: likely true positive, likely false positive, or uncertain and needs review. A hedge your team can check is worth more than a false certainty.",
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
          "OwlSOC is an AI SOC that sits read-only on top of the tools you already run, with no agents to install. It reads alerts from Microsoft Sentinel and findings from AWS Security Hub. Microsoft Defender for Endpoint and Defender for Office 365 alerts are investigated once Microsoft's Defender XDR data connector sends them to your Sentinel workspace. Without Sentinel, OwlSOC cannot read Defender alerts. (AWS GuardDuty and Entra ID are scoped on request, not shipped today.) It works in two tiers. Standard deterministic triage runs on every alert and returns a score. The AI investigation — calibrated confidence, a root-cause narrative, and the hedged true-positive/false-positive verdict — is the deeper step included in the paid tiers.",
          "Each AI investigation produces an evidence-linked timeline, MITRE ATT&CK mapping, resolved entities, a plain-language verdict, and a recommended action, typically in minutes, 24/7. A human on your team approves any containment before it runs; execution is write-grant-gated. You can review every case in the client portal, where each claim pivots back to its source log, and export case reports (incl. PDF) to support your own SOC 2, ISO 27001, or GDPR reporting.",
          "It starts with a £495, 30-day fully refundable pilot, then from £495 a month per monitored environment, billed monthly with no minimum term. Connections are read-only by default, and you are live within roughly 48 hours of access."
        ]
      }
    ],
    "faqs": [
      {
        "q": "What is an AI SOC?",
        "a": "An AI SOC is a security operations capability that uses AI to triage and investigate security alerts. It correlates logs, builds an evidence-linked timeline, maps the activity to MITRE ATT&CK and returns a hedged verdict with a recommended action. Every alert gets a full investigation, typically in minutes, day or night. A human approves any action before it touches your environment."
      },
      {
        "q": "Is an AI SOC the same as MDR?",
        "a": "Not quite. Managed detection and response (MDR) is usually a third-party team, often with its own tooling and a multi-year contract. An AI SOC is a capability that does the investigation work with AI and can sit on top of the security stack you already run. OwlSOC, for example, connects read-only to Microsoft Sentinel (including the Defender alerts sent to it) and AWS Security Hub rather than replacing them, and your team keeps full visibility into the reasoning behind every case."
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
        "label": "Is an autonomous SOC safe?",
        "href": "/is-an-autonomous-soc-safe/"
      },
      {
        "label": "AI SOC vs SOAR",
        "href": "/ai-soc-vs-soar/"
      },
      {
        "label": "AI SOC vs XDR",
        "href": "/ai-soc-vs-xdr/"
      }
    ],
    "dateModified": "2026-12-08"
  },
  "ai-soc-vs-mdr": {
    "slug": "ai-soc-vs-mdr",
    "eyebrow": "Comparison",
    "metaTitle": "AI SOC vs MDR vs SOC: How the Three Differ | OwlSOC",
    "metaDescription": "AI SOC vs MDR vs an in-house SOC: alert coverage, SLAs, what you can see, who approves actions, and cost. For teams on Microsoft Sentinel or AWS.",
    "h1": "AI SOC vs MDR: how the two models differ",
    "lede": "You can have alerts investigated by your own SOC team, by a managed detection and response (MDR) provider, or by an AI SOC. An AI SOC investigates every alert on top of the security tools you already run, typically in minutes. Traditional MDR pairs human analysts with a managed platform, often triaging a sample under an SLA. The right choice depends on whether you can staff a 24/7 rota yourself, want a human-led service you outsource end to end, or want full coverage and visible reasoning on your existing Sentinel or AWS estate.",
    "sections": [
      {
        "h2": "What each model is",
        "paragraphs": [
          "MDR (Managed Detection and Response) is a mature, human-led service. A provider runs a SOC for you: analysts, often a managed detection platform, defined SLAs, and a contract. It has been the default outsourced-security answer for years.",
          "An AI SOC is a different shape. OwlSOC connects read-only to the tooling you already run and investigates the alerts it produces. When an alert fires, it pulls the relevant logs, builds an evidence-linked timeline, maps the activity to MITRE ATT&CK, and returns a plain-language verdict, typically in minutes, 24/7. It investigates and recommends; a human on your team approves any action before it runs."
        ]
      },
      {
        "h2": "MDR vs SOC: what the two terms mean",
        "paragraphs": [
          "A SOC (security operations centre) is the function that watches your alerts, investigates them and coordinates the response: people, process and tooling. You can staff it in-house with your own analysts, or buy it as a service, and MDR is one of the most common ways to buy it. An MDR provider runs that function for you under an SLA and a contract.",
          "So MDR vs SOC is mostly a build-or-buy decision. An in-house SOC keeps the context and the decisions with people who know your estate, but genuine 24/7 cover means five or more analysts on a rota plus a lead, and months of hiring. MDR gets you a staffed service sooner, with less visibility into how each alert was handled and usually a longer contract. An AI SOC sits between the two: it does the investigation on every alert on top of your existing tools, and your own team makes the decisions."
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
          "On latency, an AI SOC returns a full investigation typically in minutes, at any hour, because it does not wait for an analyst to pick the ticket up. MDR latency varies by tier and SLA. Human review adds judgement that automation cannot fully replace.",
          "Transparency is where the gap is widest. With MDR you usually receive a summary-level finding from the provider's platform. With OwlSOC you see the reasoning and the source logs: every claim in the timeline cites a source log line or pivot ID, so your team can open any step, check it, and disagree with the verdict. Verdicts stay hedged, likely true positive, likely false positive, or uncertain and needs review, rather than asserting a confirmed threat."
        ],
        "bullets": [
          "Coverage: every alert investigated vs sampled or SLA-queued",
          "Latency: typically in minutes, 24/7 vs varies by SLA and analyst availability",
          "Transparency: source-linked reasoning you can audit vs summary-level findings"
        ]
      },
      {
        "h2": "Comparing MDR SLAs",
        "paragraphs": [
          "MDR providers can quote similar response times while measuring different things, so read each SLA's definitions before comparing the headline numbers. The points below are where providers tend to differ.",
          "OwlSOC has no analysts on shift, so compare it on what happens to each alert. It investigates alerts as they arrive, typically in minutes, and sends case alerts to your team by email. Any response action waits for a person on your team to approve it."
        ],
        "bullets": [
          "The clock: whether it stops at acknowledgement, at triage complete, or when you are notified",
          "Severity scope: which severities the SLA covers, and what happens to low and informational alerts",
          "Hours: whether the SLA applies 24/7 or only in business hours",
          "Response: whether it means a notification to you or an action the provider takes in your environment",
          "Evidence: what arrives with each notification, and whether you can see how the alert was investigated"
        ]
      },
      {
        "h2": "Where it runs, and who approves actions",
        "paragraphs": [
          "An AI SOC sits on top of your existing stack. OwlSOC connects read-only by default to Microsoft Sentinel and AWS Security Hub, with no agents to install and no migration. Microsoft Defender for Endpoint and Defender for Office 365 alerts are covered once Microsoft's Defender XDR connector sends them to your Sentinel workspace. Without Sentinel, OwlSOC cannot see Defender alerts today. You are live within roughly 48 hours of granting access. MDR engagements more commonly involve onboarding the provider's tooling and a longer contract; this varies by vendor.",
          "On response, OwlSOC is human-approval-gated and write-grant-gated. It can execute an approved action, such as revoking a session or isolating a device, but only after a human on your team approves the specific action and only on the write scopes you have granted. It is not autonomous. MDR providers typically take defined response actions on your behalf under the terms of the engagement, with their analysts in the loop."
        ]
      },
      {
        "h2": "Cost shape",
        "paragraphs": [
          "The commercial models differ as much as the technical ones. MDR is commonly priced in five figures a year and structured around annual or multi-year contracts. That can be the right fit for an organisation that wants a full service it does not have to operate.",
          "OwlSOC starts from £495 a month per monitored environment, billed monthly with no minimum term. You begin with a £495, 30-day, fully-refundable pilot on one environment, so the proof sits on your own alerts before any commitment."
        ]
      },
      {
        "h2": "When MDR still makes sense",
        "paragraphs": [
          "MDR is the better answer in several cases. If you want to fully outsource security operations and have a provider own response end to end, that is what MDR is built for. If your estate spans tooling well beyond Microsoft and AWS, or you need broad coverage across many heterogeneous sources today, a mature MDR may fit better.",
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
        "a": "No. OwlSOC does the first-pass investigation on every alert and recommends an action, but a human on your team approves anything before it touches your environment. It is human-approval-gated and write-grant-gated, not autonomous. If you have analysts, it handles triage so their hours go to the judgement calls."
      },
      {
        "q": "How is AI SOC pricing different from MDR pricing?",
        "a": "OwlSOC starts from £495 a month per monitored environment, billed monthly with no minimum term, beginning with a £495 30-day fully-refundable pilot. Traditional MDR is commonly priced in five figures a year and structured around annual or multi-year contracts, though this varies by provider."
      },
      {
        "q": "Do I have to migrate tools to use an AI SOC?",
        "a": "No. OwlSOC connects read-only to Microsoft Sentinel and AWS Security Hub with no agents to install and no migration. Microsoft Defender alerts are covered when they reach your Sentinel workspace. You are typically live within roughly 48 hours of granting access. MDR engagements more often involve onboarding the provider's own tooling."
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
    ],
    "dateModified": "2026-12-08"
  },
  "ai-soc-vs-soc-team": {
    "slug": "ai-soc-vs-soc-team",
    "eyebrow": "Comparison",
    "metaTitle": "AI SOC vs Hiring a SOC Team | OwlSOC",
    "metaDescription": "AI SOC vs building an in-house 24/7 SOC team: compare cost, time to live, and coverage. £500k+/year vs from £495/month, live in days.",
    "h1": "AI SOC vs hiring a SOC team: build vs buy",
    "lede": "An in-house 24/7 SOC team costs north of £500k a year fully loaded and takes 6 to 12 months to hire and ramp. An AI SOC gives you 24/7 alert coverage on top of your existing stack from £495 a month, live within days. For most small-to-mid teams, the AI SOC is the faster, cheaper way to get coverage, and if you already have analysts it hands them evidence-linked cases with a hedged verdict instead of raw alerts.",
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
          "An AI SOC does the first-pass triage and investigation work on top of the tooling you already run. OwlSOC connects read-only by default to Microsoft Sentinel and AWS Security Hub, with no agents to install. Microsoft Defender alerts are covered once they reach your Sentinel workspace. Deterministic triage scores every alert as it fires. The AI investigation step then pulls the relevant logs, builds an evidence-linked timeline where every claim cites a source log or pivot ID, maps the activity to MITRE ATT&CK, and returns a plain-language verdict, typically in minutes, 24/7.",
          "Verdicts are hedged on purpose: likely true positive, likely false positive, or uncertain and needs review. The AI investigation, which carries the calibrated confidence and the root-cause narrative, is a separate step included in the paid tiers, not the base output. OwlSOC investigates and recommends; a human on your team approves any action before it runs, and execution is write-grant-gated. It is not autonomous."
        ]
      },
      {
        "h2": "Build vs buy, side by side",
        "paragraphs": [
          "What separates the two options is the commitment you take on and how fast coverage starts. A team gives you deep human judgement and the ability to handle anything, at a high fixed cost and a long lead time. An AI SOC gives you consistent 24/7 triage and investigation across every alert, live in days, billed monthly with no minimum term."
        ],
        "bullets": [
          "Cost: £500k+/year for a team vs from £495/month per monitored environment",
          "Time to live: 6 to 12 months to hire vs within ~48 hours of access",
          "Coverage: depth and consistency vary by shift vs every alert triaged, with paid-tier AI investigation on each",
          "Existing stack: a team works with it; OwlSOC sits on top of Sentinel or AWS Security Hub, read-only first",
          "Commitment: permanent headcount vs monthly billing, no minimum term, 30-day fully-refundable pilot",
          "Who approves containment: your team in both cases; with OwlSOC every action is human-approved and logged"
        ]
      },
      {
        "h2": "It augments a security function, it does not replace one",
        "paragraphs": [
          "An AI SOC does first-pass triage and investigation; it does not replace a security function, threat hunting, detection engineering, or incident command. If you have no security capability today, OwlSOC gives you 24/7 coverage you would otherwise have no way to afford, and a human still approves anything that touches your environment.",
          "If you already have analysts, the value is different. Instead of working a queue of raw alerts, your team receives evidence-linked cases: the timeline, the MITRE mapping, the affected entities already resolved, a hedged verdict, and a recommended action ready for approval. The repetitive triage that burns out analysts gets handled before it reaches them, so their time goes to the cases that genuinely need a human."
        ]
      },
      {
        "h2": "When each option makes sense",
        "paragraphs": [
          "Build an in-house 24/7 SOC when the scale, regulatory posture, or risk profile justifies a permanent team and you can absorb the cost and the hiring timeline. Buy an AI SOC when you need coverage now, you run Microsoft Sentinel or AWS Security Hub, and you want to prove value before committing budget. You can do both: run OwlSOC as the always-on first pass and keep analysts for the work that needs them."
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
        "a": "No. An AI SOC does first-pass triage and investigation; it does not replace a security function, threat hunting, or incident command. If you already have analysts, OwlSOC hands them evidence-linked cases with a hedged verdict and a recommended action instead of raw alerts, so their time goes to the cases that need a human."
      },
      {
        "q": "How fast can an AI SOC be running compared with hiring?",
        "a": "Hiring and ramping a 24/7 team typically takes 6 to 12 months. OwlSOC is live within about 48 hours of being granted access, with no agents to install and read-only connections to your existing stack by default."
      },
      {
        "q": "Does the AI take containment actions on its own?",
        "a": "No. OwlSOC investigates and recommends; a human on your team approves any action before it runs, and execution is write-grant-gated. Verdicts are hedged as likely true positive, likely false positive, or uncertain and needs review, never as a confirmed threat."
      },
      {
        "q": "Which tools does an AI SOC work with?",
        "a": "OwlSOC connects to Microsoft Sentinel and AWS Security Hub, sitting on top of the stack you already run. Microsoft Defender for Endpoint and Defender for Office 365 alerts are covered when they reach your Sentinel workspace, so you need Sentinel for those. Other sources such as AWS GuardDuty or Entra ID can be scoped on request but are not shipped today."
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
    ],
    "dateModified": "2026-12-08"
  },
  "microsoft-sentinel": {
    "slug": "microsoft-sentinel",
    "eyebrow": "Use case",
    "metaTitle": "Microsoft Sentinel Alert Triage Automation | OwlSOC",
    "metaDescription": "Automate Microsoft Sentinel alert triage. OwlSOC connects read-only, investigates every alert and returns a hedged, sourced verdict. You approve actions.",
    "h1": "Automate Microsoft Sentinel alert triage with OwlSOC",
    "lede": "OwlSOC automates alert triage for Microsoft Sentinel. It connects read-only over OAuth, reads every alert Sentinel writes to the SecurityAlert table, and triages and investigates each one. For each alert it pulls the relevant logs, correlates across your sources, resolves the affected entities and maps the activity to MITRE ATT&CK. It returns a hedged verdict with a recommended action, typically in minutes. A human on your team approves any containment before it runs.",
    "sections": [
      {
        "h2": "How OwlSOC connects to Microsoft Sentinel",
        "paragraphs": [
          "Read-only, over OAuth, with nothing to install. You create an Entra app registration with the Log Analytics Reader or Microsoft Sentinel Reader role on the workspace, and OwlSOC signs in as that app. There are no agents, no collectors, and nothing in your traffic path. OwlSOC reads the alerts Sentinel writes to the SecurityAlert table, plus the SigninLogs table for context during an investigation.",
          "Access is scoped to the security signal needed to investigate an alert, and it is auditable from your side. Most environments are live within roughly 48 hours of access being approved, which is usually the slowest part on your end."
        ],
        "bullets": [
          "A read-only Entra app registration (Log Analytics Reader or Microsoft Sentinel Reader role)",
          "No agents, sensors, or log forwarding to deploy",
          "Read-only by default; write access is a separate, explicit grant",
          "UK / EU data residency, encrypted in transit and at rest"
        ]
      },
      {
        "h2": "What OwlSOC does with each Sentinel alert",
        "paragraphs": [
          "Every alert gets two layers of work. First, standard deterministic triage scores it, with no calibrated confidence. Then the AI investigation, included in the paid tiers, does the work an analyst would: it pulls the relevant logs from Sentinel and your other connected sources, correlates the signals, and resolves the user, device, and network entities involved.",
          "The output reads like an analyst's write-up, not a raw alert. You get a chronological, evidence-linked timeline, MITRE ATT&CK technique mapping, the resolved affected entities, and a plain-language verdict with a recommended next action. OwlSOC never returns a confirmed verdict: only likely true positive, likely false positive, or uncertain and flagged for review. The AI investigation also carries a calibrated confidence figure and a root-cause narrative."
        ],
        "bullets": [
          "Pulls and correlates the logs behind the alert, across sources",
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
          "An investigation you cannot check is just another alert. OwlSOC shows its working, so your team keeps full ownership of the decision."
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
          "A mid-sized estate can fire hundreds of Sentinel alerts a day. Most are noise, a few are not, and a small team cannot fully investigate all of them, so alerts get a nine-second glance or a place in a queue. OwlSOC investigates every one to the same depth, so triage stops being a sampling exercise.",
          "If you already have analysts, OwlSOC does the first-pass investigation and hands them a sourced write-up, so they spend their time on the cases that warrant a human rather than on clearing the queue. It sits on top of the Sentinel you already run, so there is no migration."
        ]
      },
      {
        "h2": "Try it on your own Sentinel alerts",
        "paragraphs": [
          "OwlSOC starts with a £495, 30-day fully-refundable pilot on one monitored environment, so the proof sits on your own data rather than a slide. After that it is from £495 per month per monitored environment, billed monthly with no minimum term. Read-only by default, no agents to install, and live within roughly 48 hours of access.",
          "Alongside Microsoft Sentinel, OwlSOC reads findings from AWS Security Hub. Microsoft Defender for Endpoint and Defender for Office 365 alerts need no separate connection: once the Microsoft Defender XDR data connector sends them into your Sentinel workspace, OwlSOC investigates them with everything else. If a source you depend on is not on that list, such as AWS GuardDuty or Entra ID, tell us and we will scope it."
        ]
      }
    ],
    "faqs": [
      {
        "q": "How does OwlSOC connect to Microsoft Sentinel?",
        "a": "Over OAuth, through an Entra app registration you create with the read-only Log Analytics Reader or Microsoft Sentinel Reader role on your workspace. OwlSOC reads the SecurityAlert table, plus SigninLogs for context. There are no agents to install and nothing in your traffic path. Most environments are investigating live alerts within roughly 48 hours of access being approved."
      },
      {
        "q": "Does OwlSOC investigate every Sentinel alert or just a sample?",
        "a": "Every alert. Standard deterministic triage scores every alert, and the AI investigation, included in the paid tiers, runs a full investigation on each one: pulling the relevant logs, correlating across sources, resolving entities, mapping MITRE ATT&CK, and returning a hedged verdict, typically in minutes, 24/7."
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
    ],
    "dateModified": "2026-12-08"
  },
  "microsoft-defender": {
    "slug": "microsoft-defender",
    "eyebrow": "Use case",
    "metaTitle": "Automate Microsoft Defender Alert Triage | OwlSOC",
    "metaDescription": "Investigate Microsoft Defender for Endpoint and Office alerts in minutes. OwlSOC pulls them read-only from Sentinel and returns a sourced, hedged verdict.",
    "h1": "Microsoft Defender alert investigation, automated",
    "lede": "OwlSOC investigates every Microsoft Defender for Endpoint and Defender for Office 365 alert and returns an evidence-linked timeline, a MITRE ATT&CK mapping and a plain-language verdict, typically in minutes, 24/7. It reads those alerts from your Microsoft Sentinel workspace with read-only access, so Sentinel is required: if you run Defender without it, OwlSOC cannot take your alerts today. A human on your team approves any containment before it runs.",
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
          "When a Defender alert reaches Sentinel, OwlSOC reads it together with the entities Defender attached to it: accounts, devices, IP addresses, URLs, files, hashes and process command lines. Where your workspace collects Entra ID sign-in logs, it pulls the related sign-ins too. It then resolves the affected entities, maps the activity to MITRE ATT&CK, and builds a timeline where every claim cites its source. You can click from any line of the narrative to the exact alert record in Sentinel behind it.",
          "The output is written in plain language: what happened, why it matters, and how sure we are. No screen of raw JSON to interpret under pressure."
        ],
        "bullets": [
          "Endpoint signals: encoded or obfuscated PowerShell, suspicious Office child processes, credential-access and lateral-movement behaviour",
          "Office signals: phishing and AiTM sign-ins, malicious OAuth consent grants, mailbox and forwarding-rule abuse",
          "Affected-entity resolution across account, device, IP and indicator",
          "MITRE ATT&CK technique mapping for every case",
          "An evidence-linked timeline in which each step cites its source alert record or pivot ID"
        ]
      },
      {
        "h2": "Verdicts you can check, not just trust",
        "paragraphs": [
          "Every case gets standard deterministic triage: a score and a one-line summary on each alert. The AI investigation is a separate step included in the paid tiers, and it adds a calibrated confidence percentage, a root-cause narrative, alternative hypotheses and the verdict.",
          "Verdicts are hedged on purpose. OwlSOC returns likely true positive, likely false positive, or uncertain — needs review. There is no green tick that says confirmed. Ambiguous cases are flagged for review rather than miscalled, and because the timeline is fully sourced, your team can disagree with any conclusion and see exactly why OwlSOC reached it."
        ]
      },
      {
        "h2": "Containment stays under your control",
        "paragraphs": [
          "OwlSOC does not act on your tenant by itself. It investigates and recommends; a human approves. For a suspected phishing-driven compromise it might recommend revoking the session and blocking the indicator. Those actions only execute through a write connector after someone on your team approves the specific action, and only if you have granted the write scope. The API enforces this regardless of what the portal shows.",
          "By default OwlSOC connects read-only. Every recommended and approved action is logged in an action trail; reversible actions can be undone, and the few that cannot are flagged before approval."
        ]
      },
      {
        "h2": "How Defender alerts reach OwlSOC",
        "paragraphs": [
          "Defender alerts reach OwlSOC through your Microsoft Sentinel workspace. Microsoft's Defender XDR data connector in Sentinel sends Defender for Endpoint and Defender for Office 365 alerts into the workspace, and OwlSOC reads them from the SecurityAlert table. On your side that means an Entra ID app registration with a read-only role on the workspace (Log Analytics Reader or Microsoft Sentinel Reader). There are no agents to install and nothing to deploy to your endpoints. OwlSOC reads the security signal it needs to investigate an alert and nothing outside that scope; it does not read mail content or files.",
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
        "a": "Yes, once their alerts are in your Microsoft Sentinel workspace. OwlSOC investigates Microsoft Defender for Endpoint and Defender for Office signals — for example encoded-PowerShell execution and suspicious Office child processes on the endpoint side, and phishing, adversary-in-the-middle sign-ins and malicious OAuth consent grants on the Office side."
      },
      {
        "q": "Will OwlSOC isolate a device or revoke a session automatically?",
        "a": "No. OwlSOC investigates and recommends; a human on your team approves any action. Containment executes through a write connector only after someone approves the specific action, and only if you have granted the write scope. By default the connection is read-only."
      },
      {
        "q": "How does OwlSOC connect to Microsoft Defender?",
        "a": "Through Microsoft Sentinel rather than directly. Microsoft's Defender XDR data connector sends your Defender alerts into the Sentinel workspace, and OwlSOC reads them there using an Entra ID app registration with a read-only role. There are no agents to install. OwlSOC reads only the security signal needed to investigate an alert and nothing outside that scope. Most pilots are investigating live Defender alerts within about 48 hours of the grant being approved."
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
        "label": "OwlSOC evaluation results, including the bar we fail",
        "href": "/evaluation/"
      }
    ],
    "dateModified": "2026-12-08"
  },
  "aws-security-hub": {
    "slug": "aws-security-hub",
    "eyebrow": "Use case",
    "metaTitle": "AWS Security Hub Alert Triage with AI | OwlSOC",
    "metaDescription": "OwlSOC connects read-only to AWS Security Hub, investigates findings, maps MITRE ATT&CK, and returns a hedged verdict plus a human-approved action.",
    "h1": "AI triage and investigation for AWS Security Hub",
    "lede": "OwlSOC connects read-only to AWS Security Hub, investigates each finding, and returns a hedged verdict with a recommended action, typically in minutes, 24/7. A human on your team approves any containment before it runs.",
    "sections": [
      {
        "h2": "What OwlSOC does with an AWS Security Hub finding",
        "paragraphs": [
          "When a finding lands in AWS Security Hub, OwlSOC reads it and works it like an analyst would. It correlates related findings, resolves the affected entities, maps the activity to MITRE ATT&CK, and writes an evidence-linked timeline where every claim cites a source log or pivot ID. You get a plain-language verdict and a recommended action, not a higher-priority queue.",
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
          "For a Security Hub finding, OwlSOC tells you what it thinks happened, how confident it is, and the action it would take. Nothing runs until someone on your team approves it.",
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
          "Also supported: Microsoft Sentinel, including the Microsoft Defender for Endpoint and Defender for Office 365 alerts sent to your Sentinel workspace"
        ]
      },
      {
        "h2": "What you get and how it runs",
        "paragraphs": [
          "Your team can open any line of the timeline and see the exact log or finding behind it, disagree with the verdict, and follow the reasoning in the client portal. OwlSOC can also export case reports, including PDF, to support your own SOC 2, ISO 27001, or GDPR reporting.",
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
    ],
    "dateModified": "2026-12-08"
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
      siteName: 'OwlSOC',
      locale: 'en_GB',
      // Evergreen reference pages, not dated posts — 'website', not 'article'.
      type: 'website',
      images: [{ url: BRAND.ogCard, width: BRAND.ogCardWidth, height: BRAND.ogCardHeight, alt: p.h1 }],
    },
    twitter: { card: 'summary_large_image', title: p.metaTitle, description: p.metaDescription, images: [BRAND.ogCard] },
  }
}
