# AI Search Visibility Checker

[![GitHub Marketplace](https://img.shields.io/badge/Marketplace-AI%20Search%20Visibility%20Check-blue?logo=github)](https://github.com/marketplace/actions/ai-search-visibility-check)

**Can ChatGPT, Claude, Perplexity and Google's AI actually read your website?**

More people now ask an AI instead of searching. If your robots.txt, firewall or CDN blocks the bots behind those answers, your site never shows up, and nothing in your analytics tells you why.

This free tool checks it in one command and tells you exactly what to fix.

- 🔍 **Claude plugin** with 4 slash commands and an auditor agent (in [`plugin/`](plugin))
- 🐍 **Python CLI**, standard library only, no install
- ⚙️ **GitHub Action** that fails the build if Google or AI crawlers get blocked

Made by [Web Tools Realm](https://webtoolsrealm.com) · MIT License

---

## What it checks

| Check | Why it matters |
|---|---|
| **robots.txt rules for 17 bots** | Search crawlers (Googlebot, Bingbot, Applebot, OAI-SearchBot, Claude-SearchBot, PerplexityBot), assistant fetchers (ChatGPT-User, Claude-User, Perplexity-User) and training bots (GPTBot, ClaudeBot, Google-Extended and more) |
| **Live response per bot** | Sends each bot's user agent and compares with a normal browser. Catches firewall, CDN and bot-protection blocks that robots.txt doesn't show |
| **Cloudflare detection** | Flags the September 15, 2026 change where Training "Block" also blocks Googlebot and Bingbot |
| **noindex / nosnippet / noai** | In meta tags and the X-Robots-Tag header |
| **Sitemap** | Exists, is valid XML, is listed in robots.txt |
| **llms.txt** | Exists and is plain markdown. Can generate one from your sitemap |

You get a **score out of 100** and issues sorted **Critical → High → Medium → Low**, each with a fix.

Training bots are reported but **not scored**. Blocking GPTBot or Google-Extended is your choice and doesn't remove you from search or AI answers.

## Sample output

```
# AI Search Visibility Report
URL: https://example.com/
CDN / firewall detected: Cloudflare
Score: 49 / 100

## Issues
- Critical: Googlebot got HTTP 403 while a normal browser got 200.
  Fix: Security > Settings > AI crawler controls > Training: "Disallow AI Training"
- High: robots.txt blocks PerplexityBot (Perplexity search index).
- Low: No llms.txt file.
```

Full sample: [examples/sample-report.md](examples/sample-report.md)

---

## 1. Use it in Claude Code

```
/plugin install ai-search-visibility --marketplace webtoolsrealm/ai-search-visibility
```

| Command | What it does |
|---|---|
| `/ai-search-visibility:audit https://yoursite.com` | Full check plus a plain-English fix list |
| `/ai-search-visibility:robots https://yoursite.com` | Writes a robots.txt that keeps you in AI search, with your choice on AI training |
| `/ai-search-visibility:llms-txt https://yoursite.com` | Generates an llms.txt from your sitemap |
| `/ai-search-visibility:cloudflare https://yoursite.com` | Walks you through Cloudflare settings that block crawlers |

For many URLs, ask Claude to use the **ai-visibility-auditor** agent.

The plugin uses no scripts: Claude runs read-only curl requests and asks before each one. Nothing is changed on your server.

## 2. Use it from the terminal

Python 3.8+, standard library only. Download [`scripts/ai_visibility.py`](scripts/ai_visibility.py) from this repo (or clone it), read it, then run:

```bash
python3 ai_visibility.py https://yoursite.com
python3 ai_visibility.py https://yoursite.com --format json
python3 ai_visibility.py https://yoursite.com --fail-under 70      # exit 1 below 70
python3 ai_visibility.py https://yoursite.com --llms-txt > llms.txt
```

## 3. Use it in GitHub Actions

```yaml
name: AI search visibility
on:
  workflow_dispatch:
  schedule:
    - cron: "17 6 * * 1"   # every Monday

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: webtoolsrealm/ai-search-visibility@v1
        with:
          url: https://yoursite.com
          fail-under: 70
```

The report appears in the job summary. The job fails if the score drops below `fail-under`, for example after a firewall or CDN change.

---

## How scoring works

| Part | Points |
|---|---|
| Search crawlers allowed in robots.txt | 40 |
| Live responses OK for search and assistant bots | 25 |
| Assistant fetchers allowed in robots.txt | 10 |
| No noindex / nosnippet / noai | 10 |
| Valid sitemap (listed in robots.txt) | 10 |
| llms.txt | 5 |

If Googlebot or Bingbot is blocked in robots.txt the score is capped at 39. If either is blocked live, it's capped at 49.

## Good to know

- **Live tests are a signal, not proof.** They send each bot's user agent from your machine. Firewalls like Cloudflare verify real Googlebot by IP address, so a real crawler can get a different answer. Confirm with Google Search Console (URL Inspection > Test live URL) and your firewall logs.
- **robots.txt is a request, not a lock.** Bots that ignore it have to be blocked in your firewall.
- **A bot with its own `User-agent` group ignores the `*` group.** Repeat your private-path Disallow lines inside it.
- **llms.txt is a proposed standard.** It helps AI tools find your key pages. No major search engine has said it affects rankings.
- **Privacy:** checks go straight from your machine to the site you test. Nothing is sent to Web Tools Realm.

## Related free tools

- [Website Status Checker](https://webtoolsrealm.com/tool/website-status-checker)
- [HTTP Status Code Checker](https://webtoolsrealm.com/tool/http-status-code-checker)
- [Redirect Checker](https://webtoolsrealm.com/tool/redirect-checker)
- [SSL Checker](https://webtoolsrealm.com/tool/ssl-checker)
- [SEO Toolkit for Claude Code](https://github.com/webtoolsrealm/seo-toolkit)
- Guide: [Cloudflare blocking Googlebot (403 on sitemap)](https://webtoolsrealm.com/blog/cloudflare-blocking-googlebot-403)

## Contributing

Found a bot that's missing, or a user agent that changed? Open an issue or a pull request. The bot list is at the top of `scripts/ai_visibility.py`.

## License

MIT © [Web Tools Realm](https://webtoolsrealm.com)

⭐ If this saved you time, a star helps other site owners find it.
