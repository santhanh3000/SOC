import type { MetadataRoute } from 'next'
import { SITE_URL } from '@/lib/site'

export const dynamic = 'force-static'

// AI crawlers are explicitly allowed. Two separate jobs are at stake and we want
// both: the *search* bots (OAI-SearchBot, PerplexityBot, Claude-SearchBot) are how
// OwlSOC can be cited in an AI answer at all, and the *training* bots (GPTBot,
// ClaudeBot, CCBot, Google-Extended) are how a model comes to know OwlSOC exists
// without having to look it up. A brand-new company has no content to protect and
// everything to gain from being read, so this list is an allowlist, not a block
// list. It duplicates the "*" rule below on purpose: it documents the intent so a
// future well-meaning edit doesn't quietly make us invisible.
const AI_AND_SEARCH_BOTS = [
  'Googlebot',
  'Google-Extended', // Gemini grounding/training. Does not affect Search or AI Overviews.
  'Bingbot',
  'GPTBot', // OpenAI training
  'OAI-SearchBot', // OpenAI — required to appear in ChatGPT search
  'ChatGPT-User', // user-triggered fetch
  'ClaudeBot', // Anthropic training
  'Claude-SearchBot',
  'Claude-User',
  'PerplexityBot', // indexing for citation
  'Perplexity-User',
  'CCBot', // Common Crawl — feeds many training corpora
  'Applebot',
  'Applebot-Extended',
  'meta-externalagent',
]

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      { userAgent: '*', allow: '/' },
      ...AI_AND_SEARCH_BOTS.map((userAgent) => ({ userAgent, allow: '/' })),
    ],
    sitemap: `${SITE_URL}/sitemap.xml`,
  }
}
