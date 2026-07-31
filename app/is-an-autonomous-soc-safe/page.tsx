import { ArticlePage } from '@/components/ArticlePage'
import { SEO_PAGES, seoMetadata } from '@/lib/seo-pages'

export const metadata = seoMetadata('is-an-autonomous-soc-safe')

export default function Page() {
  return <ArticlePage {...SEO_PAGES['is-an-autonomous-soc-safe']} />
}
