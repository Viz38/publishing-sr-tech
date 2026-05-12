import asyncio
import httpx
import logging
from typing import List, Optional, Dict
from .config import settings
from .models import ScrapeResult

logger = logging.getLogger("sr_common.tech_scraper")

class TechScraperClient:
    """
    Wraps Tracxn's centralized web-scraper infrastructure.
    """
    def __init__(self, session: Optional[httpx.AsyncClient] = None):
        self._session = session
        self.headers = {
            "X-Request-Source": "Testing",
            "accessToken": settings.TECH_SCRAPER_ACCESS_TOKEN,
            "Content-Type": "application/json"
        }

    async def _get_session(self):
        if self._session is None:
            self._session = httpx.AsyncClient(timeout=settings.REQUEST_TIMEOUT)
        return self._session

    async def submit_url(self, url: str) -> Optional[str]:
        """Step 1: Submit URL to crawler infra."""
        if not settings.TECH_SCRAPER_SUBMIT_URL:
            logger.error("TECH_SCRAPER_SUBMIT_URL not configured")
            return None
        
        session = await self._get_session()
        try:
            resp = await session.post(
                settings.TECH_SCRAPER_SUBMIT_URL,
                headers=self.headers,
                json={"url": url}
            )
            if resp.status_code in (200, 201):
                data = resp.json()
                return data.get("jobId")
            else:
                logger.error(f"Submit failed ({resp.status_code}): {resp.text}")
        except Exception as e:
            logger.error(f"Submit exception: {e}")
        return None

    async def poll_job(self, job_id: str, url: str, is_index: bool = False) -> ScrapeResult:
        """Step 2: Poll jobId for status and S3 markdown URL."""
        if not settings.TECH_SCRAPER_TRACK_URL:
            return ScrapeResult(url=url, status="FAILED", error="Track URL missing")

        session = await self._get_session()
        attempts = 0
        while attempts < settings.TECH_SCRAPER_MAX_POLL_ATTEMPTS:
            try:
                resp = await session.post(
                    settings.TECH_SCRAPER_TRACK_URL,
                    headers=self.headers,
                    json={"jobId": job_id}
                )
                if resp.status_code == 200:
                    data = resp.json()
                    status = data.get("status", "UNKNOWN")
                    output = data.get("output", {})
                    
                    if status == "SUCCESS":
                        s3_url = output.get("markdown")
                        if s3_url:
                            markdown = await self.fetch_signed_content(s3_url)
                            return ScrapeResult(
                                status="SUCCESS",
                                url=url,
                                job_id=job_id,
                                s3_url=s3_url,
                                markdown=markdown,
                                is_index=is_index,
                                http_status=output.get("pageHttpStatus", 200)
                            )
                        else:
                            return ScrapeResult(url=url, status="FAILED", error="No markdown URL in success response")
                    
                    if status in ("FAILED", "ERROR"):
                        return ScrapeResult(url=url, status="FAILED", error=f"API reported {status}")
                    
                else:
                    logger.warning(f"Poll failed ({resp.status_code}) for {job_id}")
            except Exception as e:
                logger.error(f"Poll exception for {job_id}: {e}")
            
            await asyncio.sleep(settings.TECH_SCRAPER_POLL_INTERVAL)
            attempts += 1
        
        return ScrapeResult(url=url, status="TIMEOUT", job_id=job_id)

    async def fetch_signed_content(self, s3_url: str) -> str:
        """Step 3: Sign S3 URL and download markdown content."""
        if not settings.TECH_SCRAPER_SIGN_URL:
            return ""

        session = await self._get_session()
        try:
            # Sign the URL
            resp = await session.post(
                settings.TECH_SCRAPER_SIGN_URL,
                headers=self.headers,
                json={"url": s3_url}
            )
            if resp.status_code == 200:
                signed_url = resp.json().get("url")
                if signed_url:
                    # Fetch the content
                    content_resp = await session.get(signed_url)
                    if content_resp.status_code == 200:
                        return content_resp.text
            
        except Exception as e:
            logger.error(f"Fetch signed content error: {e}")
        return ""

    async def scrape_urls(self, urls: List[str], is_index_list: List[bool]) -> List[ScrapeResult]:
        """Orchestrate full submission and polling for a batch of URLs."""
        # 1. Submit all
        job_tasks = []
        for url in urls:
            job_tasks.append(self.submit_url(url))
        
        job_ids = await asyncio.gather(*job_tasks)
        
        # 2. Poll all valid jobs
        poll_tasks = []
        for i, job_id in enumerate(job_ids):
            if job_id:
                poll_tasks.append(self.poll_job(job_id, urls[i], is_index=is_index_list[i]))
            else:
                poll_tasks.append(asyncio.sleep(0, result=ScrapeResult(url=urls[i], status="FAILED", error="Job creation failed")))
        
        return await asyncio.gather(*poll_tasks)

    async def close(self):
        if self._session:
            await self._session.aclose()
            self._session = None
