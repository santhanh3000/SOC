import { ArticlePage } from '@/components/ArticlePage'
import { SEO_PAGES, seoMetadata } from '@/lib/seo-pages'

export const metadata = seoMetadata('uk-ai-soc')

export default function Page() {
  return <ArticlePage {...SEO_PAGES['uk-ai-soc']} />
}
