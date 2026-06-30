# CareerOS 🚀
### AI-Powered Career Operating System
**Sprint 1 — Opportunity Discovery Engine**

---

## What This Does

Automatically fetches internships and jobs from multiple sources, normalizes them into a standard format, ranks them by relevance, and stores them locally as JSON.

**Sources supported:**
- **Internshala** — Indian internship listings
- **RemoteOK** — Remote jobs via public API
- **Wellfound** — Startup jobs

---

## Installation

### 1. Prerequisites
- Python 3.13.5
- Windows 11 / macOS / Linux
- Git

### 2. Clone the repo
```bash
git clone https://github.com/vishalChoudhary2003/CareerOS
cd CareerOS
```

### 3. Create virtual environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 4. Install dependencies
```bash
pip install -r requirements.txt
```

### 5. Setup environment
```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

### 6. Setup config
```bash
# Windows
copy backend\config\config.yaml.example backend\config\config.yaml

# macOS / Linux
cp backend/config/config.yaml.example backend/config/config.yaml
```

Edit `backend/config/config.yaml` to set your preferred skills and location.

---

## CLI Commands

### Fetch jobs
```bash
python main.py fetch
python main.py fetch --skill Python "Node.js" --location Mumbai
python main.py fetch --remote
python main.py fetch --source internshala
```

### View ranked jobs
```bash
python main.py rank
python main.py rank --limit 10
python main.py rank --remote --min-stipend 10000
python main.py rank --skill Python
```

### Export to JSON
```bash
python main.py export
python main.py export --output results.json
```

### Check status
```bash
python main.py status
```

### Help
```bash
python main.py --help
python main.py fetch --help
python main.py rank --help
```

---

## Example Output

```
╭─────────────────────────────────────────────╮
│  CareerOS — AI-Powered Career OS (Sprint 1) │
╰─────────────────────────────────────────────╯
Fetching jobs...

✅ Fetch Complete
   Fetched  : 47 jobs
   New      : +31
   Updated  : ~12
   Total    : 43 stored

