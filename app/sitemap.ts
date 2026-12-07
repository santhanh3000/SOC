import type { MetadataRoute } from 'next'
import { SITE_URL } from '@/lib/site'
import { SEO_PAGES, SEO_SLUGS } from '@/lib/seo-pages'
import { BLOG_POSTS, BLOG_SLUGS } from '@/lib/blog-posts'

export const dynamic = 'force-static'

// lastmod must be TRUE per page. Each SEO page carries its own `updated` date
// (the day its facts were last reviewed) in lib/seo-pages.ts, and that is what
// we emit. Bing — which grounds ChatGPT — schedules crawls from lastmod, so a
// wrong date is worse than none: the first version of this file stamped every
// page with one constant, which told crawlers that pages first published in
// December were already months stale. Never use new Date() here either; a
// build-time "now" changes on every deploy and teaches crawlers to ignore it.
//
// The pages with no per-page date each get their own honest constant. Bump one
// only when that page actually changes.
const HOME_UPDATED = '2026-12-07'
const BLOG_INDEX_UPDATED = '2026-12-07'
const LEGAL_UPDATED = '2026-06-18'

export default function sitemap(): MetadataRoute.Sitemap {
  const content: MetadataRoute.Sitemap = SEO_SLUGS.map((slug) => ({
    url: `${SITE_URL}/${slug}/`,
    lastModified: SEO_PAGES[slug].updated ?? HOME_UPDATED,
    changeFrequency: 'monthly',
    priority: 0.8,
  }))
  const blog: MetadataRoute.Sitemap = BLOG_SLUGS.map((slug) => ({
    url: `${SITE_URL}/blog/${slug}/`,
    lastModified: BLOG_POSTS[slug].dateModified ?? BLOG_POSTS[slug].datePublished,
    changeFrequency: 'monthly',
    priority: 0.7,
  }))
  return [
    { url: `${SITE_URL}/`, lastModified: HOME_UPDATED, changeFrequency: 'monthly', priority: 1 },
    ...content,
    { url: `${SITE_URL}/alert-playbooks/`, lastModified: HOME_UPDATED, changeFrequency: 'monthly', priority: 0.8 },
    { url: `${SITE_URL}/blog/`, lastModified: BLOG_INDEX_UPDATED, changeFrequency: 'weekly', priority: 0.7 },
    ...blog,
    { url: `${SITE_URL}/privacy/`, lastModified: LEGAL_UPDATED, changeFrequency: 'yearly', priority: 0.3 },
    { url: `${SITE_URL}/terms/`, lastModified: LEGAL_UPDATED, changeFrequency: 'yearly', priority: 0.3 },
  ]
}
