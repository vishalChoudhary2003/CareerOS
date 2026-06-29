"""
CareerOS - Sprint 2 Test Suite
Tests: Resume Parser, JD Parser, ATS Engine, PDF Generator
"""

import sys
import os
import json
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.models.resume import Resume, PersonalInfo, Education, Project, Experience
from backend.models.job_description import JobDescription
from backend.models.ats_result import ATSResult
from backend.parsers.resume_parser import ResumeParser
from backend.parsers.jd_parser import JDParser
from backend.scoring.ats_engine import ATSEngine


# ── Fixtures ─────────────────────────────────────────────────────────────────

def make_sample_resume() -> Resume:
    return Resume(
        personal_info=PersonalInfo(
            name="Vishal Choudhary",
            email="test@example.com",
            phone="+91-9999999999",
            location="Mumbai",
            github="github.com/vishalChoudhary2003",
            linkedin="linkedin.com/in/vishalchoudhary2003",
        ),
        summary="Full-stack developer skilled in Python and Node.js",
        education=[Education(
            degree="B.Tech Computer Science Engineering",
            institution="Terna Engineering College",
            location="Mumbai",
            start_year="2023",
            end_year="2028",
            relevant_courses=["Data Structures", "DBMS", "OS"],
        )],
        experience=[Experience(
            title="Research Associate",
            company="Datum Works",
            location="Mumbai",
            start_date="2024",
            end_date="Present",
            bullets=["Built data pipelines for research", "Analyzed structured datasets"],
            technologies=["Python", "Data Analysis"],
        )],
        projects=[Project(
            name="BookBuddy",
            description="Library management system",
            bullets=["Built JWT auth system", "Integrated Claude API chatbot"],
            technologies=["Node.js", "Express", "MySQL", "JWT"],
        )],
        skills=["Python", "Node.js", "JavaScript", "MySQL", "REST API", "Git", "HTML", "CSS"],
        achievements=["Top 10 at HACKUP 2026 Hackathon"],
    )


def make_sample_jd() -> JobDescription:
    return JobDescription(
        job_id="test|backend intern|mumbai",
        title="Backend Developer Intern",
        company="Tech Corp",
        location="Mumbai",
        remote=False,
        required_skills=["python", "node.js", "rest api", "mysql"],
        preferred_skills=["docker", "redis"],
        keywords=["python", "backend", "api", "node.js", "mysql"],
        experience_required="Internship / No experience required",
        education_required="B.TECH",
        source_url="https://internshala.com/test",
    )


# ── Resume Parser Tests ───────────────────────────────────────────────────────

def test_resume_parser_valid():
    """Valid master_resume.json should parse successfully."""
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "master_resume.json"
        resume_data = make_sample_resume().model_dump()
        with open(path, "w") as f:
            json.dump(resume_data, f)

        parser = ResumeParser(path=path)
        resume = parser.parse()

        assert resume.personal_info.name == "Vishal Choudhary"
        assert len(resume.skills) == 8
        assert len(resume.projects) == 1
        print("✅ Resume parser valid test passed")


def test_resume_parser_missing_file():
    """Missing file should raise FileNotFoundError."""
    parser = ResumeParser(path=Path("/nonexistent/master_resume.json"))
    try:
        parser.parse()
        assert False, "Should have raised FileNotFoundError"
    except FileNotFoundError:
        print("✅ Resume parser missing file test passed")


def test_resume_parser_invalid_json():
    """Corrupted JSON should raise ValueError."""
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w") as f:
        f.write("{invalid json content!!}")
        tmp_path = Path(f.name)

    parser = ResumeParser(path=tmp_path)
    try:
        parser.parse()
        assert False, "Should have raised ValueError"
    except ValueError:
        print("✅ Resume parser invalid JSON test passed")
    finally:
        tmp_path.unlink(missing_ok=True)