Run 'python main.py rank' to view results.
```

```
┌─────────────────────────── 🏆 Top 10 Jobs ───────────────────────────┐
│ Score │ Title              │ Company     │ Location │ Stipend  │ Source     │
│ 91    │ Python Developer   │ ABC Tech    │ Mumbai   │ Rs.25,000│ Internshala│
│ 84    │ Backend Intern     │ XYZ Labs    │ Remote   │ N/A      │ RemoteOK   │
│ 76    │ Node.js Developer  │ StartupCo   │ Mumbai   │ Rs.15,000│ Internshala│
└──────────────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
CareerOS/
├── main.py                          # Entry point
├── requirements.txt                 # Pinned dependencies
├── .env.example                     # Environment template
├── README.md
│
├── backend/
│   ├── cli.py                       # CLI interface (Rich)
│   ├── config/
│   │   ├── config.py                # Config loader
│   │   ├── config.yaml              # Your settings (gitignored)
│   │   └── config.yaml.example      # Settings template
│   ├── connectors/
│   │   ├── base_connector.py        # Abstract base class
│   │   ├── internshala.py           # Internshala scraper
│   │   ├── remoteok.py              # RemoteOK API connector
│   │   └── wellfound.py             # Wellfound scraper
│   ├── core/
│   │   └── engine.py                # Main orchestrator
│   ├── models/
│   │   └── job.py                   # Job data model (Pydantic)
│   ├── ranking/
│   │   └── ranker.py                # Scoring algorithm
│   ├── storage/
│   │   └── json_store.py            # JSON persistence
│   └── utils/
│       ├── logger.py                # Daily log files
│       └── http.py                  # Retry + backoff HTTP
│
├── data/
│   └── jobs.json                    # Local job storage (gitignored)
│
├── docs/                            # Documentation
├── tests/
│   └── test_sprint1.py              # Sprint 1 tests
└── scripts/
```

---

## Ranking Algorithm

| Factor | Weight | How it works |
|--------|--------|--------------|
| Skills Match | 40% | % of your preferred skills found in listing |
| Stipend | 20% | Relative to Rs.30,000 benchmark |
| Location Match | 20% | Exact city match |
| Remote Bonus | 10% | +10 if remote job |
| Fresh Posting | 10% | Newer posts score higher |

**Total score: 0–100**

---

## Troubleshooting

**`ModuleNotFoundError`**
```bash
# Make sure venv is activated
venv\Scripts\activate   # Windows
pip install -r requirements.txt
```

**`No jobs found after fetch`**
- Check your internet connection
- Try without filters: `python main.py fetch`
- Check `backend/logs/` for error details

**`config.yaml not found`**
```bash
copy backend\config\config.yaml.example backend\config\config.yaml
```

**Wellfound returns 0 jobs**
- Normal — Wellfound blocks scrapers. Sprint 4 will add proper API support.

---

## Sprint Roadmap

| Sprint | Feature | Status |
|--------|---------|--------|
| 1 | Opportunity Discovery Engine | ✅ Complete |
| 2 | Resume Intelligence | 🔜 Next |
| 3 | Email Intelligence | 🔜 |
| 4 | GitHub Intelligence | 🔜 |
| 5 | Memory Engine | 🔜 |
| 6 | Dashboard | 🔜 |
| 7 | AI Agent System | 🔜 |
| 8 | Notifications | 🔜 |
| 9 | Analytics | 🔜 |
| 10 | Deployment | 🔜 |
| 11 | Security & Hardening | 🔜 |
| 12 | Polish & Demo | 🔜 |

---

**Built by Vishal Choudhary** | Terna Engineering College, Mumbai
| [GitHub](https://github.com/vishalChoudhary2003) | [LinkedIn](https://linkedin.com/in/vishalchoudhary2003)

---

## Sprint 2 — Resume Intelligence

### New Setup (Sprint 2)

**1. Add Anthropic API Key to `.env`:**
```
ANTHROPIC_API_KEY=your_key_here
```
Get key from: https://console.anthropic.com

**2. Install Sprint 2 dependencies:**
```bash
pip install -r requirements.txt
```

**3. Fill your resume:**

Edit `backend/storage/master_resume.json` with your real details.

---

### Sprint 2 Usage

**ATS Score only (no API cost):**
```python
from backend.core.resume_engine import ResumeEngine
engine = ResumeEngine()
result = engine.score_only(job_index=0)
print(result)
```

**Full pipeline (ATS + AI Tailor + PDF):**
```python
result = engine.process_job(job_index=0, use_ai=True)
print(f"ATS: {result['ats_score']}/100")
print(f"PDF: {result['pdf_path']}")
```

**Process top 5 matching jobs:**
```python
results = engine.process_top_jobs(limit=5, min_score=60.0)
```

---

### Sprint 2 Architecture

```
jobs.json (Sprint 1)
      ↓
JD Parser → JobDescription model
      ↓
ATS Engine (deterministic, no AI) → ATSResult
      ↑
Resume Parser → Resume model ← master_resume.json
      ↓
Claude Resume Tailor (AI rewrites bullets only)
      ↓
PDF Generator (Jinja2 + WeasyPrint)
      ↓
storage/tailored/Company_Role.pdf
storage/metadata.json
```

### ATS Scoring

| Factor | Weight |
|--------|--------|
| Skills Match | 40% |
| Experience | 20% |
| Projects | 15% |
| Keywords | 15% |
| Education | 10% |

### Sprint Status

| Sprint | Feature | Status |
|--------|---------|--------|
| 1 | Opportunity Discovery Engine | ✅ Complete |
| 1.1 | Sprint Hardening | ✅ Complete |
| 1.2 | Internshala Selector Fix | ✅ Complete |
| 2 | Resume Intelligence | ✅ Complete |
| 3 | Email Intelligence | 🔜 Next |
