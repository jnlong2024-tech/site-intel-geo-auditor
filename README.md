# Website AI-Readiness (GEO), Tech Stack & Contact Extractor

Audit any public website in seconds for **Generative Engine Optimization (GEO) / AI-Readiness**, detect its **tech stack**, extract **public business contacts & social links**, and get a **clean LLM-ready Markdown preview**.

Built for **AI Agents (MCP)**, SEO/GEO agencies, and B2B lead enrichment pipelines — ultra-fast, lightweight (no headless browser required), and priced transparently per audited website.

## What This Actor Extracts

1. **AI-Readiness (GEO) Score (0–100) & Recommendations**
   - Checks `/llms.txt` and `/llms-full.txt`
   - Parses `/robots.txt` for major AI crawlers (`GPTBot`, `OAI-SearchBot`, `ChatGPT-User`, `ClaudeBot`, `PerplexityBot`, `Google-Extended`)
   - Detects Schema.org JSON-LD structured data types, OpenGraph tags, canonical URLs, and `/sitemap.xml`
2. **Tech Stack Detection**
   - Identifies common frameworks, CMS, analytics, CDNs, and payment tools (Next.js, React, Vue, WordPress, Shopify, Webflow, Stripe, Cloudflare, Vercel, PostHog, HubSpot, Intercom, etc.)
3. **Public Business Contacts & Socials**
   - Deduplicated public email addresses, phone numbers, and LinkedIn, X/Twitter, GitHub, YouTube, Discord, and Instagram links
4. **LLM-Ready Markdown Preview**
   - Clean, boilerplate-stripped Markdown excerpt ready to pass directly to an LLM or CRM

## Example Input

```json
{
  "urls": [
    "https://apify.com",
    "https://openai.com"
  ],
  "checkAiFiles": true,
  "extractContacts": true,
  "includeMarkdownPreview": true,
  "maxMarkdownChars": 2000
}
```

## Pay-Per-Event Pricing

- `apify-actor-start`: Standard Apify start event
- `site-audited`: Charged once per audited website URL (automatically stops gracefully if the user's max budget limit is reached)
