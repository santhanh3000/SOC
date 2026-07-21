import type { Metadata } from 'next'
import { Nav } from '@/components/Nav'
import { Footer } from '@/components/Footer'
import { BLOG_INDEX } from '@/lib/blog-posts'
import { SITE_URL, BRAND } from '@/lib/site'
import { jsonLd } from '@/lib/schema'

const TITLE = 'OwlSOC blog — honest writing on AI alert triage'
const DESCRIPTION =
  'Practical, honest writing on AI alert triage, out-of-hours coverage and audit evidence, for teams running Microsoft Sentinel, Defender or AWS Security Hub.'

export const metadata: Metadata = {
  title: TITLE,
  description: DESCRIPTION,
  alternates: {
    canonical: '/blog/',
    types: { 'application/rss+xml': [{ url: '/blog/rss.xml', title: 'OwlSOC blog' }] },
  },
  openGraph: {
    title: TITLE,
    description: DESCRIPTION,
    url: '/blog/',
    siteName: 'OwlSOC',
    type: 'website',
    locale: 'en_GB',
    images: [{ url: BRAND.ogCard, width: BRAND.ogCardWidth, height: BRAND.ogCardHeight, alt: 'OwlSOC' }],
  },
  twitter: { card: 'summary_large_image', title: TITLE, description: DESCRIPTION, images: [BRAND.ogCard] },
}

export default function BlogIndex() {
  const blogJson = {
    '@context': 'https://schema.org',
    '@type': 'Blog',
    '@id': `${SITE_URL}/blog/#blog`,
    url: `${SITE_URL}/blog/`,
    name: 'OwlSOC blog',
    description: DESCRIPTION,
    publisher: { '@id': `${SITE_URL}/#organization` },
    inLanguage: 'en-GB',
    blogPost: BLOG_INDEX.map((p) => ({
      '@type': 'BlogPosting',
      headline: p.h1,
      description: p.summary,
      url: `${SITE_URL}/blog/${p.slug}/`,
      datePublished: p.datePublished,
      author: { '@id': `${SITE_URL}/#organization` },
    })),
  }

  const breadcrumb = {
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    itemListElement: [
      { '@type': 'ListItem', position: 1, name: 'Home', item: `${SITE_URL}/` },
      { '@type': 'ListItem', position: 2, name: 'Blog', item: `${SITE_URL}/blog/` },
    ],
  }

  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLd(blogJson) }} />
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLd(breadcrumb) }} />
      <Nav />
      <main id="main" tabIndex={-1} className="pt-32 pb-24 focus:outline-none">
        <div className="container-narrow">
          <nav aria-label="Breadcrumb" className="mb-6 font-mono text-[11px] uppercase tracking-widest-sm text-bone-muted">
            <a href="/" className="hover:text-bone-soft">Home</a>
            <span className="mx-2 text-ink-divider">/</span>
            <span className="text-bone-soft">Blog</span>
          </nav>

          <h1 className="h-display text-[40px] sm:text-[56px] text-bone leading-[1.02] text-balance">
            Writing worth your time.{' '}
            <span className="text-bone-muted italic font-display">Including the awkward bits.</span>
          </h1>
          <p className="mt-6 text-bone-soft text-[18px] leading-relaxed text-pretty max-w-[64ch]">
            Practical notes on alert triage, out-of-hours coverage and audit evidence, written for
            teams already running Microsoft Sentinel, Microsoft Defender or AWS Security Hub. We
            write what we can defend, including where the tooling, ours included, falls short.
          </p>

          <ul className="mt-14 space-y-4">
            {BLOG_INDEX.map((p) => (
              <li key={p.slug}>
                <a
                  href={`/blog/${p.slug}/`}
                  className="block panel p-6 sm:p-7 hover:border-amber-line transition-colors group"
                >
                  <div className="flex flex-wrap items-center gap-3 font-mono text-[10.5px] uppercase tracking-widest-sm text-bone-faint">
                    <span className="text-amber-iris/90">{p.eyebrow}</span>
                    <span className="text-ink-divider">·</span>
                    <time dateTime={p.datePublished}>
                      {new Date(p.datePublished).toLocaleDateString('en-GB', {
                        day: 'numeric',
                        month: 'long',
                        year: 'numeric',
                      })}
                    </time>
                  </div>
                  <h2 className="mt-3 font-display text-bone text-[24px] sm:text-[28px] leading-tight text-balance group-hover:text-amber-iris transition-colors">
                    {p.h1}
                  </h2>
                  <p className="mt-3 text-bone-soft text-[15px] leading-relaxed text-pretty max-w-[68ch]">
                    {p.summary}
                  </p>
                  <span className="mt-4 inline-flex items-center gap-2 font-mono text-[11px] uppercase tracking-widest-sm text-bone-muted group-hover:text-amber-iris transition-colors">
                    Read <span aria-hidden="true">→</span>
                  </span>
                </a>
              </li>
            ))}
          </ul>
        </div>
      </main>
      <Footer />
    </>
  )
}
