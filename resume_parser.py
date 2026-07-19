"""
resume_parser.py
-----------------
Extracts text from PDF / DOCX resumes and provides a lightweight, explainable
ATS (Applicant Tracking System) compatibility score:

    - keyword overlap between resume and a target job description
    - detection of common ATS red flags (tables, images-only text, missing
      contact info, missing standard section headers)
    - basic skills extraction using a curated skills dictionary

This is intentionally rule-based (no paid NLP API needed) so the project
works fully offline / on the free tier, per the Track A tech stack.
"""

import re
import io
from collections import Counter

import pdfplumber
import docx

# A reasonably broad, curated skills vocabulary. Extend as needed.
SKILLS_VOCAB = {
    "python", "java", "javascript", "typescript", "c++", "c#", "sql", "nosql",
    "react", "react.js", "next.js", "node.js", "django", "flask", "fastapi",
    "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "ci/cd",
    "machine learning", "deep learning", "nlp", "pytorch", "tensorflow",
    "langchain", "langgraph", "llm", "generative ai", "pandas", "numpy",
    "power bi", "tableau", "excel", "postgresql", "mongodb", "redis",
    "git", "github", "rest api", "graphql", "html", "css", "tailwind",
    "agile", "scrum", "jira", "communication", "leadership", "project management",
    "data analysis", "data structures", "algorithms", "microservices",
}

SECTION_HEADERS = ["experience", "education", "skills", "projects", "summary",
                    "objective", "certifications", "achievements"]

CONTACT_PATTERNS = {
    "email": re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"),
    "phone": re.compile(r"(\+91[\-\s]?)?[6-9]\d{9}"),
    "linkedin": re.compile(r"linkedin\.com/in/[A-Za-z0-9\-_/]+"),
}


def extract_text(file_bytes: bytes, filename: str) -> str:
    """Extract raw text from a PDF or DOCX resume given as bytes."""
    filename = filename.lower()
    if filename.endswith(".pdf"):
        return _extract_pdf_text(file_bytes)
    if filename.endswith(".docx"):
        return _extract_docx_text(file_bytes)
    # Fallback: try decoding as plain text
    try:
        return file_bytes.decode("utf-8", errors="ignore")
    except Exception:
        return ""


def _extract_pdf_text(file_bytes: bytes) -> str:
    text_parts = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            text_parts.append(page_text)
    return "\n".join(text_parts)


def _extract_docx_text(file_bytes: bytes) -> str:
    document = docx.Document(io.BytesIO(file_bytes))
    return "\n".join(p.text for p in document.paragraphs)


def extract_skills(text: str) -> list:
    text_lower = text.lower()
    found = set()
    for skill in SKILLS_VOCAB:
        # word-boundary-ish match, tolerant of punctuation like "c++"
        pattern = re.escape(skill)
        if re.search(pattern, text_lower):
            found.add(skill)
    return sorted(found)


def _keywords_from_job_description(description: str, top_n: int = 25) -> list:
    """Very simple keyword extraction: pull known skills + frequent nouns/terms."""
    text_lower = description.lower()
    skill_hits = [s for s in SKILLS_VOCAB if s in text_lower]

    # Also grab capitalized / technical-looking tokens as a fallback signal
    tokens = re.findall(r"[a-zA-Z][a-zA-Z0-9+#]{2,}", description)
    stopwords = {
        "the", "and", "for", "with", "you", "our", "are", "will",
        "this", "that", "have", "has", "your", "team", "role",
        "experience", "work", "years", "strong", "ability", "looking",
        "skilled", "design", "developer", "candidate", "position",
        "responsibilities", "requirements", "preferred", "required",
        "knowledge", "familiarity", "understanding", "skills", "using",
        "should", "must", "able", "good", "excellent", "job", "company",
    }
    freq = Counter(t.lower() for t in tokens if t.lower() not in stopwords)
    common_terms = [w for w, _ in freq.most_common(top_n) if len(w) > 2]

    combined = list(dict.fromkeys(skill_hits + common_terms))  # dedupe, keep order
    return combined[:top_n]


def check_ats_red_flags(text: str) -> list:
    flags = []
    if not text or len(text.strip()) < 200:
        flags.append("Very little extractable text found — resume may be image-based or table-heavy, which many ATS systems cannot parse.")

    text_lower = text.lower()
    missing_sections = [h for h in SECTION_HEADERS[:4] if h not in text_lower]
    if missing_sections:
        flags.append(f"Missing common section headers: {', '.join(missing_sections)}.")

    if not CONTACT_PATTERNS["email"].search(text):
        flags.append("No email address detected.")
    if not CONTACT_PATTERNS["phone"].search(text):
        flags.append("No Indian phone number detected.")

    word_count = len(text.split())
    if word_count > 1200:
        flags.append("Resume looks very long (>2 pages) — consider trimming to 1-2 pages.")
    if word_count < 150:
        flags.append("Resume looks very short — add more detail on experience and projects.")

    return flags


def score_resume(resume_text: str, job_description: str = "") -> dict:
    """
    Returns:
        {
          score: 0-100,
          matched_keywords: [...],
          missing_keywords: [...],
          resume_skills: [...],
          red_flags: [...],
        }
    """
    resume_lower = resume_text.lower()
    resume_skills = extract_skills(resume_text)

    if job_description.strip():
        jd_keywords = _keywords_from_job_description(job_description)
        matched = [k for k in jd_keywords if k in resume_lower]
        missing = [k for k in jd_keywords if k not in resume_lower]
        keyword_score = (len(matched) / len(jd_keywords) * 100) if jd_keywords else 50
    else:
        # No JD given: score against general ATS best practices only
        matched, missing = resume_skills, []
        keyword_score = min(100, len(resume_skills) * 6)

    red_flags = check_ats_red_flags(resume_text)
    penalty = min(30, len(red_flags) * 8)

    final_score = max(0, round(keyword_score - penalty))
    final_score = min(final_score, 100)

    return {
        "score": final_score,
        "matched_keywords": matched,
        "missing_keywords": missing,
        "resume_skills": resume_skills,
        "red_flags": red_flags,
    }


def suggest_improvements(result: dict) -> list:
    tips = []
    if result["missing_keywords"]:
        top_missing = ", ".join(result["missing_keywords"][:8])
        tips.append(f"Add these missing keywords where genuinely applicable: {top_missing}.")
    if result["score"] < 60:
        tips.append("Your ATS match score is on the lower side — tailor your resume's skills/summary section to mirror the job description's language.")
    for flag in result["red_flags"]:
        tips.append(flag)
    if not tips:
        tips.append("Your resume looks well aligned with this role. Consider quantifying achievements with metrics (%, ₹, time saved) for extra impact.")
    return tips
