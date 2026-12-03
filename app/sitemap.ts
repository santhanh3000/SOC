import type { MetadataRoute } from 'next'
import { SITE_URL } from '@/lib/site'
import { SEO_SLUGS } from '@/lib/seo-pages'
import { BLOG_POSTS, BLOG_SLUGS } from '@/lib/blog-posts'

export const dynamic = 'force-static'

// Stable date for the non-blog pages' last meaningful content change. Bing (which
// grounds ChatGPT) uses lastmod for crawl scheduling. Keep this a hardcoded
// constant, NOT new Date(): a build-time "now" shifts every deploy even when
// nothing changed, which trains crawlers to ignore the field. Bump it only when
// the homepage / SEO pages / legal copy actually change.
const CONTENT_UPDATED = '2026-12-03'
// Legal copy has its own date: it did not change when the marketing copy did.
const LEGAL_UPDATED = '2026-07-31'

export default function sitemap(): MetadataRoute.Sitemap {
  const content: MetadataRoute.Sitemap = SEO_SLUGS.map((slug) => ({
    url: `${SITE_URL}/${slug}/`,
    lastModified: CONTENT_UPDATED,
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
    { url: `${SITE_URL}/`, lastModified: CONTENT_UPDATED, changeFrequency: 'monthly', priority: 1 },
    ...content,
    { url: `${SITE_URL}/blog/`, lastModified: CONTENT_UPDATED, changeFrequency: 'weekly', priority: 0.7 },
    ...blog,
    { url: `${SITE_URL}/privacy/`, lastModified: LEGAL_UPDATED, changeFrequency: 'yearly', priority: 0.3 },
    { url: `${SITE_URL}/terms/`, lastModified: LEGAL_UPDATED, changeFrequency: 'yearly', priority: 0.3 },
  ]
}
