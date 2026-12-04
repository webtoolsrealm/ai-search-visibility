---
description: Diagnose Cloudflare settings that block Googlebot, Bingbot or AI search crawlers, and walk through the fix
argument-hint: <url>
---

Diagnose Cloudflare crawler blocking for: $ARGUMENTS

1. Confirm the site is on Cloudflare: read the response headers of the URL and look for `server: cloudflare` or a `cf-ray` header. If it isn't on Cloudflare, say so and suggest `/ai-search-visibility:audit` instead.
2. Ask the user what Google Search Console shows: URL Inspection > Test live URL on the homepage and on the sitemap, and Sitemaps status. A 403 or "Couldn't fetch" there is the reliable sign of a real block.
3. Walk the user through Cloudflare one setting at a time, asking what they see:
   - **Security > Settings > AI crawler controls.** Since September 15, 2026, Training set to "Block" (or "Block on pages with ads") also applies to mixed-use crawlers such as Googlebot, Bingbot and Applebot, and returns 403. Fix: Training "Disallow AI Training", Search "Allow". Search crawling continues and no-training rules are published in robots.txt.
   - **Security > Events.** Filter by verified bot or user agent and note the rule next to Googlebot or Bingbot.
   - **Bot Fight Mode / Super Bot Fight Mode.** "Definitely automated" on Block or Challenge can catch AI fetchers. Verified bots should be allowed.
   - **Custom WAF rules** using `cf.client.bot`, user-agent matches or country blocks.
   - **Rate limiting rules** that return 429 to crawlers.
4. After each change: Search Console > URL Inspection > Test live URL, then resubmit the sitemap.

Full write-up: https://webtoolsrealm.com/blog/cloudflare-blocking-googlebot-403

Don't treat a test with a spoofed Googlebot user agent as proof. Cloudflare verifies real Googlebot by IP address, so Search Console's live test is the reliable check.
