// JSON-LD structured data. Everything here must stay TRUE and in parity with
// the visible page content (Google requires FAQPage parity; honesty requires
// the rest). No ratings, no reviews, no fabricated profiles.
//
// NOTE on sameAs: holds only VERIFIED-LIVE profiles that link back to
// owlsoc.com. LinkedIn is wired; add Crunchbase / a GitHub org as they go
// live. sameAs is how search and AI systems disambiguate the entity — which
// matters here because "OwlSOC" is one letter from several established
// security brands. Never add a placeholder or unverified URL: a dead sameAs
// is worse than an empty one.

import { SITE_URL, CONTACT_EMAIL } from './site'
import { FAQS } from './faq-data'

const ORG_ID = `${SITE_URL}/#organization`

export const ORGANIZATION_JSONLD = {
  '@context': 'https://schema.org',
  '@type': 'Organization',
  '@id': ORG_ID,
  name: 'OwlSOC',
  // Brand disambiguation. "OwlSOC" is one letter from several established
  // cybersecurity brands ("OwlSec"), so search engines treat it as a typo until
  // the entity is corroborated. alternateName + disambiguatingDescription spell
  // out that SOC = Security Operations Center and is deliberate, not a misspelling.
  // The decisive signal is still sameAs — add real profile URLs the day they exist.
  alternateName: 'Owl SOC',
  disambiguatingDescription:
    'OwlSOC is a UK-based AI SOC service for Microsoft Sentinel and AWS Security Hub. The name joins "owl" and SOC (Security Operations Centre). It is written as one word with SOC in capitals.',
  // Topics the entity is known for. Ties the brand to the category queries it should win
  // ("AI SOC for Sentinel") rather than leaving the name to be read in isolation.
  knowsAbout: [
    'Microsoft Sentinel',
    'Microsoft Defender for Endpoint',
    'AWS Security Hub',
    'AI SOC',
    'Security Operations Center',
    'MITRE ATT&CK',
  ],
  url: `${SITE_URL}/`,
  logo: `${SITE_URL}/icon-512.png`,
  email: CONTACT_EMAIL,
  description:
    'OwlSOC (owl plus SOC, for Security Operations Centre) is a UK-based AI SOC. It investigates alerts from Microsoft Sentinel and AWS Security Hub, and the Microsoft Defender alerts that Sentinel collects.',
  // Country + contact only. Deliberately NO legalName / foundingDate / founder:
  // those assert registration/entity facts (and name a person) we are not making
  // pre-launch. addressCountry GB is the same "UK-based" fact stated site-wide.
  // Matches the founding year published on the LinkedIn profile below. Keeping
  // these consistent across sources is what lets search engines resolve the
  // entity. NOT a registration/legal-entity claim: no legalName, no company number.
  foundingDate: '2026',
  address: {
    '@type': 'PostalAddress',
    addressCountry: 'GB',
  },
  contactPoint: {
    '@type': 'ContactPoint',
    contactType: 'sales',
    email: CONTACT_EMAIL,
    areaServed: ['GB', 'EU'],
    availableLanguage: ['en-GB'],
  },
  // Verified live and pointing back to owlsoc.com. This two-way link is the
  // signal that separates OwlSOC from similarly-named security brands.
  // Append Crunchbase / GitHub org here as those profiles go live.
  sameAs: ['https://www.linkedin.com/company/owlsoc'],
}

// WebSite node — ties the pages to the Organization and helps search/AI engines
// resolve the site as a single entity. No SearchAction: the site has no search.
export const WEBSITE_JSONLD = {
  '@context': 'https://schema.org',
  '@type': 'WebSite',
  '@id': `${SITE_URL}/#website`,
  url: `${SITE_URL}/`,
  name: 'OwlSOC',
  alternateName: 'Owl SOC',
  description:
    'OwlSOC (owl plus SOC, for Security Operations Centre) is a UK-based AI SOC. It investigates alerts from Microsoft Sentinel and AWS Security Hub, and the Microsoft Defender alerts that Sentinel collects.',
  publisher: { '@id': ORG_ID },
  inLanguage: 'en-GB',
}

