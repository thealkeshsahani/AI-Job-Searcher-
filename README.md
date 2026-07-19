# 💼 Job Search AI Agent (Track A — Essential)

An AI-powered career assistant for the **Indian job market** that automates
job searching, scores resumes against ATS systems, surfaces company
insights, and runs text-based mock interviews with feedback — built for the
Capabl *Job Search AI Agent Development Project*.

## ✨ Features

| Feature | Description |
|---|---|
| 🔍 Job Search | Search live listings (via the free [Adzuna API](https://developer.adzuna.com/)) with filters for location, minimum salary (LPA), and remote/WFH. Falls back to bundled sample data if no API key is configured. |
| 📄 Resume Analyzer | Upload a PDF/DOCX resume → get an ATS match score, matched/missing keywords vs. a target job description, detected skills, and improvement tips. |
| 🏢 Company Research | Quick company overview (Wikipedia) plus curated notes on culture, notice period norms, and WFH policy for popular Indian employers. |
| 🎤 Mock Interview | Role-specific interview questions (static bank or LLM-generated) with per-answer feedback and a 0–10 score. |
| 🤖 AI Career Chat | A LangChain tool-calling agent that can search jobs and research companies conversationally. |
| ⭐ Saved Jobs | A simple SQLite-backed application tracker (saved → applied → interviewing → offer/rejected). |

Indian-market specifics handled throughout: **LPA salary formatting**,
**notice period detection (30/60/90 days)**, and **metro vs. tier-2 city**
classification.

---

## 🏗️ Architecture

```
job-search-ai-agent/
├── app.py                  # Streamlit UI (single entry point, 6 tabs)
├── src/
│   ├── job_search.py        # Adzuna API wrapper + sample-data fallback + LPA/notice-period logic
│   ├── resume_parser.py     # PDF/DOCX text extraction, ATS scoring, keyword gap analysis
│   ├── company_research.py  # Wikipedia lookup + curated Indian company insights
│   ├── interview_prep.py    # Mock interview question bank + LLM-based feedback
│   ├── agent.py             # LangChain tool-calling agent (job search + company tools)
│   └── database.py          # SQLite persistence (saved jobs, search history, resume scores)
├── data/
│   └── sample_jobs.json     # Bundled fallback job listings (used when no API key set)
├── requirements.txt
├── .env.example
└── .streamlit/config.toml   # UI theme
```

**Data flow:** Streamlit UI → `src/*` modules → external APIs (Adzuna,
Wikipedia, OpenAI) → SQLite for anything the user wants to persist across
sessions. No user data is sent anywhere except the LLM provider when the AI
Chat / LLM-based interview feedback is used.

**Why Adzuna instead of Naukri/LinkedIn?** Naukri, Monster, TimesJobs, and
LinkedIn do not expose public/free job-search APIs. Adzuna is a genuinely
free, keyless-to-sign-up API with strong coverage of the Indian job market
(`country=in`), so it's used as the live data source. The code is structured
so swapping in another provider later only requires rewriting
`job_search.search_jobs()` — the rest of the app is provider-agnostic.

---

## 🚀 Setup

### 1. Clone & install

```bash
git clone https://github.com/<your-username>/job-search-ai-agent.git
cd job-search-ai-agent
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure API keys

```bash
cp .env.example .env
```

Edit `.env`:

| Variable | Required for | Where to get it |
|---|---|---|
| `OPENAI_API_KEY` | AI Career Chat, LLM-generated interview questions/feedback | https://platform.openai.com/api-keys |
| `ADZUNA_APP_ID` / `ADZUNA_APP_KEY` | Live job search (optional — sample data used otherwise) | https://developer.adzuna.com/ (free signup) |

> The app works fully without any keys — Job Search uses sample data,
> Resume Analyzer and Company Research work offline/keyless, and Mock
> Interview falls back to a static question bank with heuristic feedback.

### 3. Run

```bash
streamlit run app.py
```

Open the URL Streamlit prints (usually `http://localhost:8501`).

### 4. Deploy (Streamlit Community Cloud)

1. Push this repo to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io) → "New app" → select this repo, branch `main`, file `app.py`.
3. Under **Advanced settings → Secrets**, paste your `.env` contents in TOML format:
   ```toml
   OPENAI_API_KEY = "sk-..."
   ADZUNA_APP_ID = "..."
   ADZUNA_APP_KEY = "..."
   ```
4. Deploy. Streamlit Cloud auto-installs `requirements.txt`.

---

## 🧪 Local testing without any API keys

- **Job Search** → returns results from `data/sample_jobs.json`.
- **Resume Analyzer** → fully offline (pdfplumber/python-docx + rule-based scoring).
- **Company Research** → Wikipedia lookups are free and keyless; curated notes work offline.
- **Mock Interview** → uses `STATIC_QUESTION_BANK` and a length-based heuristic for feedback.
- **AI Career Chat** → disabled with a clear on-screen message until `OPENAI_API_KEY` is set.

---

## 🔒 Privacy & Ethics Notes

- Resumes are processed **in-memory** for the current session only; nothing is written to disk unless you explicitly click "Save".
- Never commit your `.env` file or real API keys — `.gitignore` already excludes them.
- Job search respects each provider's terms of service (Adzuna's official API, no scraping of sites that disallow it).
- The AI Career Chat is a guidance tool, not a substitute for professional career counseling — outputs should be verified independently.

---

## 🗺️ Roadmap (Track B ideas)

- LangGraph multi-step career-planning workflows
- Real-time salary benchmarking via multiple sources
- Application tracking with email/SMS job alerts
- Voice-based mock interviews with speech analysis
- User authentication + multi-service (FastAPI + PostgreSQL + Redis) deployment

---

## 📄 License

MIT — built for educational purposes as part of the Capabl Job Search AI
Agent Development Project.
