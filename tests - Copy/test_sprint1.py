"""
CareerOS - Sprint 1 + Sprint 1.1 Tests
"""

import sys
import os
import json
import tempfile
import time
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.models.job import Job
from backend.ranking.ranker import JobRanker
from backend.storage.json_store import JSONStore


# ─── Sprint 1 Tests (must still pass) ───────────────────────────────────────

def test_job_model():
    job = Job(
        title="Backend Developer Intern",
        company="ABC Tech",
        location="Mumbai",
        remote=True,
        skills=["Python", "Node.js"],
        stipend=20000,
        source="Internshala",
        url="https://internshala.com/test"
    )
    assert job.title == "Backend Developer Intern"
    assert job.unique_key() == "abc tech|backend developer intern|mumbai"
    print("✅ Job model test passed")


def test_ranking():
    ranker = JobRanker(
        preferred_skills=["python", "node.js"],
        preferred_location="mumbai"
    )
    job = Job(
        title="Python Developer",
        company="Test Co",
        location="Mumbai",
        remote=True,
        skills=["Python", "Node.js"],
        stipend=25000,
        source="Internshala",
        url="https://test.com"
    )
    score = ranker.score(job)
    assert 0 <= score <= 100
    print(f"✅ Ranking test passed — Score: {score}")


def test_duplicate_key():
    job1 = Job(title="Dev Intern", company="XYZ", location="Delhi",
               source="Internshala", url="https://test.com")
    job2 = Job(title="dev intern", company="xyz", location="delhi",
               source="Internshala", url="https://test2.com")
    assert job1.unique_key() == job2.unique_key()
    print("✅ Duplicate key test passed")


# ─── Sprint 1.1 Tests ────────────────────────────────────────────────────────

def test_invalid_json_recovery():
    """Corrupted JSON should be detected and reset, not crash."""
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w") as f:
        f.write("{this is not valid json!!!}")
        tmp_path = Path(f.name)

    store = JSONStore(path=tmp_path)
    # After corrupt read, store should auto-reset
    status = store.get_status()
    assert status.get("total", 0) == 0
    tmp_path.unlink(missing_ok=True)
    print("✅ Invalid JSON recovery test passed")


def test_duplicate_prevention_in_store():
    """Same job saved twice should not create duplicate entries."""
    with tempfile.TemporaryDirectory() as tmpdir:
        store = JSONStore(path=Path(tmpdir) / "jobs.json")

        job = Job(
            title="Python Intern",
            company="TechCorp",
            location="Mumbai",
            source="Internshala",
            url="https://internshala.com/job/1"
        )

        result1 = store.save_jobs([job])
        result2 = store.save_jobs([job])

        assert result1["added"] == 1
        assert result2["added"] == 0
        assert result2["updated"] == 1
        assert result2["total"] == 1
        print("✅ Duplicate prevention in store test passed")


def test_invalid_job_skipped():
    """Job with missing required fields should be skipped, not crash."""
    with tempfile.TemporaryDirectory() as tmpdir:
        store = JSONStore(path=Path(tmpdir) / "jobs.json")

        good_job = Job(
            title="Valid Job",
            company="Good Co",
            location="Delhi",
            source="RemoteOK",
            url="https://remoteok.com/job/1"
        )

        # Manually craft an invalid dict to test store validation
        # (bypass Pydantic by testing _validate_job_dict directly)
        bad_dict = {
            "title": "",  # empty title
            "company": "Some Co",
            "location": "Mumbai",
            "source": "Internshala",
            "url": "https://internshala.com/job/2",
            "score": 50,
            "unique_key": "some co||mumbai"
        }

        assert store._validate_job_dict(bad_dict) is False

        result = store.save_jobs([good_job])
        assert result["added"] == 1
        print("✅ Invalid job skip test passed")


def test_bad_url_skipped():
    """Job with non-http URL should be flagged as invalid."""
    with tempfile.TemporaryDirectory() as tmpdir:
        store = JSONStore(path=Path(tmpdir) / "jobs.json")

        bad_dict = {
            "title": "Dev Intern",
            "company": "XYZ",
            "location": "Mumbai",
            "source": "Internshala",
            "url": "not-a-url",
            "score": 50,
            "unique_key": "xyz|dev intern|mumbai"
        }

        assert store._validate_job_dict(bad_dict) is False
        print("✅ Bad URL skip test passed")


