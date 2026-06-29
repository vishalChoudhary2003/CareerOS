"""
CareerOS - Wellfound Connector
Sprint 1: Opportunity Discovery Engine

Note: Wellfound is JavaScript-heavy. This connector uses their
public job listings page. If scraping fails, it logs gracefully.
Deferred to Sprint 4: Full Wellfound API integration with auth.
"""

from bs4 import BeautifulSoup
from typing import Optional
from backend.connectors.base_connector import BaseConnector
from backend.models.job import Job
from backend.utils.logger import get_logger
from backend.utils.http import get_with_retry

logger = get_logger(__name__)

BASE_URL = "https://wellfound.com"
JOBS_URL = f"{BASE_URL}/jobs"


class WellfoundConnector(BaseConnector):

    def connect(self) -> bool:
        try:
            resp = get_with_retry(BASE_URL, headers=self.headers, timeout=self.timeout)
            return resp is not None and resp.status_code in [200, 403]
        except Exception as e:
            logger.error(f"Wellfound connect failed: {e}")
            return False

    def fetch_jobs(
        self,
        skills: Optional[list[str]] = None,
        location: Optional[str] = None,
        remote_only: bool = False,
    ) -> list[dict]:
        try:
            url = JOBS_URL
            if skills:
                url = f"{JOBS_URL}?q={'+'.join(skills[:2])}"

            logger.info(f"Wellfound fetching: {url}")
            resp = get_with_retry(url, headers=self.headers, timeout=self.timeout)

            if resp is None:
                logger.warning("Wellfound: No response received. Skipping.")
                return []

            if resp.status_code == 403:
                logger.warning("Wellfound blocked scraping (403). Skipping gracefully.")
                return []

            if resp.status_code != 200:
                logger.warning(f"Wellfound returned {resp.status_code}")
                return []

            soup = BeautifulSoup(resp.text, "lxml")
            listings = soup.select("[data-test='StartupResult']") or soup.select(".styles_component__job")

            if not listings:
                logger.warning("Wellfound: No listings found. Layout may have changed.")
                return []

            raw_jobs = []
            for listing in listings[:30]:
                raw = self._extract(listing)
                if raw:
                    raw_jobs.append(raw)

            logger.info(f"Wellfound found {len(raw_jobs)} jobs")
            return raw_jobs

        except Exception as e:
            logger.error(f"Wellfound fetch error: {e}")

        return []

    def _extract(self, listing) -> Optional[dict]:
        try:
            title_el = listing.select_one("h2") or listing.select_one(".role")
            company_el = listing.select_one("h3") or listing.select_one(".company")
            location_el = listing.select_one(".location") or listing.select_one("[class*='location']")
            link_el = listing.select_one("a[href]")

            title = title_el.get_text(strip=True) if title_el else None
            company = company_el.get_text(strip=True) if company_el else None

            if not title or not company:
                return None

            location_text = location_el.get_text(strip=True) if location_el else "USA"
            is_remote = "remote" in location_text.lower()

            href = link_el.get("href", "") if link_el else ""
            url = f"{BASE_URL}{href}" if href.startswith("/") else href

            return {
                "title": title,
                "company": company,
                "location": location_text,
                "remote": is_remote,
                "skills": [],
                "stipend": None,
                "url": url,
                "source": "Wellfound",
            }
        except Exception as e:
            logger.warning(f"Wellfound extract error: {e}")
            return None

    def normalize(self, raw_job: dict) -> Optional[Job]:
        try:
            return Job(
                title=raw_job.get("title", ""),
                company=raw_job.get("company", ""),
                location=raw_job.get("location", "USA"),
                remote=raw_job.get("remote", False),
                skills=raw_job.get("skills", []),
                stipend=raw_job.get("stipend"),
                source="Wellfound",
                url=raw_job.get("url", ""),
            )
        except Exception as e:
            logger.warning(f"Wellfound normalize error: {e}")
            return None