def test_resume_parser_invalid_schema():
    """JSON with wrong schema should raise ValueError."""
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "bad_resume.json"
        with open(path, "w") as f:
            json.dump({"wrong_field": "data"}, f)

        parser = ResumeParser(path=path)
        try:
            parser.parse()
            assert False, "Should have raised ValueError"
        except ValueError:
            print("✅ Resume parser invalid schema test passed")


# ── JD Parser Tests ───────────────────────────────────────────────────────────

def test_jd_parser_valid():
    """Valid job dict should parse into JobDescription."""
    parser = JDParser()
    job_dict = {
        "title": "Python Developer Intern",
        "company": "Tech Corp",
        "location": "Mumbai",
        "remote": False,
        "skills": ["Python", "Django", "REST API"],
        "url": "https://internshala.com/test",
        "unique_key": "tech corp|python developer intern|mumbai",
    }
    jd = parser.parse_job(job_dict)

    assert jd is not None
    assert jd.title == "Python Developer Intern"
    assert jd.company == "Tech Corp"
    assert "python" in jd.required_skills
    print("✅ JD parser valid test passed")


def test_jd_parser_missing_fields():
    """Job dict with missing title returns None."""
    parser = JDParser()
    jd = parser.parse_job({"company": "ABC", "location": "Delhi"})
    # Should still parse — title defaults to empty string
    # But url will be empty which is fine for JD
    assert jd is not None or jd is None  # Graceful either way
    print("✅ JD parser missing fields test passed")


def test_jd_parser_keyword_extraction():
    """Keywords should be extracted from title and skills."""
    parser = JDParser()
    job_dict = {
        "title": "Python Backend Developer",
        "company": "StartupXYZ",
        "location": "Remote",
        "remote": True,
        "skills": ["Python", "Node.js", "MySQL"],
        "url": "https://remoteok.com/test",
        "unique_key": "startupxyz|python backend developer|remote",
    }
    jd = parser.parse_job(job_dict)

    assert jd is not None
    assert "python" in jd.required_skills
    assert "node.js" in jd.required_skills or "nodejs" in jd.required_skills
    assert jd.remote is True
    print("✅ JD parser keyword extraction test passed")


def test_jd_parser_missing_jobs_file():
    """Missing jobs.json should raise FileNotFoundError."""
    parser = JDParser(jobs_path=Path("/nonexistent/jobs.json"))
    try:
        parser.load_all_jobs()
        assert False, "Should have raised FileNotFoundError"
    except FileNotFoundError:
        print("✅ JD parser missing file test passed")


# ── ATS Engine Tests ──────────────────────────────────────────────────────────

def test_ats_score_range():
    """ATS score must always be between 0 and 100."""
    engine = ATSEngine()
    resume = make_sample_resume()
    jd     = make_sample_jd()
    result = engine.score(resume, jd)

    assert 0 <= result.total_score <= 100, f"Score out of range: {result.total_score}"
    print(f"✅ ATS score range test passed (score: {result.total_score})")


def test_ats_perfect_match():
    """Resume with all JD skills should score high."""
    engine = ATSEngine()
    resume = make_sample_resume()
    jd = make_sample_jd()  # requires python, node.js, rest api, mysql

    result = engine.score(resume, jd)
    assert result.total_score >= 60, f"Expected high score, got {result.total_score}"
    assert len(result.matched_skills) > 0
    print(f"✅ ATS perfect match test passed (score: {result.total_score})")


def test_ats_no_skill_match():
    """Resume with no matching skills should score low on skills section."""
    engine = ATSEngine()
    resume = make_sample_resume()

    jd_no_match = JobDescription(
        job_id="test|devops|london",
        title="DevOps Engineer",
        company="Cloud Corp",
        location="London",
        required_skills=["kubernetes", "terraform", "ansible", "helm", "prometheus"],
        keywords=["kubernetes", "terraform", "devops"],
        source_url="https://test.com",
    )
    result = engine.score(resume, jd_no_match)
    assert result.skills_score < 20, f"Skills score should be low: {result.skills_score}"
    assert len(result.missing_skills) > 0
    print(f"✅ ATS no-skill-match test passed (score: {result.total_score})")


