"""
CareerOS - PDF Generator
Sprint 2: Resume Intelligence

Flow: Resume model → Jinja2 HTML → WeasyPrint → PDF
"""

import json
import re
from pathlib import Path
from datetime import datetime
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML, CSS
from backend.models.resume import Resume
from backend.models.ats_result import ATSResult
from backend.utils.logger import get_logger

logger = get_logger(__name__)

TEMPLATES_DIR  = Path(__file__).parent / "templates"
STYLES_DIR     = Path(__file__).parent / "styles"
TAILORED_DIR   = Path(__file__).parent.parent / "storage" / "tailored"
METADATA_PATH  = Path(__file__).parent.parent / "storage" / "metadata.json"


class PDFGenerator:

    def __init__(self):
        TAILORED_DIR.mkdir(parents=True, exist_ok=True)
        self.env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))

    def generate(self, resume: Resume, ats_result: ATSResult) -> Path:
        """
        Generate a tailored resume PDF.
        Returns path to generated PDF.
        Never overwrites master_resume.json.
        """
        filename   = self._build_filename(ats_result.company, ats_result.role)
        output_path = TAILORED_DIR / filename

        logger.info(f"Generating PDF: {filename}")

        # Render HTML
        html_content = self._render_html(resume, ats_result)

        # Generate PDF via WeasyPrint
        css_path = STYLES_DIR / "resume.css"
        HTML(string=html_content).write_pdf(
            str(output_path),
            stylesheets=[CSS(filename=str(css_path))]
        )

        # Update metadata
        self._update_metadata(ats_result, output_path)

        logger.info(f"PDF saved: {output_path}")
        return output_path

    def _render_html(self, resume: Resume, ats_result: ATSResult) -> str:
        """Render resume HTML using Jinja2 template."""
        template = self.env.get_template("resume.html")
        css_path = str(STYLES_DIR / "resume.css")

        return template.render(
            resume=resume,
            ats_score=f"{ats_result.total_score:.1f}",
            generated_at=datetime.now().strftime("%d %b %Y %H:%M"),
            css_path=css_path,
        )

    def _build_filename(self, company: str, role: str) -> str:
        """Build safe filename from company and role."""
        def safe(s: str) -> str:
            s = re.sub(r"[^a-zA-Z0-9\s]", "", s)
            return s.strip().replace(" ", "_")[:30]

        return f"{safe(company)}_{safe(role)}.pdf"

    def _update_metadata(self, ats_result: ATSResult, pdf_path: Path):
        """
        Update metadata.json with new entry.
        Creates file if not exists.
        """
        try:
            if METADATA_PATH.exists():
                with open(METADATA_PATH, "r", encoding="utf-8") as f:
                    metadata = json.load(f)
                if not isinstance(metadata, list):
                    metadata = []
            else:
                metadata = []

            entry = {
                "job_id":       ats_result.job_id,
                "company":      ats_result.company,
                "role":         ats_result.role,
                "ats_score":    ats_result.total_score,
                "resume_pdf":   str(pdf_path),
                "generated_at": datetime.now().isoformat(),
            }

            # Update existing or append
            existing_ids = [m.get("job_id") for m in metadata]
            if ats_result.job_id in existing_ids:
                idx = existing_ids.index(ats_result.job_id)
                metadata[idx] = entry
            else:
                metadata.append(entry)

            with open(METADATA_PATH, "w", encoding="utf-8") as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)

            logger.info(f"Metadata updated: {ats_result.job_id}")

        except Exception as e:
            logger.error(f"Metadata update failed: {e}")
