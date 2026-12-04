---
description: Write a robots.txt that keeps a site visible in AI search and assistants, with the user's choice on AI training
argument-hint: <url> [allow-training | block-training]
---

Create a recommended robots.txt for: $ARGUMENTS

## Steps

1. Fetch the current file (`curl -s <site>/robots.txt`). Keep every existing rule that protects private areas (admin, login, cart, account, internal search, staging paths) and every Sitemap line.
2. If the user did not say `allow-training` or `block-training`, ask one question: "Do you want AI companies to use your content to train their models? (Your site stays in search and AI answers either way.)"
3. Write the new file:

**Always allowed (search and AI answers):** Googlebot, Bingbot, Applebot, OAI-SearchBot, Claude-SearchBot, PerplexityBot, ChatGPT-User, Claude-User, Perplexity-User.

A bot with its own `User-agent` group ignores the `*` group completely. If you give these bots their own group, repeat the private-area Disallow lines inside it.

**If block-training:** one group with `Disallow: /` for GPTBot, ClaudeBot, Google-Extended, Applebot-Extended, CCBot, Meta-ExternalAgent, Bytespider. Explain that Google-Extended and Applebot-Extended are control tokens only: blocking them does not affect Google Search or Siri.

**If allow-training:** no extra group is needed.

4. Add a `Sitemap:` line with the absolute sitemap URL if missing.
5. Show the full file in one code block, then a short list of what changed and why. Save it as `robots.txt` in the current folder only if the user asks.
6. Remind the user that robots.txt is a request, not a lock. Crawlers that ignore it must be blocked in the firewall, after checking that Googlebot and Bingbot are not caught by the same rule.

On Cloudflare: Training "Disallow AI Training" writes the Google-Extended and Applebot-Extended rules automatically through Cloudflare's managed robots.txt.
