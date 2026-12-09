"""Core HTML, GEO (AI-readiness), tech stack, and public contact analysis logic."""

from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

EMAIL_REGEX = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,10}\b"
)
IGNORED_EMAIL_EXTENSIONS = (
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js", ".woff", ".woff2"
)
IGNORED_EMAIL_DOMAINS = (
    "example.com", "sentry.io", "wixpress.com", "schema.org", "w3.org"
)

PHONE_REGEX = re.compile(
    r"(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)|\d{2,4})[\s.-]\d{3,4}[\s.-]\d{3,4}"
)

SOCIAL_PATTERNS: dict[str, re.Pattern[str]] = {
    "linkedin": re.compile(r"https?://(?:www\.)?linkedin\.com/(?:company|in)/[^\s\x22\x27<>]+", re.I),
    "x_twitter": re.compile(r"https?://(?:www\.)?(?:x\.com|twitter\.com)/[A-Za-z0-9_]+", re.I),
    "github": re.compile(r"https?://(?:www\.)?github\.com/[A-Za-z0-9_.-]+", re.I),
    "youtube": re.compile(r"https?://(?:www\.)?youtube\.com/(?:@|channel/|c/)[^\s\x22\x27<>]+", re.I),
    "discord": re.compile(r"https?://(?:www\.)?(?:discord\.gg|discord\.com/invite)/[^\s\x22\x27<>]+", re.I),
    "instagram": re.compile(r"https?://(?:www\.)?instagram\.com/[A-Za-z0-9_.]+", re.I),
}

AI_CRAWLERS = [
    "GPTBot",
    "OAI-SearchBot",
    "ChatGPT-User",
    "ClaudeBot",
    "anthropic-ai",
    "PerplexityBot",
    "Google-Extended",
]

TECH_SIGNATURES: dict[str, list[str]] = {
    "Next.js": ["__NEXT_DATA__", "/_next/static/"],
    "React": ["data-reactroot", "react-dom"],
    "Vue.js": ["__VUE__", "data-v-"],
    "Nuxt.js": ["__NUXT__", "/_nuxt/"],
    "WordPress": ["wp-content/", "wp-includes/", 'name="generator" content="WordPress'],
    "Shopify": ["cdn.shopify.com", "Shopify.theme"],
    "Webflow": ["webflow.com", "w-webflow-badge", "data-wf-site"],
    "Tailwind CSS": ["tailwindcss", "tw-"],
    "Stripe": ["js.stripe.com", "checkout.stripe.com"],
    "Google Analytics / GTM": ["googletagmanager.com", "google-analytics.com", "gtag("],
    "PostHog": ["app.posthog.com", "us.i.posthog.com", "posthog.init"],
    "HubSpot": ["js.hs-scripts.com", "hs-analytics"],
    "Intercom": ["widget.intercom.io", "intercomSettings"],
    "Cloudflare": ["challenges.cloudflare.com", "cloudflareinsights.com"],
}

HEADER_TECH_SIGNATURES: dict[str, tuple[str, str]] = {
    "Cloudflare": ("server", "cloudflare"),
    "Vercel": ("x-vercel-id", ""),
    "Netlify": ("x-nf-request-id", ""),
    "AWS CloudFront": ("x-amz-cf-id", ""),
    "Nginx": ("server", "nginx"),
    "Shopify": ("x-shopid", ""),
}


def normalize_url(raw_url: str) -> str:
    """Ensure a URL has an http/https scheme and clean whitespace."""
    url = raw_url.strip()
    if not url:
        return ""
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    return url


def parse_robots_ai_rules(robots_text: str | None) -> dict[str, str]:
    """Check whether common AI crawlers are explicitly allowed or disallowed in robots.txt."""
    if not robots_text:
        return {}

    rules: dict[str, str] = {}
    current_agents: list[str] = []
    wildcard_disallow_all = False

    for raw_line in robots_text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, value = [part.strip() for part in line.split(":", 1)]
        key_lower = key.lower()

        if key_lower == "user-agent":
            if not current_agents or rules is not None:
                current_agents = [value]
        elif key_lower == "disallow":
            if "*" in current_agents and value == "/":
                wildcard_disallow_all = True
            for agent in current_agents:
                for bot in AI_CRAWLERS:
                    if agent.lower() == bot.lower():
                        if value == "/":
                            rules[bot] = "disallowed"
                        elif value == "":
                            rules[bot] = "allowed"
                        else:
                            rules.setdefault(bot, "partial")
        elif key_lower == "allow":
            for agent in current_agents:
                for bot in AI_CRAWLERS:
                    if agent.lower() == bot.lower() and value == "/":
                        rules[bot] = "allowed"

    for bot in AI_CRAWLERS:
        if bot not in rules:
            rules[bot] = "disallowed_by_wildcard" if wildcard_disallow_all else "default_allowed"
    return rules


