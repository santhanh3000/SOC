import { ArticlePage } from '@/components/ArticlePage'
import { SEO_PAGES, seoMetadata } from '@/lib/seo-pages'

export const metadata = seoMetadata('encoded-powershell-alert')

export default function Page() {
  return <ArticlePage {...SEO_PAGES['encoded-powershell-alert']} />
}
