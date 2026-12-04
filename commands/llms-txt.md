---
description: Generate an llms.txt file from a site's sitemap, with a summary and links to its most useful pages
argument-hint: <url>
allowed-tools: Bash(python3:*), Bash(python:*), Bash(curl:*), WebFetch, Read, Write
---

Generate an llms.txt for: $ARGUMENTS

1. Build a draft with the bundled script:

```
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/ai_visibility.py" "$ARGUMENTS" --llms-txt --limit 60
```

If `${CLAUDE_PLUGIN_ROOT}` is empty, find `scripts/ai_visibility.py` in this plugin's folder under `~/.claude/plugins/`.

2. Improve the draft:
   - First line: `# Site name`. Then a one-paragraph `>` summary of what the site offers and who it is for, written from the homepage, not invented.
   - Group links under clear `##` headings (for example Tools, Guides, Docs, Products). Drop thin pages: tags, author archives, paginated lists, login, legal pages unless relevant.
   - Each line: `- [Page title](URL): one short factual description`.
   - Put the most important pages first. Keep it under about 100 links.
   - Add an `## Optional` section at the end for secondary pages.
3. Do not invent pages, prices, features or claims. Only use what the site shows.
4. Save it as `llms.txt` in the current folder and tell the user to upload it to the site root so it loads at `https://their-site/llms.txt` as plain text.

Be honest about llms.txt: it is a proposed standard. It helps AI tools and agents find your key pages, but no major search engine has said it affects rankings.