def extract_json_ld_types(soup: BeautifulSoup) -> list[str]:
    """Extract Schema.org @type values from JSON-LD scripts."""
    found_types: list[str] = []
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw = script.string or script.get_text() or ""
        try:
            data = json.loads(raw)
        except Exception:
            continue
        items = data if isinstance(data, list) else [data]
        for item in items:
            if not isinstance(item, dict):
                continue
            graph = item.get("@graph")
            if isinstance(graph, list):
                items.extend(g for g in graph if isinstance(g, dict))
            t = item.get("@type")
            if isinstance(t, str) and t not in found_types:
                found_types.append(t)
            elif isinstance(t, list):
                for sub in t:
                    if isinstance(sub, str) and sub not in found_types:
                        found_types.append(sub)
    return found_types


def detect_tech_stack(html: str, headers: dict[str, str]) -> list[str]:
    """Detect common frameworks, CMS, analytics, and hosting signals."""
    detected: list[str] = []
    lower_html = html.lower()
    lower_headers = {k.lower(): v.lower() for k, v in headers.items()}

    for tech, patterns in TECH_SIGNATURES.items():
        if any(pat.lower() in lower_html for pat in patterns):
            detected.append(tech)

    for tech, (hdr_key, hdr_val) in HEADER_TECH_SIGNATURES.items():
        if hdr_key in lower_headers:
            if not hdr_val or hdr_val in lower_headers[hdr_key]:
                if tech not in detected:
                    detected.append(tech)

    return sorted(detected)


def extract_contacts_and_socials(html: str, soup: BeautifulSoup) -> dict[str, Any]:
    """Extract deduplicated public emails, phone numbers, and social links."""
    raw_emails = set(EMAIL_REGEX.findall(html))
    for a in soup.find_all("a", href=True):
        href = str(a["href"])
        if href.lower().startswith("mailto:"):
            addr = href[7:].split("?", 1)[0].strip()
            if EMAIL_REGEX.fullmatch(addr):
                raw_emails.add(addr)

    clean_emails = sorted(
        e for e in raw_emails
        if not e.lower().endswith(IGNORED_EMAIL_EXTENSIONS)
        and e.split("@")[-1].lower() not in IGNORED_EMAIL_DOMAINS
    )[:15]

    visible_text = soup.get_text(" ", strip=True)
    raw_phones = set(PHONE_REGEX.findall(visible_text))
    clean_phones = sorted(p.strip() for p in raw_phones if len(re.sub(r"\D", "", p)) >= 10)[:10]

    socials: dict[str, list[str]] = {}
    for platform, pattern in SOCIAL_PATTERNS.items():
        matches = sorted(set(m.rstrip(".,;)/") for m in pattern.findall(html)))
        if matches:
            socials[platform] = matches[:5]

    return {
        "emails": clean_emails,
        "phones": clean_phones,
        "socials": socials,
    }


def html_to_clean_markdown(soup: BeautifulSoup, max_chars: int = 2000) -> str:
    """Convert visible page headings and paragraphs into concise LLM-ready Markdown."""
    clone = BeautifulSoup(str(soup), "lxml")
    for tag in clone(["script", "style", "noscript", "svg", "iframe", "nav", "footer"]):
        tag.decompose()

    lines: list[str] = []
    for elem in clone.find_all(["h1", "h2", "h3", "p", "li"]):
        text = " ".join(elem.get_text(" ", strip=True).split())
        if len(text) < 3:
            continue
        if elem.name == "h1":
            lines.append(f"# {text}")
        elif elem.name == "h2":
            lines.append(f"## {text}")
        elif elem.name == "h3":
            lines.append(f"### {text}")
        elif elem.name == "li":
            lines.append(f"- {text}")
        else:
            lines.append(text)

    combined = "\n\n".join(lines)
    if len(combined) > max_chars:
        combined = combined[: max_chars - 3].rstrip() + "..."
    return combined