def test_retry_logic():
    """HTTP utility should retry on failure and succeed on 3rd attempt."""
    import requests as req_module
    from backend.utils.http import get_with_retry

    attempt_count = {"n": 0}

    def mock_get(*args, **kwargs):
        attempt_count["n"] += 1
        if attempt_count["n"] < 3:
            raise req_module.ConnectionError("Simulated network failure")
        resp = MagicMock()
        resp.status_code = 200
        return resp

    with patch("backend.utils.http.requests.get", side_effect=mock_get):
        with patch("backend.utils.http.time.sleep"):
            result = get_with_retry("https://example.com", headers={}, timeout=5)

    assert result is not None
    assert attempt_count["n"] == 3
    print("✅ Retry logic test passed (succeeded on attempt 3)")


def test_retry_exhausted():
    """HTTP utility should return None after all retries fail."""
    import requests as req_module
    from backend.utils.http import get_with_retry

    with patch("backend.utils.http.requests.get", side_effect=req_module.ConnectionError("Always fails")):
        with patch("backend.utils.http.time.sleep"):
            result = get_with_retry("https://example.com", headers={}, timeout=5, retries=3)

    assert result is None
    print("✅ Retry exhausted test passed (returns None after 3 failures)")


def test_cli_help():
    """CLI --help should exit with code 0."""
    import subprocess
    result = subprocess.run(
        [sys.executable, "main.py", "--help"],
        capture_output=True,
        text=True,
        cwd=os.path.join(os.path.dirname(__file__), "..")
    )
    assert result.returncode == 0
    assert "fetch" in result.stdout
    assert "rank" in result.stdout
    print("✅ CLI --help test passed")


def test_cli_no_command():
    """CLI with no command should show help and exit 0."""
    import subprocess
    result = subprocess.run(
        [sys.executable, "main.py"],
        capture_output=True,
        text=True,
        cwd=os.path.join(os.path.dirname(__file__), "..")
    )
    assert result.returncode == 0
    print("✅ CLI no-command test passed")


def test_store_structure_validation():
    """JSONStore should detect and reset invalid structure."""
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w") as f:
        json.dump({"wrong_key": []}, f)
        tmp_path = Path(f.name)

    store = JSONStore(path=tmp_path)
    data = store._read()
    assert "jobs" in data
    assert "meta" in data
    tmp_path.unlink(missing_ok=True)
    print("✅ Store structure validation test passed")


# ─── Runner ──────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\n" + "="*55)
    print("  CareerOS — Sprint 1 + 1.1 Test Suite")
    print("="*55 + "\n")

    # Sprint 1 (must still pass)
    print("[ Sprint 1 Tests ]")
    test_job_model()
    test_ranking()
    test_duplicate_key()

    print("\n[ Sprint 1.1 Tests ]")
    test_invalid_json_recovery()
    test_duplicate_prevention_in_store()
    test_invalid_job_skipped()
    test_bad_url_skipped()
    test_retry_logic()
    test_retry_exhausted()
    test_cli_help()
    test_cli_no_command()
    test_store_structure_validation()

    print("\n" + "="*55)
    print("  🎉 All tests passed!")
    print("="*55 + "\n")


# ─── Sprint 1.2 Tests ────────────────────────────────────────────────────────

