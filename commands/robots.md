---
description: Write a robots.txt that keeps a site visible in AI search and assistants, with the user's choice on AI training
argument-hint: <url> [allow-training | block-training]
allowed-tools: Bash(curl:*), WebFetch, Read, Write
---

Create a recommended robots.txt for: $ARGUMENTS

## Steps

1. Fetch the current file: `curl -s <site>/robots.txt`. Keep every existing rule that protects private areas (admin, login, cart, account, search results, staging paths) and every Sitemap line.
2. If the user did not say `allow-training` or `block-training`, ask one question: "Do you want AI companies to use your content to train their models? (Your site stays in search and AI answers either way.)"
3. Write the new file with these groups:

**Always allowed (search and AI answers):** Googlebot, Bingbot, Applebot, OAI-SearchBot, Claude-SearchBot, PerplexityBot, ChatGPT-User, Claude-User, Perplexity-User.

Important robots.txt rule: a bot that has its own `User-agent` group ignores the `*` group completely. So if you give these bots their own group, repeat the private-area Disallow lines inside it.

**If block-training:** add one group with `Disallow: /` for GPTBot, ClaudeBot, Google-Extended, Applebot-Extended, CCBot, Meta-ExternalAgent, Bytespider.
Explain: Google-Extended and Applebot-Extended are control tokens only. Blocking them does not affect Google Search or Siri.

**If allow-training:** no extra group is needed.

4. Add `Sitemap:` with the absolute sitemap URL if missing.
5. Show the full file in one code block, then a short list of what changed and why.
6. Remind the user: robots.txt is a request, not a lock. Crawlers that ignore it must be blocked in the firewall, and only after checking that Googlebot and Bingbot are not caught by the same rule.

If the site is on Cloudflare, mention that Cloudflare can manage robots.txt for them (AI crawler controls), and that Training "Disallow AI Training" writes the Google-Extended and Applebot-Extended rules automatically.