def compute_geo_score(
    *,
    has_title: bool,
    has_meta_desc: bool,
    has_canonical: bool,
    has_og: bool,
    json_ld_types: list[str],
    has_llms_txt: bool,
    has_llms_full_txt: bool,
    has_robots_txt: bool,
    has_sitemap_xml: bool,
    ai_bot_rules: dict[str, str],
) -> tuple[int, list[str]]:
    """Compute a transparent 0-100 AI-Readiness (GEO) score and actionable recommendations."""
    score = 0
    recommendations: list[str] = []

    if has_title:
        score += 10
    else:
        recommendations.append("Add a clear <title> tag.")

    if has_meta_desc:
        score += 10
    else:
        recommendations.append("Add a concise meta description for search and AI snippets.")

    if has_canonical:
        score += 5
    else:
        recommendations.append("Add a <link rel='canonical'> tag to prevent duplicate indexing.")

    if has_og:
        score += 10
    else:
        recommendations.append("Add OpenGraph (og:title, og:description) metadata.")

    if json_ld_types:
        score += 15
    else:
        recommendations.append("Add Schema.org JSON-LD structured data (e.g., Organization, Product, FAQPage).")

    if has_llms_txt:
        score += 20
    else:
        recommendations.append("Publish /llms.txt to provide a structured directory for AI agents and LLMs.")

    if has_llms_full_txt:
        score += 5

    if has_robots_txt:
        score += 10
    else:
        recommendations.append("Add a valid /robots.txt file.")

    if has_sitemap_xml:
        score += 5
    else:
        recommendations.append("Publish /sitemap.xml to improve crawler discovery.")

    blocked_bots = [b for b, status in ai_bot_rules.items() if "disallowed" in status]
    if ai_bot_rules and not blocked_bots:
        score += 10
    elif blocked_bots:
        score += 4
        recommendations.append(
            f"Review robots.txt: these AI crawlers are currently blocked: {', '.join(blocked_bots)}."
        )

    return min(score, 100), recommendations


def analyze_website_payload(
    *,
    requested_url: str,
    final_url: str,
    status_code: int,
    html: str,
    headers: dict[str, str],
    llms_txt_exists: bool = False,
    llms_full_txt_exists: bool = False,
    robots_txt: str | None = None,
    sitemap_xml_exists: bool = False,
    extract_contacts: bool = True,
    include_markdown: bool = True,
    max_markdown_chars: int = 2000,
) -> dict[str, Any]:
    """Assemble the complete structured intelligence report for a single website."""
    soup = BeautifulSoup(html, "lxml")

    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    meta_desc_tag = soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)})
    meta_desc = (meta_desc_tag.get("content") or "").strip() if meta_desc_tag else ""

    canonical_tag = soup.find("link", attrs={"rel": lambda v: v and "canonical" in [x.lower() for x in (v if isinstance(v, list) else [v])]})
    canonical_url = urljoin(final_url, str(canonical_tag["href"])) if canonical_tag and canonical_tag.get("href") else ""

    og_title = soup.find("meta", attrs={"property": "og:title"})
    og_desc = soup.find("meta", attrs={"property": "og:description"})
    has_og = bool(og_title or og_desc)

    h1_list = [" ".join(h.get_text(" ", strip=True).split()) for h in soup.find_all("h1")][:5]
    json_ld_types = extract_json_ld_types(soup)
    ai_bot_rules = parse_robots_ai_rules(robots_txt)
    tech_stack = detect_tech_stack(html, headers)

    geo_score, recommendations = compute_geo_score(
        has_title=bool(title),
        has_meta_desc=bool(meta_desc),
        has_canonical=bool(canonical_url),
        has_og=has_og,
        json_ld_types=json_ld_types,
        has_llms_txt=llms_txt_exists,
        has_llms_full_txt=llms_full_txt_exists,
        has_robots_txt=robots_txt is not None,
        has_sitemap_xml=sitemap_xml_exists,
        ai_bot_rules=ai_bot_rules,
    )

    parsed = urlparse(final_url)
    result: dict[str, Any] = {
        "requestedUrl": requested_url,
        "finalUrl": final_url,
        "domain": parsed.netloc,
        "httpStatus": status_code,
        "title": title,
        "metaDescription": meta_desc,
        "canonicalUrl": canonical_url,
        "h1Headings": h1_list,
        "geoReadiness": {
            "score": geo_score,
            "hasLlmsTxt": llms_txt_exists,
            "hasLlmsFullTxt": llms_full_txt_exists,
            "hasRobotsTxt": robots_txt is not None,
            "hasSitemapXml": sitemap_xml_exists,
            "hasOpenGraph": has_og,
            "jsonLdTypes": json_ld_types,
            "aiCrawlerRules": ai_bot_rules,
            "recommendations": recommendations,
        },
        "techStack": tech_stack,
    }

    if extract_contacts:
        result["contacts"] = extract_contacts_and_socials(html, soup)

    if include_markdown:
        result["markdownPreview"] = html_to_clean_markdown(soup, max_chars=max_markdown_chars)

    return result
