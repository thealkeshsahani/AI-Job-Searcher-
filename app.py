"""
app.py
------
Job Search AI Agent — Track A (Essential)
Streamlit entry point.

Run locally:
    streamlit run app.py

Tabs:
    1. Job Search        - live/sample job search with India-specific filters
    2. Resume Analyzer    - ATS scoring + keyword gap analysis
    3. Company Research   - quick company insights
    4. Mock Interview     - text-based Q&A with feedback
    5. AI Career Chat     - LangChain agent tying it all together
    6. Saved Jobs         - simple application tracker (SQLite)
"""

import os
import streamlit as st
from dotenv import load_dotenv

from src import job_search, resume_parser, company_research, interview_prep, database, agent as agent_module

load_dotenv()
database.init_db()

st.set_page_config(page_title="Job Search AI Agent", page_icon="💼", layout="wide")

# ---------------------------------------------------------------- session ---
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "interview_questions" not in st.session_state:
    st.session_state.interview_questions = []
if "interview_answers" not in st.session_state:
    st.session_state.interview_answers = {}
if "last_jobs" not in st.session_state:
    st.session_state.last_jobs = []

# ------------------------------------------------------------------ header --
st.title("💼 Job Search AI Agent")
st.caption("AI-powered career assistant for the Indian job market — job matching, ATS resume scoring, company insights, and mock interviews.")

if not os.getenv("OPENAI_API_KEY"):
    st.info("ℹ️ AI Career Chat and LLM-generated interview questions need an `OPENAI_API_KEY`. "
            "Add it to a `.env` file (see `.env.example`). Everything else works without it.", icon="🔑")
if not os.getenv("ADZUNA_APP_ID"):
    st.info("ℹ️ Job Search is currently showing **sample data**. Add `ADZUNA_APP_ID` / `ADZUNA_APP_KEY` "
            "(free at developer.adzuna.com) to `.env` for live listings.", icon="📡")

tabs = st.tabs(["🔍 Job Search", "📄 Resume Analyzer", "🏢 Company Research",
                 "🎤 Mock Interview", "🤖 AI Career Chat", "⭐ Saved Jobs"])

# ============================================================= TAB 1: JOBS ==
with tabs[0]:
    st.subheader("Search jobs across the Indian market")
    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        keyword = st.text_input("Job title / keyword", placeholder="e.g. Data Analyst")
    with col2:
        location = st.text_input("Location", value="India", placeholder="e.g. Bangalore, Pune, India")
    with col3:
        min_salary = st.number_input("Min salary (LPA)", min_value=0.0, value=0.0, step=1.0)

    col4, col5 = st.columns([1, 3])
    with col4:
        wfh_only = st.checkbox("Remote / WFH only")
    with col5:
        st.write("")

    if st.button("Search Jobs", type="primary", use_container_width=False):
        with st.spinner("Searching job listings..."):
            results = job_search.search_jobs(
                keyword=keyword or "jobs", location=location,
                min_salary_lpa=min_salary, work_from_home=wfh_only, max_results=20,
            )
            st.session_state.last_jobs = results
            database.log_search(keyword, location, min_salary, len(results))

    jobs = st.session_state.last_jobs
    if jobs:
        st.success(f"Found {len(jobs)} matching roles")
        sort_option = st.selectbox("Sort by", ["Relevance", "Salary (high to low)", "Newest"])
        if sort_option == "Salary (high to low)":
            jobs = sorted(jobs, key=lambda j: j.get("salary_max_lpa") or 0, reverse=True)
        elif sort_option == "Newest":
            jobs = sorted(jobs, key=lambda j: j.get("created", ""), reverse=True)

        for i, job in enumerate(jobs):
            with st.container(border=True):
                c1, c2 = st.columns([4, 1])
                with c1:
                    st.markdown(f"### {job['title']}")
                    st.write(f"**{job['company']}** · {job['location']} ({job.get('location_type', '')})")
                    st.write(f"💰 {job_search.format_salary_range(job)}  |  📋 Notice period: {job.get('notice_period', 'N/A')}")
                    with st.expander("Description"):
                        st.write(job.get("description", "No description available."))
                    if job.get("url"):
                        st.markdown(f"[Apply / View listing →]({job['url']})")
                with c2:
                    if st.button("💾 Save", key=f"save_{i}"):
                        database.save_job(job)
                        st.toast(f"Saved: {job['title']}")
    else:
        st.caption("Run a search above to see job listings.")

# ============================================================ TAB 2: RESUME =
with tabs[1]:
    st.subheader("Resume Analyzer — ATS Compatibility Score")
    uploaded = st.file_uploader("Upload your resume (PDF or DOCX)", type=["pdf", "docx"])
    jd_text = st.text_area("Paste the target job description (optional, improves accuracy)", height=150)

    if uploaded is not None:
        if st.button("Analyze Resume", type="primary"):
            with st.spinner("Parsing and scoring your resume..."):
                file_bytes = uploaded.read()
                resume_text = resume_parser.extract_text(file_bytes, uploaded.name)
                result = resume_parser.score_resume(resume_text, jd_text)
                tips = resume_parser.suggest_improvements(result)
                database.log_resume_score(uploaded.name, result["score"],
                                           result["matched_keywords"], result["missing_keywords"])

            score = result["score"]
            score_color = "🟢" if score >= 75 else "🟡" if score >= 50 else "🔴"
            st.metric("ATS Match Score", f"{score}/100", delta=None)
            st.progress(score / 100)
            st.write(f"{score_color} **{'Strong match' if score >= 75 else 'Moderate match' if score >= 50 else 'Needs improvement'}**")

            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**✅ Matched keywords**")
                st.write(", ".join(result["matched_keywords"]) or "None found")
            with col2:
                st.markdown("**⚠️ Missing keywords**")
                st.write(", ".join(result["missing_keywords"]) or "None — great coverage!")

            st.markdown("**🧠 Detected skills in your resume**")
            st.write(", ".join(result["resume_skills"]) or "No skills from our vocabulary detected.")

            st.markdown("**💡 Suggestions**")
            for tip in tips:
                st.write(f"- {tip}")
    else:
        st.caption("Upload a resume to get started.")

    with st.expander("📜 Past resume scores"):
        history = database.get_resume_history()
        if history:
            st.dataframe(history, use_container_width=True)
        else:
            st.caption("No history yet.")

