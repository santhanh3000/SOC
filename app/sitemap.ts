import type { MetadataRoute } from 'next'
import { SITE_URL } from '@/lib/site'
import { SEO_SLUGS } from '@/lib/seo-pages'
import { BLOG_POSTS, BLOG_SLUGS } from '@/lib/blog-posts'

export const dynamic = 'force-static'

export default function sitemap(): MetadataRoute.Sitemap {
  const content: MetadataRoute.Sitemap = SEO_SLUGS.map((slug) => ({
    url: `${SITE_URL}/${slug}/`,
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
    { url: `${SITE_URL}/`, changeFrequency: 'monthly', priority: 1 },
    ...content,
    { url: `${SITE_URL}/blog/`, changeFrequency: 'weekly', priority: 0.7 },
    ...blog,
    { url: `${SITE_URL}/privacy/`, changeFrequency: 'yearly', priority: 0.3 },
    { url: `${SITE_URL}/terms/`, changeFrequency: 'yearly', priority: 0.3 },
  ]
}