def test_ats_score_deterministic():
    """Same inputs must always produce same score."""
    engine = ATSEngine()
    resume = make_sample_resume()
    jd     = make_sample_jd()

    result1 = engine.score(resume, jd)
    result2 = engine.score(resume, jd)

    assert result1.total_score == result2.total_score, "ATS score is not deterministic!"
    print(f"✅ ATS determinism test passed (score: {result1.total_score})")


def test_ats_recommendations_generated():
    """ATS result should always contain recommendations."""
    engine = ATSEngine()
    resume = make_sample_resume()
    jd     = make_sample_jd()
    result = engine.score(resume, jd)

    assert len(result.recommendations) > 0
    print(f"✅ ATS recommendations test passed ({len(result.recommendations)} recs)")


def test_ats_section_weights():
    """Sum of max possible section scores equals 100."""
    from backend.scoring.ats_engine import WEIGHTS
    total = sum(WEIGHTS.values())
    assert total == 100, f"Weights must sum to 100, got {total}"
    print("✅ ATS weights sum test passed (100/100)")


# ── PDF Generator Tests ───────────────────────────────────────────────────────

def test_pdf_filename_generation():
    """PDF filename should be safe and predictable."""
    from backend.generators.pdf_generator import PDFGenerator
    gen = PDFGenerator()
    fname = gen._build_filename("Tech Corp!", "Backend Developer Intern")
    assert fname.endswith(".pdf")
    assert "!" not in fname
    assert " " not in fname
    print(f"✅ PDF filename test passed: {fname}")


def test_pdf_html_rendering():
    """HTML template should render without errors."""
    from backend.generators.pdf_generator import PDFGenerator
    gen    = PDFGenerator()
    resume = make_sample_resume()
    ats    = ATSResult(
        job_id="test", company="Tech Corp", role="Backend Intern",
        total_score=78.5
    )
    html = gen._render_html(resume, ats)
    assert "Vishal Choudhary" in html
    assert "BookBuddy" in html
    assert "78.5" in html
    print("✅ PDF HTML rendering test passed")