# =========================================================== TAB 3: COMPANY=
with tabs[2]:
    st.subheader("Company Research")
    company_name = st.text_input("Company name", placeholder="e.g. Infosys, Zomato, Flipkart")
    if st.button("Research Company", type="primary") and company_name:
        with st.spinner(f"Looking up {company_name}..."):
            info = company_research.get_company_overview(company_name)

        st.markdown(f"## {info['name']}")
        if info.get("summary"):
            st.write(info["summary"])
        col1, col2, col3 = st.columns(3)
        col1.metric("Notice period", info.get("notice_period") or "N/A")
        col2.metric("WFH policy", info.get("wfh_policy") or "N/A")
        col3.metric("Approx. rating", f"{info['avg_rating']}/5" if info.get("avg_rating") else "N/A")
        if info.get("culture"):
            st.markdown(f"**Culture notes:** {info['culture']}")
        if info.get("url"):
            st.markdown(f"[Read more on Wikipedia →]({info['url']})")
        st.caption(f"Source: {info.get('source', 'unknown')}. For salary benchmarking, cross-check AmbitionBox, Glassdoor, or PayScale.")

# =========================================================== TAB 4: MOCK ====
with tabs[3]:
    st.subheader("Mock Interview (Text-based, with feedback)")
    role = st.text_input("Target role", value="Software Engineer", key="interview_role")
    use_llm = st.checkbox("Generate fresh AI questions (requires OPENAI_API_KEY)", value=bool(os.getenv("OPENAI_API_KEY")))

    if st.button("Start / Restart Interview", type="primary"):
        if use_llm and os.getenv("OPENAI_API_KEY"):
            st.session_state.interview_questions = interview_prep.get_llm_questions(role, 5)
        else:
            st.session_state.interview_questions = interview_prep.get_questions(role, 5)
        st.session_state.interview_answers = {}

    if st.session_state.interview_questions:
        for idx, q in enumerate(st.session_state.interview_questions):
            st.markdown(f"**Q{idx+1}. {q}**")
            ans_key = f"interview_ans_{idx}"
            answer = st.text_area("Your answer", key=ans_key, height=100, label_visibility="collapsed")
            if st.button("Get feedback", key=f"feedback_btn_{idx}") and answer.strip():
                with st.spinner("Evaluating..."):
                    fb = interview_prep.evaluate_answer(q, answer)
                st.session_state.interview_answers[idx] = fb
            if idx in st.session_state.interview_answers:
                fb = st.session_state.interview_answers[idx]
                st.write(f"**Score:** {fb.get('score', '-')}/10")
                st.write(f"✅ **Strengths:** {fb.get('strengths', '-')}")
                st.write(f"💡 **Improve:** {fb.get('improvements', '-')}")
            st.divider()
    else:
        st.caption("Click 'Start Interview' to generate questions for your target role.")

# =========================================================== TAB 5: CHAT ====
with tabs[4]:
    st.subheader("AI Career Chat")
    career_agent = agent_module.get_agent()

    if career_agent is None:
        st.warning("Set `OPENAI_API_KEY` in your `.env` file to enable the AI Career Chat agent.")
    else:
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])

        user_msg = st.chat_input("Ask about jobs, companies, resumes, or career advice...")
        if user_msg:
            st.session_state.chat_history.append({"role": "user", "content": user_msg})
            with st.chat_message("user"):
                st.write(user_msg)
            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    reply = agent_module.ask_agent(career_agent, user_msg)
                st.write(reply)
            st.session_state.chat_history.append({"role": "assistant", "content": reply})

# =========================================================== TAB 6: SAVED ===
with tabs[5]:
    st.subheader("Saved Jobs / Application Tracker")
    saved = database.list_saved_jobs()
    if not saved:
        st.caption("No saved jobs yet. Save jobs from the Job Search tab.")
    else:
        status_options = ["saved", "applied", "interviewing", "rejected", "offer"]
        for job in saved:
            with st.container(border=True):
                c1, c2, c3 = st.columns([3, 1, 1])
                with c1:
                    st.markdown(f"**{job['title']}** — {job['company']}")
                    st.caption(f"{job['location']} · saved {job['created_at'][:10]}")
                with c2:
                    new_status = st.selectbox("Status", status_options,
                                               index=status_options.index(job["status"]) if job["status"] in status_options else 0,
                                               key=f"status_{job['id']}")
                    if new_status != job["status"]:
                        database.update_job_status(job["id"], new_status)
                        st.rerun()
                with c3:
                    if st.button("🗑️ Delete", key=f"del_{job['id']}"):
                        database.delete_job(job["id"])
                        st.rerun()

st.divider()
st.caption("Built for the Capabl Job Search AI Agent Development Project · Track A (Essential)")
