"""
agent.py
--------
Wires a LangChain tool-calling agent ("Standard LangChain with career tools",
per the Track A stack) that can:
    - search jobs on the Indian job market
    - look up company insights
    - give career-guidance answers using the LLM's own reasoning

Requires OPENAI_API_KEY. If it's not set, `get_agent()` returns None and the
UI falls back to a helpful message instead of crashing.
"""

import os
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

from src import job_search, company_research


@tool
def search_jobs_tool(keyword: str, location: str = "India", min_salary_lpa: float = 0) -> str:
    """Search current job openings in India. Provide a role keyword (e.g. 'backend developer'),
    an optional location (city name or 'India'), and an optional minimum salary in LPA (lakhs per annum)."""
    jobs = job_search.search_jobs(keyword=keyword, location=location, min_salary_lpa=min_salary_lpa, max_results=8)
    if not jobs:
        return "No matching jobs found. Try a broader keyword or different location."
    lines = []
    for j in jobs:
        salary = job_search.format_salary_range(j)
        lines.append(f"- {j['title']} at {j['company']} ({j['location']}) — {salary} — {j['url']}")
    return "\n".join(lines)


@tool
def company_research_tool(company_name: str) -> str:
    """Look up background, culture, notice period norms, and WFH policy for a given company name."""
    info = company_research.get_company_overview(company_name)
    parts = [f"Company: {info['name']}"]
    if info.get("summary"):
        parts.append(f"Overview: {info['summary']}")
    if info.get("culture"):
        parts.append(f"Culture: {info['culture']}")
    if info.get("notice_period"):
        parts.append(f"Typical notice period: {info['notice_period']}")
    if info.get("wfh_policy"):
        parts.append(f"WFH policy: {info['wfh_policy']}")
    if info.get("avg_rating"):
        parts.append(f"Approx. employee rating: {info['avg_rating']}/5")
    return "\n".join(parts)


SYSTEM_PROMPT = """You are a career assistant for job seekers in the Indian job market.
You help with job search, company research, resume tips, interview preparation, and salary
negotiation (in LPA / lakhs per annum). Be practical, honest, and concise. When you don't have
a tool for something (e.g. exact live salary benchmarks), say so plainly rather than inventing
numbers. Always consider Indian-specific context: notice periods (30/60/90 days), metro vs
tier-2 city cost of living, and WFH/hybrid preferences."""


def get_agent():
    """Returns a LangChain AgentExecutor, or None if OPENAI_API_KEY is missing."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None

    llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.3, api_key=api_key)
    tools = [search_jobs_tool, company_research_tool]

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            MessagesPlaceholder("chat_history", optional=True),
            ("human", "{input}"),
            MessagesPlaceholder("agent_scratchpad"),
        ]
    )

    agent = create_tool_calling_agent(llm, tools, prompt)
    return AgentExecutor(agent=agent, tools=tools, verbose=False, handle_parsing_errors=True)


def ask_agent(agent_executor, user_input: str, chat_history: list = None):
    chat_history = chat_history or []
    result = agent_executor.invoke({"input": user_input, "chat_history": chat_history})
    return result.get("output", "Sorry, I couldn't generate a response.")