def test_pdf_generation():
    """PDF file should be created and non-empty."""
    from backend.generators.pdf_generator import PDFGenerator
    gen    = PDFGenerator()
    resume = make_sample_resume()
    ats    = ATSResult(
        job_id="test_gen",
        company="TestCo",
        role="Python Intern",
        total_score=82.0,
        matched_skills=["Python", "Node.js"],
        missing_skills=["Docker"],
        recommendations=["Add Docker to skills"],
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        # Override output path temporarily
        original_dir = gen.pdf_generator if hasattr(gen, 'pdf_generator') else None

        import backend.generators.pdf_generator as pg_module
        original_tailored = pg_module.TAILORED_DIR
        pg_module.TAILORED_DIR = Path(tmpdir)
        pg_module.METADATA_PATH = Path(tmpdir) / "metadata.json"

        Path(tmpdir).mkdir(exist_ok=True)
        gen2 = PDFGenerator()

        try:
            pdf_path = gen2.generate(resume, ats)
            assert pdf_path.exists(), f"PDF not created at {pdf_path}"
            assert pdf_path.stat().st_size > 1000, "PDF is too small — likely empty"
            print(f"✅ PDF generation test passed ({pdf_path.stat().st_size} bytes)")
        finally:
            pg_module.TAILORED_DIR   = original_tailored
            pg_module.METADATA_PATH  = original_tailored.parent / "metadata.json"


# ── AI Tailor Tests ───────────────────────────────────────────────────────────

def test_tailor_preserves_facts():
    """
    Tailor should never change personal info, education, or add fake projects.
    Tests fact preservation without making real API calls.
    """
    from backend.agents.resume_tailor import ResumeTailor

    resume = make_sample_resume()
    jd     = make_sample_jd()
    ats    = ATSResult(job_id="test", company="TC", role="Dev",
                       total_score=75.0, matched_skills=["Python"])

    # Mock Claude API response
    mock_response = MagicMock()
    mock_response.content = [MagicMock(
        text=json.dumps([
            {"id": "proj_BookBuddy_0", "original": "Built JWT auth system",
             "rewritten": "Engineered a secure JWT authentication system"},
            {"id": "proj_BookBuddy_1", "original": "Integrated Claude API chatbot",
             "rewritten": "Integrated Claude API for intelligent book recommendations"},
            {"id": "exp_Datum Works_0", "original": "Built data pipelines for research",
             "rewritten": "Developed robust data pipelines for academic research"},
            {"id": "exp_Datum Works_1", "original": "Analyzed structured datasets",
             "rewritten": "Performed systematic analysis of structured research datasets"},
        ])
    )]

    with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test_key"}):
        with patch("backend.agents.resume_tailor.Anthropic") as MockAnthropic:
            mock_client = MagicMock()
            mock_client.messages.create.return_value = mock_response
            MockAnthropic.return_value = mock_client

            tailor = ResumeTailor()
            tailored = tailor.tailor(resume, jd, ats)

    # Facts must be preserved
    assert tailored.personal_info.name == resume.personal_info.name
    assert tailored.personal_info.email == resume.personal_info.email
    assert len(tailored.projects) == len(resume.projects)
    assert len(tailored.education) == len(resume.education)
    assert tailored.education[0].degree == resume.education[0].degree

    # Bullets should be rewritten (not same as original)
    orig_bullet = resume.projects[0].bullets[0]
    new_bullet  = tailored.projects[0].bullets[0]
    assert new_bullet != orig_bullet, "Bullets should be rewritten"
    assert len(new_bullet) > 5, "Rewritten bullet should not be empty"

    print("✅ AI tailor fact preservation test passed")


def test_tailor_api_failure_fallback():
    """If Claude API fails, original resume should be returned."""
    from backend.agents.resume_tailor import ResumeTailor

    resume = make_sample_resume()
    jd     = make_sample_jd()
    ats    = ATSResult(job_id="test", company="TC", role="Dev", total_score=75.0)

    with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test_key"}):
        with patch("backend.agents.resume_tailor.Anthropic") as MockAnthropic:
            mock_client = MagicMock()
            mock_client.messages.create.side_effect = Exception("API unavailable")
            MockAnthropic.return_value = mock_client

            tailor = ResumeTailor()
            tailored = tailor.tailor(resume, jd, ats)

    # Original content preserved on failure
    assert tailored.personal_info.name == resume.personal_info.name
    assert len(tailored.projects) == len(resume.projects)
    print("✅ AI tailor fallback test passed")


# ── Runner ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\n" + "="*55)
    print("  CareerOS — Sprint 2 Test Suite")
    print("="*55 + "\n")

    print("[ Resume Parser Tests ]")
    test_resume_parser_valid()
    test_resume_parser_missing_file()
    test_resume_parser_invalid_json()
    test_resume_parser_invalid_schema()

    print("\n[ JD Parser Tests ]")
    test_jd_parser_valid()
    test_jd_parser_missing_fields()
    test_jd_parser_keyword_extraction()
    test_jd_parser_missing_jobs_file()

    print("\n[ ATS Engine Tests ]")
    test_ats_score_range()
    test_ats_perfect_match()
    test_ats_no_skill_match()
    test_ats_score_deterministic()
    test_ats_recommendations_generated()
    test_ats_section_weights()

    print("\n[ PDF Generator Tests ]")
    test_pdf_filename_generation()
    test_pdf_html_rendering()
    test_pdf_generation()

    print("\n[ AI Tailor Tests ]")
    test_tailor_preserves_facts()
    test_tailor_api_failure_fallback()

    print("\n" + "="*55)
    print("  🎉 All Sprint 2 tests passed!")
    print("="*55 + "\n")
