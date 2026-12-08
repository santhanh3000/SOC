'use client'

import { motion } from 'framer-motion'
import { Section } from './ui/Section'

const STEPS = [
  {
    n: '01',
    title: 'Connect',
    headline: 'Read-only, in minutes.',
    body:
      'Grant read-only access to Microsoft Sentinel or AWS Security Hub. Microsoft Defender alerts are read from Sentinel: you need a Sentinel workspace with the Defender XDR data connector turned on. OwlSOC reads through the vendor APIs, so there are no agents on your endpoints and nothing in your traffic path.',
    detail: ['Sentinel (incl. Defender) · AWS', 'Read-only by default', '~30 min onboarding'],
    icon: PlugIcon,
  },
  {
    n: '02',
    title: 'Investigate',
    headline: 'Triaged, then investigated.',
    body:
      "The moment an alert fires, deterministic triage scores it. With AI investigation on, OwlSOC's AI works the case the way a human analyst would: it pulls the relevant logs, correlates the signals across sources, and resolves the entities. That typically takes minutes, at any hour.",
    detail: ['Triggered on every alert', 'Cross-source correlation', 'Baseline-deviation signals'],
    icon: EyeIcon,
  },
  {
    n: '03',
    title: 'Report',
    headline: 'Analyst-grade. Evidence-linked.',
    body:
      'You get a plain-language verdict, a chronological timeline, MITRE ATT&CK mapping, the affected entities, and a recommended next action. Each claim is tied back to the source log.',
    detail: ['Plain-language verdict', 'MITRE ATT&CK mapped', 'Every claim linked to evidence'],
    icon: DocumentIcon,
  },
  {
    n: '04',
    title: 'Approve',
    headline: 'You stay in control.',
    body:
      "A human approves or rejects every containment action. Execution runs through a write connector, limited to the scopes you've granted, and every action lands in a full audit trail. Reversible actions undo in one click; the few that can't be undone are flagged before you approve.",
    detail: ['Human-in-the-loop', 'Write-grant gated', 'Undo on reversible actions'],
    icon: ShieldIcon,
  },
]

export function HowItWorks() {
  return (
    <Section
      id="how"
      eyebrow="How it works"
      title={
        <>
          Plugged into the tools you already run.{' '}
          <span className="text-bone-muted italic font-display">Live in days, not quarters.</span>
        </>
      }
      intro="OwlSOC reads from the security stack you already have and gives your team the investigation depth of a 24/7 SOC, without the headcount. Four steps, starting with a read-only OAuth grant."
    >
      <div className="grid lg:grid-cols-4 gap-4 relative">
        {/* Connector line on desktop */}
        <div className="hidden lg:block absolute top-[88px] left-[12.5%] right-[12.5%] h-px bg-gradient-to-r from-transparent via-amber-line to-transparent" />

        {STEPS.map((s, i) => {
          const Icon = s.icon
          return (
            <motion.div
              key={s.n}
              initial={{ opacity: 0, y: 24 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, margin: '-60px' }}
              transition={{ duration: 0.6, delay: i * 0.1, ease: 'easeOut' }}
              className="relative panel-elevated p-6 sm:p-7 group hover:border-amber-line transition-all duration-500"
            >
              <div className="flex items-center justify-between mb-6">
                <div className="relative flex items-center justify-center h-14 w-14 rounded-full bg-ink-deep border border-ink-border group-hover:border-amber-line transition-colors">
                  <Icon />
                  <span className="absolute -top-1 -right-1 h-5 w-5 rounded-full bg-amber-iris text-ink-deep text-[10px] font-mono font-semibold flex items-center justify-center">
                    {s.n.slice(1)}
                  </span>
                </div>
                <span className="font-mono text-[10px] uppercase tracking-widest-sm text-bone-faint">
                  Step
                </span>
              </div>

              <h3 className="font-display text-bone text-2xl leading-tight">
                {s.title}
              </h3>
              <p className="mt-1 font-display italic text-amber-iris text-lg">
                {s.headline}
              </p>

              <p className="mt-4 text-bone-soft text-[14.5px] leading-relaxed text-pretty">
                {s.body}
              </p>

              <ul className="mt-6 pt-5 border-t border-ink-border space-y-2">
                {s.detail.map((d) => (
                  <li
                    key={d}
                    className="flex items-start gap-2 font-mono text-[11.5px] text-bone-muted"
                  >
                    <span className="mt-1 h-1 w-1 rounded-full bg-teal-pupil" />
                    <span>{d}</span>
                  </li>
                ))}
              </ul>
            </motion.div>
          )
        })}
      </div>

      <div className="mt-12 flex items-center justify-center gap-3 text-[12.5px] text-bone-muted">
        <span className="font-mono uppercase tracking-widest-sm">Typical pilot timeline</span>
        <span className="text-ink-divider">·</span>
        <span>kickoff Monday, first investigations Tuesday, end-of-week summary report</span>
      </div>

      <p className="mt-4 text-center text-[13px] text-bone-muted text-pretty">
        How it works with your stack:{' '}
        <a href="/microsoft-sentinel/" className="link-underline text-bone-soft hover:text-amber-iris">Microsoft Sentinel</a>
        {' · '}
        <a href="/microsoft-defender/" className="link-underline text-bone-soft hover:text-amber-iris">Microsoft Defender</a>
        {' · '}
        <a href="/aws-security-hub/" className="link-underline text-bone-soft hover:text-amber-iris">AWS Security Hub</a>
      </p>
    </Section>
  )
}

function PlugIcon() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true" className="text-amber-iris">
      <path
        d="M9 2v6M15 2v6M6 8h12v4a6 6 0 0 1-12 0V8zM12 18v4"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinecap="round"
      />
    </svg>
  )
}

function EyeIcon() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true" className="text-amber-iris">
      <path
        d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"
        stroke="currentColor"
        strokeWidth="1.4"
      />
      <circle cx="12" cy="12" r="3" stroke="currentColor" strokeWidth="1.4" />
      <circle cx="12" cy="12" r="1.2" fill="#2EA59F" />
    </svg>
  )
}

function DocumentIcon() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true" className="text-amber-iris">
      <path
        d="M6 3h9l5 5v13a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1z"
        stroke="currentColor"
        strokeWidth="1.4"
      />
      <path d="M14 3v6h6" stroke="currentColor" strokeWidth="1.4" />
      <path d="M9 14h7M9 17h5" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
    </svg>
  )
}

function ShieldIcon() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true" className="text-amber-iris">
      <path
        d="M12 2l8 3v7c0 4.5-3.5 8.5-8 10-4.5-1.5-8-5.5-8-10V5l8-3z"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinejoin="round"
      />
      <path d="M9 12l2 2 4-4" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}
