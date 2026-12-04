---
description: Check whether ChatGPT, Claude, Perplexity, Google and Bing can reach a website, and explain how to fix what blocks them
argument-hint: <url>
---

Run an AI search visibility audit for: $ARGUMENTS

If no URL was given, ask the user for one and stop. Add `https://` if the user left it out. SITE below means the scheme and host only (for example `https://example.com`).

Ask before each command, as usual. Only contact the site the user gave. Do not change anything on their server.

## 1. Collect the data

Run these read-only checks with curl. Combine them into as few commands as is practical.

**Live response per user agent.** Request the URL once with each user agent below and record the HTTP status code (`curl -s -o /dev/null -w "%{http_code}" -A "<user agent>" "<url>"`):

| Name | User agent |
|---|---|
| Browser | `Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36` |
| Googlebot | `Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)` |
| Bingbot | `Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)` |
| Applebot | `Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15 (Applebot/0.1; +http://www.apple.com/go/applebot)` |
| OAI-SearchBot | `Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot)` |
| Claude-SearchBot | `Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-SearchBot/1.0; +https://www.anthropic.com)` |
| PerplexityBot | `Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)` |
| ChatGPT-User | `Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ChatGPT-User/1.0; +https://openai.com/bot)` |
| Claude-User | `Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-User/1.0; +https://www.anthropic.com)` |
| Perplexity-User | `Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Perplexity-User/1.0; +https://perplexity.ai/perplexity-user)` |

**Headers:** `curl -sI -A "<browser user agent>" "<url>"`. Note `server`, `cf-ray`, `cf-mitigated`, `x-hcdn-*`, `x-robots-tag`.

**Page:** fetch the HTML once with the browser user agent and read the `<meta name="robots">` (and googlebot / bingbot) tags.

**Files:** `SITE/robots.txt` (full text), the sitemap listed in it or `SITE/sitemap.xml` (status and whether it contains `<urlset` or `<sitemapindex`), and `SITE/llms.txt` (status, content type, and whether it starts with `#`).

## 2. Evaluate

**CDN / firewall:** `server: cloudflare` or `cf-ray` = Cloudflare. `server: hcdn` or `x-hcdn-*` headers = Hostinger CDN. `x-sucuri-id` = Sucuri. `x-vercel-id` = Vercel. `x-amz-cf-id` = CloudFront. `server: LiteSpeed` = LiteSpeed.

**robots.txt per bot.** Check these 17 tokens:
- Search: Googlebot, Bingbot, Applebot, OAI-SearchBot, Claude-SearchBot, PerplexityBot
- User-requested fetch: ChatGPT-User, Claude-User, Perplexity-User
- Training (report only, never score): GPTBot, ClaudeBot, Google-Extended, Applebot-Extended, CCBot, Meta-ExternalAgent, Bytespider, Amazonbot

A bot that has its own `User-agent` group follows only that group and ignores `User-agent: *`. Inside a group, the longest matching path rule wins, and Allow wins a tie. A 404 robots.txt means everything is allowed. A 5xx robots.txt makes Google pause crawling the whole site: Critical.

**Spoof protection.** If only Googlebot, Bingbot and/or Applebot get 4xx/5xx while the browser and at least one AI bot get 200, the CDN is most likely blocking fake crawlers (it checks the request comes from Google, Microsoft or Apple addresses). Report it as Medium "verify", not as a block, and do not lower the live score for it. Real crawlers usually get through.

**Score out of 100:**
- 40: search bots allowed in robots.txt (proportional)
- 10: user-requested fetchers allowed in robots.txt (proportional)
- 25: live tests under 400 for the 9 bots (proportional; spoof-protection cases count as passed)
- 10: no noindex, none, nosnippet, noai, noimageai or max-snippet:0 in meta tags or X-Robots-Tag
- 10: valid sitemap (7), listed in robots.txt (3)
- 5: valid llms.txt

Caps: robots.txt blocks Googlebot or Bingbot → at most 39. Googlebot or Bingbot blocked live (not spoof protection) → at most 49. Browser gets 4xx/5xx or no response → 0.

## 3. Report

Write for a site owner, not a developer:

1. **Score** and one sentence on what it means. Mention the CDN if one was found.
2. **Table of bots**: robots.txt result and live result, with a plain-English line on what each block means (for example "Perplexity cannot use your pages in its answers").
3. **Fixes in priority order** (Critical, High, Medium, Low), each with the exact robots.txt lines, header or panel setting to change.
   - Cloudflare with Googlebot or Bingbot blocked: since September 15, 2026, Training set to "Block" also blocks mixed-use crawlers. Fix: Security > Settings > AI crawler controls > Training: "Disallow AI Training", Search: "Allow". Guide: https://webtoolsrealm.com/blog/cloudflare-blocking-googlebot-403
   - Any Googlebot or Bingbot block: confirm with Google Search Console > URL Inspection > Test live URL and Bing Webmaster Tools > URL Inspection > Live URL before changing settings.
4. **Training bots**: which are allowed or blocked. It is the owner's choice. Blocking them does not remove the site from search or AI answers.

Never recommend blocking Googlebot or Bingbot to stop AI training. That removes the site from search.

End with: "Run `/ai-search-visibility:robots` for a ready-to-paste robots.txt, or `/ai-search-visibility:llms-txt` to generate an llms.txt. More free checks: https://webtoolsrealm.com"
