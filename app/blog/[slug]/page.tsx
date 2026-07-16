import { ArticlePage } from '@/components/ArticlePage'
import { BLOG_POSTS, BLOG_SLUGS, blogMetadata } from '@/lib/blog-posts'

export function generateStaticParams() {
  return BLOG_SLUGS.map((slug) => ({ slug }))
}

export function generateMetadata({ params }: { params: { slug: string } }) {
  return blogMetadata(params.slug)
}

export default function Page({ params }: { params: { slug: string } }) {
  return <ArticlePage {...BLOG_POSTS[params.slug]} />
}
