// Submit every URL in the built sitemap to IndexNow (Bing, Yandex, Seznam, Naver).
// Bing's index also feeds ChatGPT search and Copilot, so this is the fastest way to
// get new or changed pages recrawled there. Google does not use IndexNow; use
// Search Console for Google.
//
// Usage, after deploying:  npm run build && npm run indexnow
// The key is public by design: IndexNow verifies ownership by fetching
// https://www.owlsoc.com/<key>.txt, which is served from public/.

import { readFileSync } from 'node:fs'

const HOST = 'www.owlsoc.com'
const KEY = '31794cd8e2850d396514bbd3cea38dce'

const sitemap = readFileSync(new URL('../out/sitemap.xml', import.meta.url), 'utf8')
const urlList = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1])
if (urlList.length === 0) {
  console.error('No URLs found in out/sitemap.xml. Run "npm run build" first.')
  process.exit(1)
}

const res = await fetch('https://api.indexnow.org/indexnow', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json; charset=utf-8' },
  body: JSON.stringify({ host: HOST, key: KEY, keyLocation: `https://${HOST}/${KEY}.txt`, urlList }),
})
// 200 = accepted, 202 = accepted and key validation pending. Anything else is a problem.
console.log(`IndexNow: HTTP ${res.status} for ${urlList.length} URLs`)
if (res.status !== 200 && res.status !== 202) {
  console.error(await res.text())
  process.exit(1)
}
