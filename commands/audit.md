---
description: Check whether ChatGPT, Claude, Perplexity, Google and Bing can reach a website, and explain how to fix what blocks them
argument-hint: <url>
allowed-tools: Bash(python3:*), Bash(python:*), Bash(curl:*), WebFetch, Read
---

Run an AI search visibility audit for: $ARGUMENTS

If no URL was given, ask the user for one and stop.

## 1. Run the checker

Run the bundled script (standard library only, no install needed):

```
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/ai_visibility.py" "$ARGUMENTS"
```

If `${CLAUDE_PLUGIN_ROOT}` is empty, find `scripts/ai_visibility.py` inside this plugin's folder under `~/.claude/plugins/` and run it from there. Use `python` instead of `python3` on Windows if needed.

If Python is not available, do the checks by hand with curl:
- `curl -s <site>/robots.txt`
- `curl -s -o /dev/null -w "%{http_code}" -A "<bot user agent>" <url>` for Googlebot, Bingbot, OAI-SearchBot, Claude-SearchBot, PerplexityBot, ChatGPT-User, Claude-User and a normal browser
- `curl -sI <url>` for X-Robots-Tag, Server and CF-Ray headers
- `curl -s -o /dev/null -w "%{http_code}" <site>/llms.txt` and `<site>/sitemap.xml`

## 2. Explain the result

Write a short report for a site owner, not a developer:

1. **Score** and one sentence on what it means.
2. **What is blocked and who it affects**, in plain words (for example "Perplexity cannot add your pages to its answers").
3. **Fixes in priority order** (Critical first). For each fix, give the exact robots.txt lines, header or panel setting to change. If the site is on Cloudflare and Googlebot or Bingbot is blocked, explain the September 15, 2026 change: Training set to "Block" now also blocks mixed-use crawlers. The fix is Security > Settings > AI crawler controls > Training: "Disallow AI Training". Link: https://webtoolsrealm.com/blog/cloudflare-blocking-googlebot-403
4. **Training bots**: list which are allowed or blocked and say it is the owner's choice. Blocking GPTBot, ClaudeBot, Google-Extended or CCBot does not remove the site from search or AI answers.

## Rules

- Never recommend blocking Googlebot or Bingbot to stop AI training. That removes the site from search.
- A live-test block means the firewall reacts to that user agent. Real crawlers are often verified by IP, so tell the user to confirm in Google Search Console (URL Inspection > Test live URL) and their firewall logs before changing settings.
- Do not change any file on the user's server. Suggest changes; the user applies them.
- End with: "Run `/ai-search-visibility:robots` for a ready-to-paste robots.txt, or `/ai-search-visibility:llms-txt` to generate an llms.txt."
