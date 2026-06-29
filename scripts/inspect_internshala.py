"""
CareerOS - Sprint 1.2 Diagnostic Tool
Run this on your machine to inspect Internshala's current HTML structure.

Usage:
    python scripts/inspect_internshala.py
"""

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

URL = "https://internshala.com/internships/keywords-python"

print(f"\nFetching: {URL}\n")
resp = requests.get(URL, headers=HEADERS, timeout=20)
print(f"Status: {resp.status_code}")
print(f"Content length: {len(resp.text)}\n")

soup = BeautifulSoup(resp.text, "lxml")

# ── Test old selectors ──────────────────────────────────────────────────────
print("=" * 60)
print("OLD SELECTORS (Sprint 1)")
print("=" * 60)
old_listings = soup.select(".individual_internship")
print(f".individual_internship     → {len(old_listings)} found")

if old_listings:
    first = old_listings[0]
    print(f"  .profile               → {first.select_one('.profile')}")
    print(f"  .company_name          → {first.select_one('.company_name')}")
    print(f"  .location_link         → {first.select_one('.location_link')}")
    print(f"  .stipend               → {first.select_one('.stipend')}")
    print(f"  .round_tabs            → {len(first.select('.round_tabs'))} found")

# ── Discover new structure ──────────────────────────────────────────────────
print("\n" + "=" * 60)
print("NEW STRUCTURE DISCOVERY")
print("=" * 60)

# Common container patterns
patterns = [
    ".internship_meta",
    ".internship-listing",
    "[id^='internshiplist']",
    ".internship_list_container",
    "#internship_list",
    ".container-fluid .row",
    "div[class*='internship']",
    "div[class*='listing']",
    "div[class*='card']",
    ".individual-internship",
    "article",
]

for pat in patterns:
    found = soup.select(pat)
    if found:
        print(f"  {pat:<40} → {len(found)} found")

# ── Print first listing's HTML ──────────────────────────────────────────────
print("\n" + "=" * 60)
print("FIRST .individual_internship HTML (first 2000 chars)")
print("=" * 60)
listings = soup.select(".individual_internship")
if listings:
    print(listings[0].prettify()[:2000])
else:
    print("No .individual_internship found!")
    # Try to find any job card
    print("\nSearching for any div with job-like content...")
    all_divs = soup.find_all("div", class_=True)
    job_divs = [d for d in all_divs if any(
        kw in " ".join(d.get("class", [])).lower()
        for kw in ["intern", "job", "listing", "card", "position"]
    )]
    print(f"Found {len(job_divs)} potentially relevant divs")
    if job_divs:
        print("\nFirst relevant div classes:", job_divs[0].get("class"))
        print(job_divs[0].prettify()[:1500])

# ── Save full HTML ──────────────────────────────────────────────────────────
with open("internshala_debug.html", "w", encoding="utf-8") as f:
    f.write(resp.text)
print(f"\n✅ Full HTML saved to: internshala_debug.html")
print("   Open this file in browser or text editor to inspect manually.\n")
