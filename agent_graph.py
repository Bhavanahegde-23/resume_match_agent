from langgraph.graph import StateGraph
from langgraph.prebuilt import ToolNode
from fetch import fetch_jobs
from typing import List, Optional,TypedDict
from sentence_transformers import SentenceTransformer, util
from ollama import Client
import os 
from dotenv import load_dotenv
import requests
from matcher import calculate_similarity

load_dotenv()

class ResumeAgentState(TypedDict):
    resume: str
    resume_improved: Optional[str]
    query: str
    location: Optional[str]
    pages: Optional[int]
    job_listings: Optional[List[dict]]
    matches: Optional[List[dict]]

GROQ_API_KEY = os.getenv("API_KEY")
GROQ_API_URL = os.getenv("GROQ_API_URL")

#Node 1
client = Client(host='http://localhost:11434')
def improve_resume_node(state: dict) -> dict:
    if "resume" not in state:
        print("❌ DEBUG: 'resume' missing in state!")
        print("🧠 Available keys:", list(state.keys()))
        raise KeyError("Missing 'resume' key!")

    resume = state["resume"]

    prompt = f"""
You are a professional resume expert.
Improve and reformat this resume to be concise, use bullet points, action verbs, and highlight accomplishments. Return only the improved resume in plain text.

Resume:
{resume}
"""

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    data = {
        "model": "llama3-70b-8192",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7
    }

    response = requests.post(GROQ_API_URL, headers=headers, json=data)
    improved_resume = response.json()["choices"][0]["message"]["content"].strip()


    return {**state, "resume_improved": improved_resume}

#Node 2
def search_jobs_node(state: dict) -> dict:
    query = state["query"]
    location = state.get("location", "")
    pages = state.get("pages", 1)

    jobs = fetch_jobs(query, location, pages)
    return {**state, "job_listings": jobs}

model = SentenceTransformer("all-MiniLM-L6-v2")

#Node 3
def match_score_node(state: dict) -> dict:
    resume = state["resume_improved"]
    jobs = state["job_listings"]
    print("bhavana-3",jobs)
    matches = []
    for job in jobs:
        jd = job.get("job_description") or job.get("job_highlights") or ""
        score = calculate_similarity(resume , jd)
        print("score",score)
        if score >= 0.4:  # Only keep high matches
            matches.append({
                    "title": job.get("job_title"),
                    "company": job.get("company_name") or job.get("employer_name"),
                    "location": job.get("job_location"),
                    "url": job.get("job_apply_link") or job.get("apply_link"),
                    "salary": job.get("job_max_salary") or job.get("job_min_salary") or "N/A",
                    "match_score": score,
                })
    print("bhavana",matches)
    return {**state, "matches": matches}

#Node 4
def notify_user_node(state: dict) -> dict:
    matches = state.get("matches", [])
    print("bhavana",matches)
    print(f"\n📢 Found {len(matches)} matching jobs:")
    for job in matches:
       print(job)
    return state

#Assemble the graph
def run_multi_node_agent(resume, query, location="", pages=1):
    builder = StateGraph(ResumeAgentState)
    # Add nodes
    builder.add_node("improve_resume", improve_resume_node)
    builder.add_node("search_jobs", search_jobs_node)
    builder.add_node("match_score", match_score_node)
    builder.add_node("notify_user", notify_user_node)

    # Set flow
    builder.set_entry_point("improve_resume")
    builder.add_edge("improve_resume", "search_jobs")
    builder.add_edge("search_jobs", "match_score")
    builder.add_edge("match_score", "notify_user")
    builder.set_finish_point("notify_user")

    graph = builder.compile()

    # Initial input
    input_state = {
        "resume": resume,
        "query": query,
        "location": location,
        "pages": pages
    }

    return graph.invoke(input_state)

if __name__ == "__main__":
    import os
    if not os.path.exists("resume.txt"):
        raise FileNotFoundError("resume.txt not found!")

    with open("resume.txt", "r", encoding="utf-8") as f:
        resume = f.read().strip()

    if not resume:
        raise ValueError("resume.txt is empty!")
    run_multi_node_agent(resume, "Data Scientist", "Remote", 2)