import asyncio
import logging
import httpx
from typing import Tuple, Optional
from .config import settings

logger = logging.getLogger("sr_common.local_scraper")

# Shared Headers
MAIN_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive"
}

# Shared semaphore to limit local browser usage
BROWSER_SEMAPHORE = asyncio.Semaphore(5) # Default to 5 concurrent browser tasks

async def fetch_page_local(browser, url: str) -> Tuple[Optional[str], int, str]:
    """
    4-Tier Local Scraping Waterfall:
    Tier 0: HTTPX
    Tier 1: Scrapling (Request)
    Tier 2: Camoufox (Browser)
    Tier 3: StealthyFetcher (Playwright)
    """
    logger.info(f"LOCAL FETCH START: {url}")
    
    # --- TIER 0: BASIC HTTPX ---
    try:
        logger.debug(f"TIER 0: Basic HTTPX for {url}")
        async with httpx.AsyncClient(verify=False, follow_redirects=True, timeout=30) as client:
            resp = await client.get(url, headers=MAIN_HEADERS)
            if resp.status_code == 200:
                content = resp.text
                if "sgcaptcha" not in content.lower() and len(content) > 1000:
                    logger.info(f"TIER 0 SUCCESS: {url}")
                    return content, 200, "Success"
    except Exception as e:
        logger.debug(f"TIER 0 ERR: {url} | {e}")

    # --- TIER 1: SCRAPLING ---
    try:
        from scrapling import Fetcher
        logger.debug(f"TIER 1: Scrapling for {url}")
        s_fetcher = Fetcher()
        s_resp = s_fetcher.get(url)
        if s_resp.status == 200:
            content = s_resp.text
            if "sgcaptcha" not in content.lower() and len(content) > 1000:
                logger.info(f"TIER 1 SUCCESS: {url}")
                return content, 200, "Success"
    except Exception as e:
        logger.debug(f"TIER 1 ERR: {url} | {e}")

    # --- TIER 2: CAMOUFOX ---
    if browser:
        for attempt in range(2):
            context = None
            try:
                async with BROWSER_SEMAPHORE:
                    logger.debug(f"TIER 2: Camoufox for {url} (att {attempt+1})")
                    context = await browser.new_context(ignore_https_errors=True)
                    page = await context.new_page()
                    
                    # Media blocking
                    async def block_media(route):
                        if route.request.resource_type in ["image", "media", "font"]:
                            await route.abort()
                        else:
                            await route.continue_()
                    await page.route("**/*", block_media)
                    
                    response = await page.goto(url, wait_until="domcontentloaded", timeout=60000)
                    if response and response.status == 200:
                        await asyncio.sleep(2)
                        content = await page.content()
                        if "sgcaptcha" not in content.lower() and len(content) > 500:
                            logger.info(f"TIER 2 SUCCESS: {url}")
                            return content, 200, "Success"
                    break
            except Exception as e:
                logger.debug(f"TIER 2 ERR: {url} | {e}")
            finally:
                if context: await context.close()

    # --- TIER 3: SCRAPLING STEALTH ---
    try:
        async with BROWSER_SEMAPHORE:
            from scrapling import StealthyFetcher
            logger.debug(f"TIER 3: Scrapling Stealth for {url}")
            s_resp = await StealthyFetcher.async_fetch(url, headless=True, timeout=60000)
            if s_resp.status == 200:
                content = s_resp.text
                if "sgcaptcha" not in content.lower():
                    logger.info(f"TIER 3 SUCCESS: {url}")
                    return content, 200, "Success"
    except Exception as e:
        logger.debug(f"TIER 3 ERR: {url} | {e}")

    return None, 0, "Failed all local tiers"
