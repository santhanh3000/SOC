import type { Metadata } from 'next'
import { Nav } from '@/components/Nav'
import { Footer } from '@/components/Footer'
import { SEO_PAGES } from '@/lib/seo-pages'
import { SITE_URL, BRAND } from '@/lib/site'
import { jsonLd } from '@/lib/schema'

// Hub for the alert runbooks. These are the practitioner pages (queries, benign
// causes, decision path), so they get their own index and a place in the footer
// instead of relying on "related" links at the bottom of other pages.
// Order = the order they are listed on the page. Add a slug here when a new
// runbook is added to SEO_PAGES.
const RUNBOOKS: { slug: string; source: string }[] = [
  { slug: 'impossible-travel-alert', source: 'Entra ID · Sentinel' },
  { slug: 'investigate-aitm-token-theft', source: 'Entra ID · Defender' },
  { slug: 'oauth-consent-grant-abuse', source: 'Entra ID · Microsoft 365' },
  { slug: 'encoded-powershell-alert', source: 'Defender for Endpoint' },
]

const TITLE = 'Alert Triage Runbooks for Sentinel & Defender | OwlSOC'
const DESCRIPTION =
  'Triage runbooks for common Microsoft Sentinel and Defender alerts: the KQL to run, the benign causes to rule out first, and the evidence that should change your mind.'

export const metadata: Metadata = {
  title: TITLE,
  description: DESCRIPTION,
  alternates: { canonical: '/alert-playbooks/' },
  openGraph: {
    title: TITLE,
    description: DESCRIPTION,
    url: '/alert-playbooks/',
    siteName: 'OwlSOC',
    type: 'website',
    locale: 'en_GB',
    images: [{ url: BRAND.ogCard, width: BRAND.ogCardWidth, height: BRAND.ogCardHeight, alt: 'OwlSOC' }],
  },
  twitter: { card: 'summary_large_image', title: TITLE, description: DESCRIPTION, images: [BRAND.ogCard] },
}

export default function AlertPlaybooks() {
  const items = RUNBOOKS.map((r) => ({ ...r, page: SEO_PAGES[r.slug] }))

  const collection = {
    '@context': 'https://schema.org',
    '@type': 'CollectionPage',
    '@id': `${SITE_URL}/alert-playbooks/#collection`,
    url: `${SITE_URL}/alert-playbooks/`,
    name: 'Alert triage runbooks',
    description: DESCRIPTION,
    isPartOf: { '@id': `${SITE_URL}/#website` },
    publisher: { '@id': `${SITE_URL}/#organization` },
    inLanguage: 'en-GB',
    mainEntity: {
      '@type': 'ItemList',
      itemListElement: items.map((i, idx) => ({
        '@type': 'ListItem',
        position: idx + 1,
        name: i.page.h1,
        url: `${SITE_URL}/${i.slug}/`,
      })),
    },
  }

  const breadcrumb = {
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    itemListElement: [
      { '@type': 'ListItem', position: 1, name: 'Home', item: `${SITE_URL}/` },
      { '@type': 'ListItem', position: 2, name: 'Alert runbooks', item: `${SITE_URL}/alert-playbooks/` },
    ],
  }

  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLd(collection) }} />
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLd(breadcrumb) }} />
      <Nav />
      <main id="main" tabIndex={-1} className="pt-32 pb-24 focus:outline-none">
        <div className="container-narrow">
          <nav aria-label="Breadcrumb" className="mb-6 font-mono text-[11px] uppercase tracking-widest-sm text-bone-muted">
            <a href="/" className="hover:text-bone-soft">Home</a>
            <span className="mx-2 text-ink-divider">/</span>
            <span className="text-bone-soft">Alert runbooks</span>
          </nav>

          <h1 className="h-display text-[40px] sm:text-[56px] text-bone leading-[1.02] text-balance">
            Alert triage runbooks
          </h1>
          <p className="mt-6 text-bone-soft text-[18px] leading-relaxed text-pretty max-w-[64ch]">
            Working notes for the alerts that take up the most analyst time in Microsoft Sentinel
            and Defender. Each runbook gives the queries to run, the benign causes to rule out
            first, and the evidence that should change your mind. They are written for whoever is
            holding the queue, whether or not you use OwlSOC.
          </p>

          <ul className="mt-14 space-y-4">
            {items.map((i) => (
              <li key={i.slug}>
                <a
                  href={`/${i.slug}/`}
                  className="block panel p-6 sm:p-7 hover:border-amber-line transition-colors group"
                >
                  <div className="font-mono text-[10.5px] uppercase tracking-widest-sm text-amber-iris/90">
                    {i.source}
                  </div>
                  <h2 className="mt-3 font-display text-bone text-[24px] sm:text-[28px] leading-tight text-balance group-hover:text-amber-iris transition-colors">
                    {i.page.h1}
                  </h2>
                  <p className="mt-3 text-bone-soft text-[15px] leading-relaxed text-pretty max-w-[68ch]">
                    {i.page.metaDescription}
                  </p>
                  <span className="mt-4 inline-flex items-center gap-2 font-mono text-[11px] uppercase tracking-widest-sm text-bone-muted group-hover:text-amber-iris transition-colors">
                    Open runbook <span aria-hidden="true">→</span>
                  </span>
                </a>
              </li>
            ))}
          </ul>

          <p className="mt-12 text-bone-muted text-[14px] leading-relaxed text-pretty max-w-[64ch]">
            Query examples use synthetic values. Check table and column names against your own
            workspace before relying on them, since Microsoft changes schemas over time.
          </p>
        </div>
      </main>
      <Footer />
    </>
  )
}