export const SERVICE_JSONLD = {
  '@context': 'https://schema.org',
  '@type': 'Service',
  '@id': `${SITE_URL}/#service`,
  name: 'OwlSOC',
  serviceType: 'Security Operations Center as a Service (AI-powered alert investigation)',
  url: `${SITE_URL}/`,
  provider: { '@id': ORG_ID },
  description:
    'OwlSOC investigates security alerts from Microsoft Sentinel and AWS Security Hub, including Microsoft Defender alerts forwarded to Sentinel. It builds an evidence-linked timeline, maps the attack to MITRE ATT&CK, and returns a plain-language verdict with a recommended action, typically in minutes, 24/7. A human approves every action before it runs. Connects read-only; no agents to install. Starts with a £495 30-day refundable pilot.',
  audience: {
    '@type': 'BusinessAudience',
    audienceType:
      'Security and IT teams running Microsoft Sentinel or AWS Security Hub, including teams whose Microsoft Defender alerts flow into Sentinel',
  },
  areaServed: ['GB', 'EU'],
  offers: [
    {
      '@type': 'Offer',
      name: 'Standalone',
      price: '495',
      priceCurrency: 'GBP',
      priceSpecification: {
        '@type': 'UnitPriceSpecification',
        price: '495',
        priceCurrency: 'GBP',
        unitText: 'per monitored environment per month',
      },
      description:
        'Per monitored environment, per month. AI investigation on every alert, evidence-linked timelines, MITRE ATT&CK mapping, read-only client portal. 30-day refundable pilot.',
      url: `${SITE_URL}/#pricing`,
    },
    {
      '@type': 'Offer',
      name: 'Core',
      price: '1495',
      priceCurrency: 'GBP',
      priceSpecification: {
        '@type': 'UnitPriceSpecification',
        price: '1495',
        priceCurrency: 'GBP',
        unitText: 'per monitored environment per month',
      },
      description:
        'Per monitored environment, per month. Everything in Standalone plus multi-environment support, per-environment baseline-deviation signals, recommended actions with human approval, full audit trail and undo on every reversible action, and priority email support.',
      url: `${SITE_URL}/#pricing`,
    },
    {
      '@type': 'Offer',
      name: 'Compliance',
      price: '2995',
      priceCurrency: 'GBP',
      priceSpecification: {
        '@type': 'UnitPriceSpecification',
        price: '2995',
        priceCurrency: 'GBP',
        unitText: 'per monitored environment per month',
      },
      description:
        'Per monitored environment, per month. Everything in Core plus exportable case reports (incl. PDF) to support your SOC 2 / ISO 27001 / GDPR evidence, tenant-scoped audit log export (CSV / JSON), a monthly executive review compiled from your cases, and direct founder access.',
      url: `${SITE_URL}/#pricing`,
    },
  ],
}

// The product entity. Search and AI answer engines key on SoftwareApplication
// (not Service) for "what is OwlSOC / what does it cost / what category is it".
// Pricing reuses SERVICE_JSONLD.offers so the two nodes can never diverge.
// NO aggregateRating / review: OwlSOC is pre-customer and has none.
export const SOFTWAREAPPLICATION_JSONLD = {
  '@context': 'https://schema.org',
  '@type': 'SoftwareApplication',
  '@id': `${SITE_URL}/#software`,
  name: 'OwlSOC',
  applicationCategory: 'SecurityApplication',
  applicationSubCategory: 'AI SOC / alert triage and investigation',
  operatingSystem: 'Web-based (SaaS); read-only cloud integration, no agents to install',
  url: `${SITE_URL}/`,
  publisher: { '@id': ORG_ID },
  provider: { '@id': ORG_ID },
  isPartOf: { '@id': `${SITE_URL}/#website` },
  inLanguage: 'en-GB',
  description:
    'OwlSOC investigates every alert from Microsoft Sentinel and AWS Security Hub, including Microsoft Defender for Endpoint and Defender for Office 365 alerts that reach Sentinel through the Microsoft Defender XDR data connector. It connects read-only, builds an evidence-linked timeline, maps activity to MITRE ATT&CK, and returns a hedged verdict — likely true positive, likely false positive, or uncertain and needs review — with a recommended action. Containment is human-approved, not autonomous. Notifications are by email.',
  featureList: [
    'Read-only investigation of Microsoft Sentinel alerts (SecurityAlert table)',
    'Read-only investigation of Microsoft Defender for Endpoint and Defender for Office 365 alerts via Microsoft Sentinel (requires the Microsoft Defender XDR data connector in Sentinel)',
    'Read-only investigation of AWS Security Hub findings',
    'Evidence-linked timeline for every alert',
    'MITRE ATT&CK technique mapping',
    'Hedged verdict with a recommended, human-approved action',
    'Email notifications',
    'Exportable case reports to support SOC 2 / ISO 27001 / GDPR evidence',
  ],
  offers: SERVICE_JSONLD.offers.map((o) => ({
    '@type': 'Offer',
    name: o.name,
    price: o.price,
    priceCurrency: o.priceCurrency,
    priceSpecification: o.priceSpecification,
    url: o.url,
    availability: 'https://schema.org/InStock',
  })),
}

export const FAQPAGE_JSONLD = {
  '@context': 'https://schema.org',
  '@type': 'FAQPage',
  mainEntity: FAQS.map((f) => ({
    '@type': 'Question',
    name: f.q,
    acceptedAnswer: { '@type': 'Answer', text: f.a },
  })),
}

export const VIDEO_JSONLD = {
  '@context': 'https://schema.org',
  '@type': 'VideoObject',
  name: 'OwlSOC product tour',
  description:
    'A one-minute tour recorded in the OwlSOC product: an alert is correlated into an evidence-linked timeline with a plain-language verdict and MITRE ATT&CK mapping, and a human approves the containment action.',
  thumbnailUrl: [`${SITE_URL}/owlsoc-tour-poster.jpg`],
  uploadDate: '2026-06-28',
  duration: 'PT58S',
  contentUrl: `${SITE_URL}/owlsoc-tour.mp4`,
  publisher: { '@id': ORG_ID },
}

export function jsonLd(data: object): string {
  // < escaping prevents </script> breakout if any value ever contains it.
  return JSON.stringify(data).replace(/</g, '\\u003c')
}
