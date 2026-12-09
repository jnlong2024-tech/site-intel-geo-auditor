"""Apify Actor entry point with Pay-Per-Event (PPE) charging support."""

from __future__ import annotations

import asyncio
from typing import Any
from urllib.parse import urlparse

import httpx
from apify import Actor

from .analyzer import analyze_website_payload, normalize_url

USER_AGENT = (
    "Mozilla/5.0 (compatible; SiteIntelGeoAuditor/1.0; +https://apify.com/store)"
)


async def fetch_text_if_ok(client: httpx.AsyncClient, url: str) -> str | None:
    """Return response body text if HTTP 200 and non-empty, else None."""
    try:
        resp = await client.get(url, follow_redirects=True)
        if resp.status_code == 200 and resp.text.strip():
            return resp.text
    except Exception:
        return None
    return None


async def audit_single_url(
    client: httpx.AsyncClient,
    raw_url: str,
    *,
    check_ai_files: bool,
    extract_contacts: bool,
    include_markdown: bool,
    max_markdown_chars: int,
) -> dict[str, Any]:
    """Fetch a website and its optional AI/SEO files and return the structured audit."""
    url = normalize_url(raw_url)
    if not url:
        return {"requestedUrl": raw_url, "error": "Invalid or empty URL"}

    try:
        resp = await client.get(url, follow_redirects=True)
        final_url = str(resp.url)
        html = resp.text
        headers = dict(resp.headers)
        status_code = resp.status_code
    except Exception as exc:
        return {
            "requestedUrl": raw_url,
            "normalizedUrl": url,
            "error": f"Request failed: {type(exc).__name__}: {exc}",
        }

    llms_txt_exists = False
    llms_full_txt_exists = False
    robots_txt: str | None = None
    sitemap_xml_exists = False

    if check_ai_files:
        parsed = urlparse(final_url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        llms_res, llms_full_res, robots_res, sitemap_res = await asyncio.gather(
            fetch_text_if_ok(client, f"{origin}/llms.txt"),
            fetch_text_if_ok(client, f"{origin}/llms-full.txt"),
            fetch_text_if_ok(client, f"{origin}/robots.txt"),
            fetch_text_if_ok(client, f"{origin}/sitemap.xml"),
        )
        llms_txt_exists = llms_res is not None
        llms_full_txt_exists = llms_full_res is not None
        robots_txt = robots_res
        sitemap_xml_exists = sitemap_res is not None

    return analyze_website_payload(
        requested_url=raw_url,
        final_url=final_url,
        status_code=status_code,
        html=html,
        headers=headers,
        llms_txt_exists=llms_txt_exists,
        llms_full_txt_exists=llms_full_txt_exists,
        robots_txt=robots_txt,
        sitemap_xml_exists=sitemap_xml_exists,
        extract_contacts=extract_contacts,
        include_markdown=include_markdown,
        max_markdown_chars=max_markdown_chars,
    )


async def main() -> None:
    async with Actor:
        actor_input = await Actor.get_input() or {}
        urls: list[str] = actor_input.get("urls") or []
        check_ai_files: bool = bool(actor_input.get("checkAiFiles", True))
        extract_contacts: bool = bool(actor_input.get("extractContacts", True))
        include_markdown: bool = bool(actor_input.get("includeMarkdownPreview", True))
        max_markdown_chars: int = int(actor_input.get("maxMarkdownChars", 2000))
        timeout_seconds: int = int(actor_input.get("timeoutSeconds", 15))
        max_concurrency: int = int(actor_input.get("maxConcurrency", 5))

        if not urls:
            Actor.log.warning("No URLs provided in input.")
            return

        Actor.log.info(f"Starting audit for {len(urls)} website(s)...")
        semaphore = asyncio.Semaphore(max(1, min(max_concurrency, 20)))
        stop_event = asyncio.Event()

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(timeout_seconds),
            headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml,*/*;q=0.8"},
        ) as client:

            async def worker(target_url: str) -> None:
                if stop_event.is_set():
                    return
                async with semaphore:
                    if stop_event.is_set():
                        return
                    result = await audit_single_url(
                        client,
                        target_url,
                        check_ai_files=check_ai_files,
                        extract_contacts=extract_contacts,
                        include_markdown=include_markdown,
                        max_markdown_chars=max_markdown_chars,
                    )
                    # Push dataset item and charge 1 'site-audited' event (Pay-Per-Event)
                    charge_result = await Actor.push_data(
                        result,
                        charged_event_name="site-audited",
                    )
                    if charge_result and charge_result.event_charge_limit_reached:
                        Actor.log.info(
                            "User max charge limit reached; stopping further website audits gracefully."
                        )
                        stop_event.set()

            await asyncio.gather(*(worker(u) for u in urls))

        Actor.log.info("Website AI-Readiness & Intelligence audit completed.")
