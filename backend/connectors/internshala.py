"""
CareerOS - Internshala Connector
Sprint 1.2: Updated selectors based on current HTML structure (June 2026)

Selector changelog:
  OLD: .profile                    → NEW: h2.job-internship-name a
  OLD: .company_name               → NEW: p.company-name
  OLD: .location_link/.locations_strip → NEW: .locations span a
  OLD: .round_tabs                 → NEW: .job_skill
  OLD: a.view_detail_button        → NEW: data-href attribute on container
"""

from bs4 import BeautifulSoup
from typing import Optional
from backend.connectors.base_connector import BaseConnector
from backend.models.job import Job
from backend.utils.logger import get_logger
from backend.utils.http import get_with_retry

logger = get_logger(__name__)

BASE_URL = "https://internshala.com"
SEARCH_URL = f"{BASE_URL}/internships"


class InternshalaConnector(BaseConnector):

    def connect(self) -> bool:
        try:
            resp = get_with_retry(BASE_URL, headers=self.headers, timeout=self.timeout)
            return resp is not None and resp.status_code == 200
        except Exception as e:
            logger.error(f"Internshala connect failed: {e}")
            return False

    def fetch_jobs(
        self,
        skills: Optional[list[str]] = None,
        location: Optional[str] = None,
        remote_only: bool = False,
    ) -> list[dict]:
        raw_jobs = []

        try:
            # Build search URL
            if remote_only:
                url = f"{SEARCH_URL}/work-from-home"
            elif skills:
                skill_str = "-".join([s.lower().replace(" ", "-") for s in skills[:3]])
                url = f"{SEARCH_URL}/keywords-{skill_str}"
            elif location:
                url = f"{SEARCH_URL}/location-{location.lower()}"
            else:
                url = SEARCH_URL

            logger.info(f"Internshala fetching: {url}")
            resp = get_with_retry(url, headers=self.headers, timeout=self.timeout)

            if resp is None or resp.status_code != 200:
                logger.warning(f"Internshala fetch failed or returned non-200")
                return []

            soup = BeautifulSoup(resp.text, "lxml")
            listings = soup.select(".individual_internship")
            logger.info(f"Internshala found {len(listings)} listings")

            for listing in listings:
                try:
                    raw = self._extract(listing)
                    if raw:
                        raw_jobs.append(raw)
                except Exception as e:
                    logger.warning(f"Internshala extract error: {e}")
                    continue

        except Exception as e:
            logger.error(f"Internshala fetch error: {e}")

        return raw_jobs

    def _extract(self, listing) -> Optional[dict]:
        """
        Extract fields from a single listing element.
        Sprint 1.2: Updated selectors for current Internshala HTML (June 2026)
        """
        try:
            # ── Title ────────────────────────────────────────────────────────
            # New: <h2 class="job-internship-name"><a class="job-title-href">
            title_el = (
                listing.select_one("h2.job-internship-name a") or
                listing.select_one(".job-title-href") or
                listing.select_one("h2 a")
            )

            # ── Company ──────────────────────────────────────────────────────
            # New: <p class="company-name">
            company_el = (
                listing.select_one("p.company-name") or
                listing.select_one(".company-name") or
                listing.select_one(".company_name p")
            )

            title   = title_el.get_text(strip=True)   if title_el   else None
            company = company_el.get_text(strip=True)  if company_el else None

            if not title or not company:
                logger.debug(f"Skipping listing — missing title or company")
                return None

            # ── Location ─────────────────────────────────────────────────────
            # New: <div class="locations"><span><a>City</a></span></div>
            location_el = (
                listing.select_one(".locations span a") or
                listing.select_one(".locations span") or
                listing.select_one(".location_link") or
                listing.select_one(".locations_strip")
            )
            location_text = location_el.get_text(strip=True) if location_el else "India"
            is_remote = (
                "work from home" in location_text.lower() or
                "remote" in location_text.lower() or
                "wfh" in location_text.lower()
            )

            # ── Stipend ──────────────────────────────────────────────────────
            # Unchanged: <span class="stipend">
            stipend_el  = listing.select_one("span.stipend") or listing.select_one(".stipend")
            stipend_val = self._parse_stipend(stipend_el.get_text(strip=True)) if stipend_el else None

            # ── URL ──────────────────────────────────────────────────────────
            # New: data-href attribute on the container div
            href = (
                listing.get("data-href") or
                (listing.select_one(".job-title-href") or {}).get("href", "") or
                (listing.select_one("h2.job-internship-name a") or {}).get("href", "")
            )
            url = f"{BASE_URL}{href}" if href and href.startswith("/") else href

            # ── Skills ───────────────────────────────────────────────────────
            # New: <div class="job_skill">SkillName</div>
            skill_tags = listing.select(".job_skill")
            # Fallback: old selector
            if not skill_tags:
                skill_tags = listing.select(".round_tabs")
            skills = [tag.get_text(strip=True) for tag in skill_tags if tag.get_text(strip=True)]

            return {
                "title":    title,
                "company":  company,
                "location": location_text,
                "remote":   is_remote,
                "skills":   skills,
                "stipend":  stipend_val,
                "url":      url or f"{BASE_URL}/internships",
                "source":   "Internshala",
            }

        except Exception as e:
            logger.warning(f"Internshala _extract failed: {e}")
            return None

    def _parse_stipend(self, text: str) -> Optional[float]:
        """
        Parse stipend string to float (monthly INR).
        Handles: '₹ 2,000 - 5,000 /month' → 2000.0 (takes lower bound)
        """
        try:
            import re
            # Remove currency symbols and spaces
            cleaned = text.replace("₹", "").replace(",", "").strip()
            nums = re.findall(r"\d+", cleaned)
            if nums:
                return float(nums[0])   # Take lower bound if range
        except Exception:
            pass
        return None

    def normalize(self, raw_job: dict) -> Optional[Job]:
        try:
            return Job(
                title    = raw_job.get("title",    ""),
                company  = raw_job.get("company",  ""),
                location = raw_job.get("location", "India"),
                remote   = raw_job.get("remote",   False),
                skills   = raw_job.get("skills",   []),
                stipend  = raw_job.get("stipend"),
                source   = "Internshala",
                url      = raw_job.get("url",      ""),
            )
        except Exception as e:
            logger.warning(f"Internshala normalize error: {e}")
            return None
