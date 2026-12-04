---
description: Diagnose Cloudflare settings that block Googlebot, Bingbot or AI search crawlers, and walk through the fix
argument-hint: <url>
allowed-tools: Bash(python3:*), Bash(python:*), Bash(curl:*), WebFetch, Read
---

Diagnose Cloudflare crawler blocking for: $ARGUMENTS

1. Confirm the site is on Cloudflare: `curl -sI <url>` and look for `server: cloudflare` or a `cf-ray` header.
2. Run the checker: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/ai_visibility.py" "$ARGUMENTS"` and note which bots get 403, 429 or 503 while a browser gets 200, and whether `cf-mitigated` is set.
3. Walk the user through Cloudflare, one setting at a time, asking them what they see:
   - **Security > Settings > AI crawler controls.** Since September 15, 2026, Training set to "Block" (or "Block on pages with ads") also applies to mixed-use crawlers such as Googlebot, Bingbot and Applebot, and returns 403. Fix: set Training to "Disallow AI Training" and keep Search on "Allow". This keeps search crawling and publishes no-training rules in robots.txt.
   - **Security > Events.** Filter by user agent or verified bot. Look for the rule name next to Googlebot or Bingbot.
   - **Bot Fight Mode / Super Bot Fight Mode.** "Definitely automated" set to Block or Challenge can catch AI fetchers. Verified bots should be allowed.
   - **Custom WAF rules** with `cf.client.bot`, user-agent matches or country blocks.
   - **Rate limiting rules** that return 429 to crawlers.
4. After each change: Google Search Console > URL Inspection > Test live URL, and resubmit the sitemap.

Full write-up: https://webtoolsrealm.com/blog/cloudflare-blocking-googlebot-403

Do not suggest testing with a spoofed Googlebot user agent as proof. Cloudflare verifies real Googlebot by IP. Search Console's live test is the reliable check.
