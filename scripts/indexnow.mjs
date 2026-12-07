// Tell IndexNow (Bing, and the engines that share its feed) which URLs changed.
// Bing's index is what ChatGPT search grounds on, so this is the fastest route
// from "deployed" to "citable". Run AFTER a deploy is live:  npm run indexnow
//
// The key is not a secret: IndexNow proves ownership by fetching
// https://www.owlsoc.com/<key>.txt, which is served from public/.
const HOST = 'www.owlsoc.com'
const KEY = '7dfa97941efde7c917547d6ee53374fa'

const sitemap = await fetch(`https://${HOST}/sitemap.xml`).then((r) => r.text())
const urlList = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1])
if (urlList.length === 0) throw new Error('No URLs found in the live sitemap')

const keyCheck = await fetch(`https://${HOST}/${KEY}.txt`)
if (!keyCheck.ok) throw new Error(`Key file not live yet (HTTP ${keyCheck.status}) — deploy first`)

const res = await fetch('https://api.indexnow.org/indexnow', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json; charset=utf-8' },
  body: JSON.stringify({ host: HOST, key: KEY, keyLocation: `https://${HOST}/${KEY}.txt`, urlList }),
})
console.log(`IndexNow: submitted ${urlList.length} URLs -> HTTP ${res.status} ${res.statusText}`)
if (!res.ok && res.status !== 202) process.exitCode = 1
