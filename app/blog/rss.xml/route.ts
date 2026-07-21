import { BLOG_INDEX } from '@/lib/blog-posts'
import { SITE_URL } from '@/lib/site'

export const dynamic = 'force-static'

// A real RSS feed. Newsletters, aggregators and readers still run on RSS, and it
// costs nothing to let someone subscribe rather than remember to come back.
const esc = (s: string) =>
  s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')

export function GET() {
  const items = BLOG_INDEX.map((p) => {
    const url = `${SITE_URL}/blog/${p.slug}/`
    return `    <item>
      <title>${esc(p.h1)}</title>
      <link>${url}</link>
      <guid isPermaLink="true">${url}</guid>
      <description>${esc(p.summary)}</description>
      <category>${esc(p.eyebrow)}</category>
      <pubDate>${new Date(p.datePublished).toUTCString()}</pubDate>
    </item>`
  }).join('\n')

  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>OwlSOC blog</title>
    <link>${SITE_URL}/blog/</link>
    <atom:link href="${SITE_URL}/blog/rss.xml" rel="self" type="application/rss+xml" />
    <description>Honest writing on AI alert triage, out-of-hours coverage and audit evidence, for teams running Microsoft Sentinel, Microsoft Defender or AWS Security Hub.</description>
    <language>en-GB</language>
    <lastBuildDate>${new Date(BLOG_INDEX[0].datePublished).toUTCString()}</lastBuildDate>
${items}
  </channel>
</rss>
`

  return new Response(xml, {
    headers: { 'Content-Type': 'application/rss+xml; charset=utf-8' },
  })
}
