import { ArticlePage } from '@/components/ArticlePage'
import { SEO_PAGES, seoMetadata } from '@/lib/seo-pages'

export const metadata = seoMetadata('oauth-consent-grant-abuse')

export default function Page() {
  return <ArticlePage {...SEO_PAGES['oauth-consent-grant-abuse']} />
}
