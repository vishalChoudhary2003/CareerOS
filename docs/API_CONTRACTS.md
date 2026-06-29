# CareerOS — API Contracts (Sprint 2)
## For Gemini Frontend Team

**Version:** Sprint 2  
**Author:** Claude (Backend Lead)  
**Status:** Ready for frontend integration

---

## Base URL
```
http://localhost:8000/api/v1
```

---

## 1. Parse Resume

**Endpoint:** `POST /resume/parse`

**Request:** No body required (reads master_resume.json)

**Response — Success:**
```json
{
  "success": true,
  "resume": {
    "personal_info": {
      "name": "Vishal Choudhary",
      "email": "email@example.com",
      "phone": "+91-XXXXXXXXXX",
      "location": "Mumbai",
      "linkedin": "linkedin.com/in/vishalchoudhary2003",
      "github": "github.com/vishalChoudhary2003",
      "portfolio": null
    },
    "summary": "Full-stack developer...",
    "education": [
      {
        "degree": "B.Tech Computer Science Engineering",
        "institution": "Terna Engineering College",
        "location": "Mumbai",
        "start_year": "2023",
        "end_year": "2028",
        "cgpa": null,
        "relevant_courses": ["Data Structures", "DBMS"]
      }
    ],
    "experience": [],
    "projects": [],
    "skills": ["Python", "Node.js", "JavaScript"],
    "certifications": [],
    "achievements": []
  }
}
```

**Response — Error:**
```json
{
  "success": false,
  "error": "master_resume.json not found",
  "code": "RESUME_NOT_FOUND"
}
```

---

## 2. Parse Job Description

**Endpoint:** `POST /jd/parse`

**Request:**
```json
{
  "job_index": 0
}
```

**Response — Success:**
```json
{
  "success": true,
  "job": {
    "job_id": "tech corp|python developer intern|mumbai",
    "title": "Python Developer Intern",
    "company": "Tech Corp",
    "location": "Mumbai",
    "remote": false,
    "required_skills": ["python", "node.js", "mysql"],
    "preferred_skills": [],
    "keywords": ["python", "backend", "api"],
    "experience_required": "Internship / No experience required",
    "education_required": "B.TECH",
    "responsibilities": [],
    "source_url": "https://internshala.com/..."
  }
}
```

**Response — Error:**
```json
{
  "success": false,
  "error": "Job index 99 out of range",
  "code": "JOB_NOT_FOUND"
}
```

---

## 3. ATS Score

**Endpoint:** `POST /ats/score`

**Request:**
```json
{
  "job_index": 0
}
```

**Response — Success:**
```json
{
  "success": true,
  "score": 87.5,
  "breakdown": {
    "skills_score": 36.0,
    "experience_score": 20.0,
    "education_score": 10.0,
    "projects_score": 12.5,
    "keywords_score": 9.0
  },
  "matched_skills": ["python", "node.js", "mysql"],
  "missing_skills": ["docker", "redis"],
  "matched_keywords": ["python", "backend"],
  "missing_keywords": ["kubernetes"],
  "recommendations": [
    "Add these skills if you have them: docker, redis",
    "Strong match — prioritize this application."
  ]
}
```

---

## 4. Tailor Resume + Generate PDF

**Endpoint:** `POST /resume/tailor`

**Request:**
```json
{
  "job_index": 0,
  "use_ai": true
}
```

**Response — Success:**
```json
{
  "success": true,
  "job": "Python Developer Intern @ Tech Corp",
  "ats_score": 87.5,
  "matched_skills": ["python", "node.js"],
  "missing_skills": ["docker"],
  "recommendations": ["Strong match — prioritize this application."],
  "pdf_path": "backend/storage/tailored/Tech_Corp_Python_Developer_Intern.pdf",
  "pdf_url": "/files/tailored/Tech_Corp_Python_Developer_Intern.pdf"
}
```

**Response — Error:**
```json
{
  "success": false,
  "error": "ANTHROPIC_API_KEY not configured",
  "code": "AI_NOT_CONFIGURED"
}
```

---

## 5. Process Top Jobs

**Endpoint:** `POST /resume/process-top`

**Request:**
```json
{
  "limit": 5,
  "min_ats_score": 60.0,
  "use_ai": true
}
```

**Response:**
```json
{
  "success": true,
  "processed": 3,
  "results": [
    {
      "job": "Python Developer Intern @ Tech Corp",
      "ats_score": 87.5,
      "pdf_path": "...",
      "matched_skills": ["python"],
      "missing_skills": ["docker"],
      "recommendations": ["Strong match"]
    }
  ]
}
```

---

## 6. Get Metadata

**Endpoint:** `GET /resume/metadata`

**Response:**
```json
{
  "success": true,
  "entries": [
    {
      "job_id": "tech corp|python intern|mumbai",
      "company": "Tech Corp",
      "role": "Python Developer Intern",
      "ats_score": 87.5,
      "resume_pdf": "backend/storage/tailored/Tech_Corp_Python_Developer_Intern.pdf",
      "generated_at": "2026-06-28T11:00:00.000000"
    }
  ]
}
```

---

## Error Codes

| Code | Meaning |
|------|---------|
| `RESUME_NOT_FOUND` | master_resume.json missing |
| `RESUME_INVALID` | Resume JSON is malformed |
| `JOB_NOT_FOUND` | Job index out of range |
| `JOBS_FILE_MISSING` | jobs.json not found — run fetch first |
| `AI_NOT_CONFIGURED` | ANTHROPIC_API_KEY missing in .env |
| `PDF_GENERATION_FAILED` | WeasyPrint error |
| `INTERNAL_ERROR` | Unexpected server error |

---

## Validation Rules

| Field | Rule |
|-------|------|
| `job_index` | Integer >= 0 |
| `limit` | Integer 1–20 |
| `min_ats_score` | Float 0.0–100.0 |
| `use_ai` | Boolean (default: true) |

---

## Notes for Gemini

- All PDF files are served from `/files/tailored/`
- ATS score is always 0–100
- `use_ai: false` skips Claude API (faster, no cost)
- Run `POST /resume/parse` first to validate resume before scoring
- Jobs come from Sprint 1 `jobs.json` — run fetch before tailoring
