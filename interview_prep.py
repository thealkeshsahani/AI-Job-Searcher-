"""
interview_prep.py
------------------
Track A implements text-based mock interviews with feedback (voice/video is
a Track B stretch feature). Uses the LLM when available to generate
role-specific questions and score answers; falls back to a static question
bank so the feature still works with zero API keys configured.
"""

import os
import random
from langchain_openai import ChatOpenAI

STATIC_QUESTION_BANK = {
    "general": [
        "Tell me about yourself and your career journey so far.",
        "Why are you interested in this role?",
        "Describe a challenging project and how you handled it.",
        "Where do you see yourself in 3-5 years?",
        "What is your notice period and why?",
    ],
    "software engineer": [
        "Explain the difference between a process and a thread.",
        "How would you design a URL shortening service?",
        "Walk me through how you'd debug a production issue with high latency.",
        "What's the difference between SQL and NoSQL databases, and when would you use each?",
        "Describe a time you had to optimize slow code. What did you do?",
    ],
    "data analyst": [
        "How do you handle missing or inconsistent data in a dataset?",
        "Explain a time your analysis changed a business decision.",
        "What's the difference between INNER JOIN and LEFT JOIN?",
        "How would you explain a complex statistical result to a non-technical stakeholder?",
        "Which visualization tools have you used, and how do you choose the right chart type?",
    ],
}


def get_questions(role: str, n: int = 5) -> list:
    role_key = role.strip().lower()
    bank = STATIC_QUESTION_BANK.get(role_key, STATIC_QUESTION_BANK["general"])
    if len(bank) < n:
        bank = bank + STATIC_QUESTION_BANK["general"]
    return random.sample(bank, min(n, len(bank)))


def get_llm_questions(role: str, n: int = 5):
    """Optionally generate fresh, role-specific questions with the LLM."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return get_questions(role, n)
    try:
        llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.7, api_key=api_key)
        prompt = (
            f"Generate {n} realistic mock interview questions for a '{role}' position "
            "in the Indian job market. Return ONLY the questions, one per line, no numbering."
        )
        response = llm.invoke(prompt)
        lines = [l.strip("-• \n") for l in response.content.split("\n") if l.strip()]
        return lines[:n] if lines else get_questions(role, n)
    except Exception:
        return get_questions(role, n)


def evaluate_answer(question: str, answer: str) -> dict:
    """
    Returns feedback dict: {score (0-10), strengths, improvements}
    Uses the LLM if available; otherwise a simple heuristic based on answer length/structure.
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        try:
            llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.2, api_key=api_key)
            prompt = f"""You are an interview coach. Question: "{question}"
Candidate's answer: "{answer}"

Give a JSON object with keys: score (integer 0-10), strengths (short string),
improvements (short string). Respond with ONLY valid JSON, no markdown."""
            response = llm.invoke(prompt)
            import json
            text = response.content.strip().strip("`").replace("json\n", "")
            return json.loads(text)
        except Exception:
            pass

    # Heuristic fallback (no API key / parsing failure)
    word_count = len(answer.split())
    if word_count < 15:
        return {"score": 4, "strengths": "Concise.",
                "improvements": "Add more detail — use the STAR method (Situation, Task, Action, Result)."}
    if word_count > 200:
        return {"score": 6, "strengths": "Very thorough.",
                "improvements": "Try to be more concise and focus on the key outcome."}
    return {"score": 7, "strengths": "Good level of detail.",
            "improvements": "Quantify your impact with numbers or specific outcomes where possible."}
