import type { MetadataRoute } from 'next'
import { SITE_URL } from '@/lib/site'
import { SEO_PAGES, SEO_SLUGS } from '@/lib/seo-pages'
import { BLOG_POSTS, BLOG_SLUGS } from '@/lib/blog-posts'

export const dynamic = 'force-static'

// lastmod must be TRUE per page. Bing (which grounds ChatGPT) uses it for crawl
// scheduling, so a wrong date is worse than none. Keep every date hardcoded,
// NOT new Date(): a build-time "now" changes on every deploy and teaches
// crawlers to ignore the field. Bump a date only when that page's copy changes.
// Content pages carry their own dateModified in lib/seo-pages.ts; blog posts
// carry theirs in lib/blog-posts.ts.
const HOME_UPDATED = '2026-12-08'
// The runbook hub page was first published on this date.
const RUNBOOK_HUB_UPDATED = '2026-12-08'
// Fallback for content pages without their own dateModified, and the blog index.
// The blog index last changed when two posts were merged into evergreen pages.
const CONTENT_UPDATED = '2026-12-08'
// Legal copy last changed when the placeholder legal pages were replaced.
const LEGAL_UPDATED = '2026-06-18'

export default function sitemap(): MetadataRoute.Sitemap {
  const content: MetadataRoute.Sitemap = SEO_SLUGS.map((slug) => ({
    url: `${SITE_URL}/${slug}/`,
    lastModified: SEO_PAGES[slug].dateModified ?? CONTENT_UPDATED,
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
    { url: `${SITE_URL}/alert-playbooks/`, lastModified: RUNBOOK_HUB_UPDATED, changeFrequency: 'monthly', priority: 0.8 },
    { url: `${SITE_URL}/blog/`, lastModified: CONTENT_UPDATED, changeFrequency: 'weekly', priority: 0.7 },
    ...blog,
    { url: `${SITE_URL}/privacy/`, lastModified: LEGAL_UPDATED, changeFrequency: 'yearly', priority: 0.3 },
    { url: `${SITE_URL}/terms/`, lastModified: LEGAL_UPDATED, changeFrequency: 'yearly', priority: 0.3 },
  ]
}
