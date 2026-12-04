#!/usr/bin/env python3
"""
AI Search Visibility Checker
by Web Tools Realm (https://webtoolsrealm.com)  -  MIT License

Checks whether AI search engines and assistants (ChatGPT, Claude, Perplexity,
Google, Bing, Apple) can reach a website: robots.txt rules per bot, live
responses per user agent, blocking meta tags and headers, sitemap and llms.txt.

Standard library only. Python 3.8+.

Usage:
  python ai_visibility.py https://example.com
  python ai_visibility.py https://example.com --format json
  python ai_visibility.py https://example.com --fail-under 70
  python ai_visibility.py https://example.com --llms-txt > llms.txt
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from html.parser import HTMLParser

VERSION = "1.0.1"
TIMEOUT = 15
TOOL_UA = "Mozilla/5.0 (compatible; AI-Visibility-Checker/%s; +https://webtoolsrealm.com)" % VERSION
BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

# token: robots.txt user-agent token
# ua: user agent string used for the live test (None = robots.txt-only token)
# kind: search | user | training
BOTS = [
    # Search engines that also feed AI answers
    {"token": "Googlebot", "owner": "Google", "kind": "search",
     "ua": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
     "note": "Google Search and AI Overviews / AI Mode"},
    {"token": "Bingbot", "owner": "Microsoft", "kind": "search",
     "ua": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
     "note": "Bing, Copilot, and ChatGPT search results (which use the Bing index)"},
    {"token": "Applebot", "owner": "Apple", "kind": "search",
     "ua": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15 (Applebot/0.1; +http://www.apple.com/go/applebot)",
     "note": "Siri and Spotlight suggestions"},
    # AI search crawlers
    {"token": "OAI-SearchBot", "owner": "OpenAI", "kind": "search",
     "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot)",
     "note": "ChatGPT search"},
    {"token": "Claude-SearchBot", "owner": "Anthropic", "kind": "search",
     "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-SearchBot/1.0; +https://www.anthropic.com)",
     "note": "Claude search results"},
    {"token": "PerplexityBot", "owner": "Perplexity", "kind": "search",
     "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
     "note": "Perplexity search index"},
    # Fetches made when a user asks an assistant to open a page
    {"token": "ChatGPT-User", "owner": "OpenAI", "kind": "user",
     "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ChatGPT-User/1.0; +https://openai.com/bot)",
     "note": "ChatGPT opening a page a user asked about"},
    {"token": "Claude-User", "owner": "Anthropic", "kind": "user",
     "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-User/1.0; +https://www.anthropic.com)",
     "note": "Claude opening a page a user asked about"},
    {"token": "Perplexity-User", "owner": "Perplexity", "kind": "user",
     "ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Perplexity-User/1.0; +https://perplexity.ai/perplexity-user)",
     "note": "Perplexity opening a page a user asked about"},
    # Model training (your choice - not scored)
    {"token": "GPTBot", "owner": "OpenAI", "kind": "training", "ua": None,
     "note": "OpenAI model training"},
    {"token": "ClaudeBot", "owner": "Anthropic", "kind": "training", "ua": None,
     "note": "Anthropic model training"},
    {"token": "Google-Extended", "owner": "Google", "kind": "training", "ua": None,
     "note": "Gemini training and grounding (robots.txt token only, does not affect Google Search)"},
    {"token": "Applebot-Extended", "owner": "Apple", "kind": "training", "ua": None,
     "note": "Apple AI training (robots.txt token only, does not affect Siri/Spotlight)"},
    {"token": "CCBot", "owner": "Common Crawl", "kind": "training", "ua": None,
     "note": "Open web dataset used by many AI models"},
    {"token": "Meta-ExternalAgent", "owner": "Meta", "kind": "training", "ua": None,
     "note": "Meta AI training"},
    {"token": "Bytespider", "owner": "ByteDance", "kind": "training", "ua": None,
     "note": "ByteDance AI training"},
    {"token": "Amazonbot", "owner": "Amazon", "kind": "training", "ua": None,
     "note": "Amazon (Alexa answers and AI)"},
]

BLOCK_DIRECTIVES = ("noindex", "none", "nosnippet", "noai", "noimageai", "max-snippet:0")


# ---------------------------------------------------------------- http

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def fetch(url, ua=TOOL_UA, follow=True, max_bytes=600_000):
    """Return dict(status, headers, body, final_url, error)."""
    req = urllib.request.Request(url, headers={
        "User-Agent": ua,
        "Accept": "text/html,application/xhtml+xml,text/plain,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.8",
    })
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(req, timeout=TIMEOUT) as r:
            body = r.read(max_bytes)
            return {"status": r.status, "headers": dict(r.headers), "body": body,
                    "final_url": r.geturl(), "error": None}
    except urllib.error.HTTPError as e:
        try:
            body = e.read(max_bytes)
        except Exception:
            body = b""
        return {"status": e.code, "headers": dict(e.headers or {}), "body": body,
                "final_url": url, "error": None}
    except Exception as e:  # DNS, TLS, timeout
        return {"status": None, "headers": {}, "body": b"", "final_url": url,
                "error": "%s: %s" % (type(e).__name__, e)}


def text(body):
    return body.decode("utf-8", errors="replace") if body else ""


def header(headers, name):
    for k, v in headers.items():
        if k.lower() == name.lower():
            return v
    return ""


# ---------------------------------------------------------------- html

class _Meta(HTMLParser):
    def __init__(self):
        super().__init__()
        self.robots = []
        self.title = ""
        self.description = ""
        self.site_name = ""
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "title":
            self._in_title = True
        elif tag == "meta":
            name = a.get("name", "").lower()
            if name in ("robots", "googlebot", "bingbot", "gptbot", "claudebot", "chatgpt-user"):
                self.robots.append((name, a.get("content", "").lower()))
            elif name == "description" and not self.description:
                self.description = a.get("content", "").strip()
            elif a.get("property", "").lower() == "og:site_name" and not self.site_name:
                self.site_name = a.get("content", "").strip()

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title and len(self.title) < 300:
            self.title += data


def parse_html(body):
    p = _Meta()
    try:
        p.feed(text(body))
    except Exception:
        pass
    p.title = re.sub(r"\s+", " ", p.title).strip()
    return p


# ---------------------------------------------------------------- checks

def normalize(url):
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    p = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path or "/", p.query, ""))


def own_group_tokens(robots_txt):
    """User-agent tokens that have their own group in robots.txt (lowercase)."""
    tokens = set()
    for line in robots_txt.splitlines():
        line = line.split("#", 1)[0].strip()
        m = re.match(r"(?i)user-agent\s*:\s*(.+)", line)
        if m:
            tokens.add(m.group(1).strip().lower())
    return tokens


def check_robots(base, page_url):
    robots_url = urllib.parse.urljoin(base, "/robots.txt")
    r = fetch(robots_url)
    res = {"url": robots_url, "status": r["status"], "error": r["error"],
           "sitemaps": [], "bots": {}, "exists": False}
    body = text(r["body"]) if r["status"] == 200 else ""
    if r["status"] == 200:
        res["exists"] = True
    elif r["status"] in (401, 403):
        # Google treats 401/403 on robots.txt as "no restrictions", but a firewall
        # returning 403 here usually blocks the pages too.
        res["note"] = "robots.txt returned %s. Crawlers treat this as 'allow all', but check your firewall." % r["status"]
    elif r["status"] and r["status"] >= 500:
        res["note"] = "robots.txt returned %s. Google pauses crawling the whole site while robots.txt fails with 5xx." % r["status"]

    rp = urllib.robotparser.RobotFileParser()
    rp.parse(body.splitlines())
    groups = own_group_tokens(body)
    res["sitemaps"] = re.findall(r"(?im)^\s*sitemap\s*:\s*(\S+)", body)
    path = urllib.parse.urlsplit(page_url).path or "/"
    for b in BOTS:
        t = b["token"]
        allowed_page = rp.can_fetch(t, page_url) if body else True
        allowed_root = rp.can_fetch(t, urllib.parse.urljoin(base, "/")) if body else True
        res["bots"][t] = {
            "allowed": bool(allowed_page and allowed_root),
            "own_group": t.lower() in groups,
            "path_tested": path,
        }
    res["raw"] = body[:20000]
    return res


def check_live(page_url):
    out = {}
    baseline = fetch(page_url, ua=BROWSER_UA)
    out["_browser"] = {"status": baseline["status"], "error": baseline["error"]}
    for b in BOTS:
        if not b["ua"]:
            continue
        r = fetch(page_url, ua=b["ua"])
        out[b["token"]] = {"status": r["status"], "error": r["error"],
                           "server": header(r["headers"], "server"),
                           "cf_mitigated": header(r["headers"], "cf-mitigated")}
    return out, baseline


def check_page_directives(resp):
    findings = []
    xr = header(resp["headers"], "x-robots-tag").lower()
    if xr:
        hits = [d for d in BLOCK_DIRECTIVES if d in xr]
        if hits:
            findings.append({"where": "X-Robots-Tag header", "value": xr, "hits": hits})
    meta = parse_html(resp["body"])
    for name, content in meta.robots:
        hits = [d for d in BLOCK_DIRECTIVES if d in content]
        if hits:
            findings.append({"where": "<meta name=\"%s\">" % name, "value": content, "hits": hits})
    return findings, meta


def check_llms(base):
    r = fetch(urllib.parse.urljoin(base, "/llms.txt"))
    ctype = header(r["headers"], "content-type").lower()
    body = text(r["body"])
    ok = (r["status"] == 200 and "html" not in ctype and body.lstrip().startswith("#"))
    return {"status": r["status"], "content_type": ctype, "valid": ok,
            "note": ("" if ok else
                     "Missing or not a markdown file. Optional, but cheap to add.")}


def check_sitemap(base, robots_res):
    urls = robots_res["sitemaps"] or [urllib.parse.urljoin(base, "/sitemap.xml")]
    first = urls[0]
    r = fetch(first)
    body = text(r["body"])
    ok = r["status"] == 200 and ("<urlset" in body or "<sitemapindex" in body)
    return {"url": first, "status": r["status"], "valid": ok,
            "listed_in_robots": bool(robots_res["sitemaps"])}


def detect_cdn(headers):
    s = header(headers, "server").lower()
    if "cloudflare" in s or header(headers, "cf-ray"):
        return "Cloudflare"
    if s.startswith("hcdn") or header(headers, "x-hcdn-request-id") or header(headers, "x-hcdn-cache-status"):
        return "Hostinger CDN"
    if header(headers, "x-sucuri-id"):
        return "Sucuri"
    if "akamai" in s:
        return "Akamai"
    if header(headers, "x-vercel-id"):
        return "Vercel"
    if header(headers, "x-amz-cf-id"):
        return "Amazon CloudFront"
    if "litespeed" in s:
        return "LiteSpeed"
    return ""


# Crawlers that firewalls and CDNs commonly verify by IP address (reverse DNS).
# A spoofed user agent for these is often blocked on purpose, while the real crawler gets through.
IP_VERIFIED = ("Googlebot", "Bingbot", "Applebot")


def spoof_protection_likely(live):
    """True when only IP-verified crawlers were refused and every other bot and the browser got through."""
    b = live.get("_browser", {}).get("status")
    if not b or b >= 400:
        return False
    refused = [t for t, v in live.items() if t != "_browser" and not (v["status"] and v["status"] < 400)]
    others_ok = [t for t, v in live.items() if t not in ("_browser",) + IP_VERIFIED and v["status"] and v["status"] < 400]
    return bool(refused) and all(t in IP_VERIFIED for t in refused) and bool(others_ok)


# ---------------------------------------------------------------- scoring

def score(report):
    pts, issues = 0, []
    bots = report["robots"]["bots"]
    live = report["live"]

    def add_issue(sev, msg, fix):
        issues.append({"severity": sev, "issue": msg, "fix": fix})

    # 1. robots.txt: search bots (40)
    search = [b for b in BOTS if b["kind"] == "search"]
    allowed = [b for b in search if bots[b["token"]]["allowed"]]
    pts += round(40 * len(allowed) / len(search))
    for b in search:
        if not bots[b["token"]]["allowed"]:
            sev = "Critical" if b["token"] in ("Googlebot", "Bingbot") else "High"
            add_issue(sev, "robots.txt blocks %s (%s)." % (b["token"], b["note"]),
                      "Remove the Disallow for %s, or add a group 'User-agent: %s' with 'Allow: /'." % (b["token"], b["token"]))

    # 2. robots.txt: user fetchers (10)
    users = [b for b in BOTS if b["kind"] == "user"]
    allowed_u = [b for b in users if bots[b["token"]]["allowed"]]
    pts += round(10 * len(allowed_u) / len(users))
    for b in users:
        if not bots[b["token"]]["allowed"]:
            add_issue("Medium", "robots.txt blocks %s (%s)." % (b["token"], b["note"]),
                      "Allow %s so assistants can open your pages when users share them." % b["token"])

    # 3. live responses for search + user bots (25)
    browser_status = live["_browser"]["status"]
    tested = [b for b in BOTS if b["ua"]]
    ok_live = 0
    spoof = spoof_protection_likely(live)
    report["spoof_protection_likely"] = spoof
    if spoof:
        refused = [t for t in IP_VERIFIED if t in live and not (live[t]["status"] and live[t]["status"] < 400)]
        add_issue("Medium", "%s got HTTP %s from this test, while every AI bot and a normal browser got through. "
                  "This usually means your %s blocks fake crawlers: it checks that requests named %s really come from "
                  "%s addresses. The real crawlers are probably fine."
                  % (", ".join(refused), live[refused[0]]["status"] or live[refused[0]]["error"],
                     report["cdn"] or "firewall/CDN", " / ".join(refused),
                     " / ".join({"Googlebot": "Google", "Bingbot": "Microsoft", "Applebot": "Apple"}[t] for t in refused)),
                  "Confirm instead of changing settings: Google Search Console > URL Inspection > Test live URL, and "
                  "Bing Webmaster Tools > URL Inspection > Live URL. If both pass, nothing needs fixing."
                  + (" On Cloudflare, also check Security > Settings > AI crawler controls (Training must not be 'Block'): "
                     "https://webtoolsrealm.com/blog/cloudflare-blocking-googlebot-403" if report["cdn"] == "Cloudflare" else ""))
    for b in tested:
        st = live[b["token"]]["status"]
        if st and st < 400:
            ok_live += 1
        elif spoof and b["token"] in IP_VERIFIED:
            ok_live += 1  # counted as unverified, not as a block
        elif browser_status and browser_status < 400:
            sev = "Critical" if b["token"] in ("Googlebot", "Bingbot") else "High"
            extra = ""
            if live[b["token"]].get("cf_mitigated"):
                extra = " Cloudflare marked the request as mitigated."
            add_issue(sev, "%s got HTTP %s while a normal browser got %s. A firewall, bot rule or CDN setting is blocking it.%s"
                      % (b["token"], st or live[b["token"]]["error"], browser_status, extra),
                      "Check your firewall / bot-protection logs for %s. On Cloudflare: Security > Settings > AI crawler controls." % b["token"])
    pts += round(25 * ok_live / len(tested)) if browser_status and browser_status < 400 else 0
    if not browser_status or browser_status >= 400:
        add_issue("Critical", "The page itself fails for a normal browser (HTTP %s)." % (browser_status or live["_browser"]["error"]),
                  "Fix the page first, then run the check again.")

    # 4. blocking directives (10)
    if not report["directives"]:
        pts += 10
    else:
        for f in report["directives"]:
            add_issue("High", "%s contains %s." % (f["where"], ", ".join(f["hits"])),
                      "Remove these directives unless you want the page hidden from search and AI answers.")

    # 5. sitemap (10)
    sm = report["sitemap"]
    if sm["valid"]:
        pts += 7
        if sm["listed_in_robots"]:
            pts += 3
        else:
            add_issue("Low", "Sitemap is not listed in robots.txt.",
                      "Add 'Sitemap: %s' to robots.txt so every crawler finds it." % sm["url"])
    else:
        add_issue("Medium", "No valid XML sitemap found at %s (HTTP %s)." % (sm["url"], sm["status"]),
                  "Create a sitemap and list it in robots.txt.")

    # 6. llms.txt (5)
    if report["llms_txt"]["valid"]:
        pts += 5
    else:
        add_issue("Low", "No llms.txt file.",
                  "Optional: add /llms.txt with a short site summary and links to key pages. Generate one with --llms-txt.")

    # robots.txt failures
    if report["robots"]["status"] and report["robots"]["status"] >= 500:
        add_issue("Critical", report["robots"].get("note", "robots.txt returns a server error."),
                  "Make /robots.txt return 200 (or 404 if you have none).")

    # Cloudflare advice
    if report["cdn"] == "Cloudflare" and not spoof:
        gb = live.get("Googlebot", {}).get("status")
        if gb and gb >= 400:
            add_issue("Critical", "Site is on Cloudflare and Googlebot is blocked. Since Sept 15, 2026, Training set to 'Block' also blocks Googlebot.",
                      "Set Security > Settings > AI crawler controls > Training to 'Disallow AI Training'. Guide: https://webtoolsrealm.com/blog/cloudflare-blocking-googlebot-403")

    # Hard caps: if the two main search engines cannot crawl, nothing else matters much
    main = ("Googlebot", "Bingbot")
    if any(not bots[t]["allowed"] for t in main):
        pts = min(pts, 39)
    if not spoof and any((live.get(t, {}).get("status") or 999) >= 400 for t in main) and browser_status and browser_status < 400:
        pts = min(pts, 49)

    if not browser_status or browser_status >= 400:
        pts = 0

    order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    issues.sort(key=lambda i: order[i["severity"]])
    return min(pts, 100), issues


# ---------------------------------------------------------------- run

def run(url):
    page_url = normalize(url)
    p = urllib.parse.urlsplit(page_url)
    base = "%s://%s/" % (p.scheme, p.netloc)
    report = {"tool": "ai-search-visibility", "version": VERSION, "url": page_url}
    report["robots"] = check_robots(base, page_url)
    live, baseline = check_live(page_url)
    report["live"] = live
    report["cdn"] = detect_cdn(baseline["headers"])
    directives, meta = check_page_directives(baseline)
    report["directives"] = directives
    report["page_title"] = meta.title
    report["sitemap"] = check_sitemap(base, report["robots"])
    report["llms_txt"] = check_llms(base)
    report["score"], report["issues"] = score(report)
    return report


def icon(ok):
    return "✅" if ok else "❌"


def to_markdown(r):
    L = []
    L.append("# AI Search Visibility Report")
    L.append("")
    L.append("**URL:** %s  " % r["url"])
    if r["page_title"]:
        L.append("**Page title:** %s  " % r["page_title"])
    if r["cdn"]:
        L.append("**CDN / firewall detected:** %s  " % r["cdn"])
    L.append("**Score:** %s / 100" % r["score"])
    L.append("")

    L.append("## Issues")
    if not r["issues"]:
        L.append("No issues found. AI search engines and assistants can reach this page.")
    for i in r["issues"]:
        L.append("- **%s:** %s  \n  Fix: %s" % (i["severity"], i["issue"], i["fix"]))
    L.append("")

    L.append("## Bots")
    L.append("")
    L.append("| Bot | Owner | Purpose | robots.txt | Live test |")
    L.append("|---|---|---|---|---|")
    kinds = {"search": "Search / AI answers", "user": "User-requested fetch", "training": "Model training"}
    for b in BOTS:
        rb = r["robots"]["bots"][b["token"]]
        robots_cell = ("Allowed" if rb["allowed"] else "**Blocked**") + (" (own group)" if rb["own_group"] else "")
        if b["ua"]:
            lv = r["live"][b["token"]]
            st = lv["status"] or lv["error"]
            if r.get("spoof_protection_likely") and b["token"] in IP_VERIFIED and not (lv["status"] and lv["status"] < 400):
                live_cell = "⚠️ %s (likely spoof protection, verify)" % st
            else:
                live_cell = "%s %s" % (icon(lv["status"] and lv["status"] < 400), st)
        else:
            live_cell = "robots.txt only"
        L.append("| %s | %s | %s | %s | %s |" % (b["token"], b["owner"], kinds[b["kind"]], robots_cell, live_cell))
    L.append("")
    L.append("Normal browser got HTTP %s." % (r["live"]["_browser"]["status"] or r["live"]["_browser"]["error"]))
    L.append("")
    L.append("Training bots are not scored: allowing or blocking them is your choice and does not affect search visibility.")
    L.append("")

    L.append("## Other checks")
    L.append("")
    rb = r["robots"]
    L.append("- %s robots.txt: HTTP %s" % (icon(rb["status"] in (200, 404)), rb["status"] or rb["error"]))
    sm = r["sitemap"]
    L.append("- %s Sitemap: %s (HTTP %s)%s" % (icon(sm["valid"]), sm["url"], sm["status"],
                                              "" if sm["listed_in_robots"] else ", not listed in robots.txt"))
    L.append("- %s No noindex / nosnippet / noai directives" % icon(not r["directives"]))
    lt = r["llms_txt"]
    L.append("- %s llms.txt (HTTP %s)" % (icon(lt["valid"]), lt["status"]))
    L.append("")
    L.append("> Live tests send each bot's user agent from your own machine. Some firewalls verify real bots by IP "
             "address, so a real crawler can get a different answer. A block here means your firewall reacts to that "
             "user agent; confirm in Google Search Console (URL Inspection > Test live URL) and your firewall logs.")
    L.append("")
    L.append("---")
    L.append("Generated by [AI Search Visibility Checker](https://github.com/webtoolsrealm/ai-search-visibility). "
             "More free checks: [Web Tools Realm](https://webtoolsrealm.com).")
    return "\n".join(L)


# ---------------------------------------------------------------- llms.txt

def sitemap_urls(sm_url, limit=60, depth=0):
    r = fetch(sm_url)
    if r["status"] != 200:
        return []
    body = text(r["body"])
    locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", body)
    if "<sitemapindex" in body and depth < 2:
        out = []
        for child in locs:
            out += sitemap_urls(child, limit - len(out), depth + 1)
            if len(out) >= limit:
                break
        return out[:limit]
    return locs[:limit]


def build_llms_txt(url, limit=60):
    page_url = normalize(url)
    p = urllib.parse.urlsplit(page_url)
    base = "%s://%s/" % (p.scheme, p.netloc)
    home = fetch(base)
    hm = parse_html(home["body"])
    robots = check_robots(base, base)
    sm = (robots["sitemaps"] or [urllib.parse.urljoin(base, "/sitemap.xml")])[0]
    urls = sitemap_urls(sm, limit)
    sections = {}
    for u in urls:
        r = fetch(u)
        if not r["status"] or r["status"] >= 400:
            continue
        m = parse_html(r["body"])
        title = m.title or u
        seg = urllib.parse.urlsplit(u).path.strip("/").split("/")[0] or "Main"
        sections.setdefault(seg, []).append((title, u, m.description))
    parts = [x.strip() for x in re.split(r"\s[|\-\u2013\u2014]\s", hm.title) if x.strip()]
    name = hm.site_name or (parts[-1] if len(parts) > 1 else (parts[0] if parts else "")) or p.netloc
    L = ["# %s" % name, ""]
    if hm.description:
        L += ["> %s" % hm.description, ""]
    for seg, items in sections.items():
        L.append("## %s" % seg.replace("-", " ").title())
        L.append("")
        for title, u, desc in items:
            L.append("- [%s](%s)%s" % (title, u, (": " + desc) if desc else ""))
        L.append("")
    return "\n".join(L).rstrip() + "\n"


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description="Check whether AI search engines and assistants can reach a website.")
    ap.add_argument("url", help="Page or site URL, e.g. https://example.com")
    ap.add_argument("--format", choices=["md", "json"], default="md")
    ap.add_argument("--fail-under", type=int, default=0, help="Exit with code 1 if the score is below this number (for CI).")
    ap.add_argument("--llms-txt", action="store_true", help="Print a generated llms.txt built from the sitemap instead of the report.")
    ap.add_argument("--limit", type=int, default=60, help="Max sitemap URLs to include in llms.txt (default 60).")
    ap.add_argument("--version", action="version", version=VERSION)
    a = ap.parse_args(argv)

    if a.llms_txt:
        sys.stdout.write(build_llms_txt(a.url, a.limit))
        return 0

    r = run(a.url)
    if a.format == "json":
        r = dict(r)
        r["robots"] = {k: v for k, v in r["robots"].items() if k != "raw"}
        print(json.dumps(r, indent=2, default=str))
    else:
        print(to_markdown(r))
    if a.fail_under and r["score"] < a.fail_under:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