def test_internshala_new_selectors():
    """
    Simulate current Internshala HTML structure and verify
    new selectors extract title, company, location, skills, stipend.
    """
    from bs4 import BeautifulSoup
    from backend.connectors.internshala import InternshalaConnector

    # Real HTML structure from Internshala (June 2026)
    sample_html = """
    <div class="container-fluid individual_internship"
         data-href="/internship/detail/python-developer-internship-at-test-co123"
         id="individual_internship_123" internshipid="123">
      <div class="internship_meta">
        <div class="internship-heading-container">
          <div class="company generic_company">
            <div class="generic_container">
              <h2 class="job-internship-name">
                <a class="job-title-href"
                   href="/internship/detail/python-developer-internship-at-test-co123"
                   target="_blank">Python Developer</a>
              </h2>
            </div>
            <div class="heading_6 company_name">
              <div class="company_and_premium">
                <p class="company-name">Test Company</p>
              </div>
            </div>
          </div>
        </div>
        <div class="individual_internship_details">
          <div class="detail-row-1">
            <div class="row-1-item locations">
              <i class="ic-16-map-pin"></i>
              <span><a>Mumbai</a></span>
            </div>
            <div class="row-1-item">
              <span class="stipend">&#8377; 15,000 - 20,000 /month</span>
            </div>
          </div>
          <div class="job_skills">
            <div class="skill_container">
              <div class="job_skill">Python</div>
            </div>
            <div class="skill_container">
              <div class="job_skill">Django</div>
            </div>
            <div class="skill_container">
              <div class="job_skill">REST API</div>
            </div>
          </div>
        </div>
      </div>
    </div>
    """

    soup = BeautifulSoup(sample_html, "lxml")
    listing = soup.select_one(".individual_internship")

    connector = InternshalaConnector()
    raw = connector._extract(listing)

    assert raw is not None,             "Extract returned None"
    assert raw["title"]   == "Python Developer",  f"Title wrong: {raw['title']}"
    assert raw["company"] == "Test Company",       f"Company wrong: {raw['company']}"
    assert raw["location"] == "Mumbai",            f"Location wrong: {raw['location']}"
    assert raw["stipend"]  == 15000.0,             f"Stipend wrong: {raw['stipend']}"
    assert "Python"  in raw["skills"],             f"Skills wrong: {raw['skills']}"
    assert "Django"  in raw["skills"],             f"Skills wrong: {raw['skills']}"
    assert "internshala.com" in raw["url"],        f"URL wrong: {raw['url']}"
    assert raw["remote"] == False,                 "Should not be remote"

    print(f"✅ Internshala new selectors test passed")
    print(f"   Title: {raw['title']} | Company: {raw['company']}")
    print(f"   Location: {raw['location']} | Stipend: ₹{raw['stipend']:,.0f}")
    print(f"   Skills: {raw['skills']} | URL: {raw['url'][:50]}")


def test_internshala_wfh_detection():
    """Work from home listings should set remote=True."""
    from bs4 import BeautifulSoup
    from backend.connectors.internshala import InternshalaConnector

    sample_html = """
    <div class="individual_internship" data-href="/internship/detail/test">
      <h2 class="job-internship-name"><a class="job-title-href">Backend Intern</a></h2>
      <p class="company-name">Remote Corp</p>
      <div class="locations"><span><a>Work From Home</a></span></div>
      <span class="stipend">&#8377; 10,000 /month</span>
    </div>
    """
    soup = BeautifulSoup(sample_html, "lxml")
    listing = soup.select_one(".individual_internship")

    connector = InternshalaConnector()
    raw = connector._extract(listing)

    assert raw is not None
    assert raw["remote"] == True, f"Expected remote=True, got {raw['remote']}"
    print("✅ Internshala WFH detection test passed")


def test_internshala_missing_fields_skipped():
    """Listing with no title or company should return None."""
    from bs4 import BeautifulSoup
    from backend.connectors.internshala import InternshalaConnector

    sample_html = """
    <div class="individual_internship" data-href="/internship/detail/test">
      <span class="stipend">&#8377; 5,000 /month</span>
    </div>
    """
    soup = BeautifulSoup(sample_html, "lxml")
    listing = soup.select_one(".individual_internship")

    connector = InternshalaConnector()
    raw = connector._extract(listing)

    assert raw is None, f"Expected None for missing title/company, got: {raw}"
    print("✅ Internshala missing fields skip test passed")


def test_internshala_stipend_parsing():
    """Stipend parser should extract lower bound from range."""
    from backend.connectors.internshala import InternshalaConnector
    c = InternshalaConnector()

    assert c._parse_stipend("₹ 2,000 - 5,000 /month") == 2000.0
    assert c._parse_stipend("₹ 15,000 /month")        == 15000.0
    assert c._parse_stipend("Unpaid")                   is None
    assert c._parse_stipend("")                         is None
    print("✅ Internshala stipend parsing test passed")


if __name__ == "__main__":
    # Re-run all including 1.2
    print("\n" + "="*55)
    print("  CareerOS — Sprint 1 + 1.1 + 1.2 Test Suite")
    print("="*55 + "\n")

    print("[ Sprint 1 Tests ]")
    test_job_model()
    test_ranking()
    test_duplicate_key()

    print("\n[ Sprint 1.1 Tests ]")
    test_invalid_json_recovery()
    test_duplicate_prevention_in_store()
    test_invalid_job_skipped()
    test_bad_url_skipped()
    test_retry_logic()
    test_retry_exhausted()
    test_cli_help()
    test_cli_no_command()
    test_store_structure_validation()

    print("\n[ Sprint 1.2 Tests ]")
    test_internshala_new_selectors()
    test_internshala_wfh_detection()
    test_internshala_missing_fields_skipped()
    test_internshala_stipend_parsing()

    print("\n" + "="*55)
    print("  🎉 All tests passed!")
    print("="*55 + "\n")
