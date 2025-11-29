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

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_API_URL ="https://api.groq.com/openai/v1/chat/completions"

#Node 1
client = Client(host='http://localhost:11434')
def improve_resume_node(state: dict) -> dict:
    from logger_config import get_logger
    logger = get_logger(__name__)
    
    resume = state["resume"]
    
    prompt = f"""Improve this resume for better job matching. Keep it concise and professional:
    
    {resume}"""
    
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "llama-3.3-70b-versatile",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 2000
    }
    
    try:
        logger.debug("Sending resume improvement request to Groq API")
        response = requests.post(GROQ_API_URL, headers=headers, json=data)
        response.raise_for_status()  # Raise exception for bad status codes
        
        resp_json = response.json()
        logger.debug("Groq API response: %s", resp_json)
        
        if "choices" not in resp_json:
            logger.error("Unexpected Groq API response (missing 'choices'): %s", resp_json)
            logger.warning("Falling back to original resume")
            return {**state, "resume_improved": resume}
        
        improved_resume = resp_json["choices"][0]["message"]["content"].strip()
        logger.info("Resume improved successfully (length: %d)", len(improved_resume))
        return {**state, "resume_improved": improved_resume}
        
    except requests.exceptions.HTTPError as e:
        logger.error("HTTP error from Groq API: %s - %s", e.response.status_code, e.response.text)
        return {**state, "resume_improved": resume}
    except Exception as e:
        logger.exception("Error improving resume: %s", str(e))
        return {**state, "resume_improved": resume}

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
    from logger_config import get_logger
    logger = get_logger(__name__)
    
    resume = state["resume_improved"]
    jobs = state["job_listings"]
    logger.debug("match_score_node: Processing %d jobs", len(jobs) if jobs else 0)
    
    if jobs:
        logger.debug("First job keys: %s", list(jobs[0].keys()))
    
    matches = []
    for job in (jobs or []):
        if not isinstance(job, dict):
            logger.warning("Job is not a dict: %s", type(job))
            continue
            
        # Try multiple field names for job description
        jd = (job.get("description") or 
              job.get("descriptionHtml") or 
              job.get("job_description") or 
              job.get("job_highlights") or 
              job.get("highlights") or
              job.get("title") or  # Fallback to title
              "")
        
        if not jd or not jd.strip():
            logger.debug("Skipping job with no description: %s", job.get("title", "Unknown"))
            continue
            
        score = calculate_similarity(resume, jd)
        logger.debug("Job: %s, Score: %.2f", job.get("title", "Unknown"), score)
        
        if score >= 0.1:  # Only keep high matches (threshold 10%)
            matches.append({
                "title": job.get("title") or "N/A",
                "company": job.get("companyName") or job.get("company_name") or job.get("company") or "N/A",
                "location": job.get("location") or "N/A",
                "url": job.get("applyUrl") or job.get("job_apply_link") or job.get("apply_link") or "#",
                "salary": job.get("job_max_salary") or job.get("job_min_salary") or job.get("salary") or "N/A",
                "match_score": score,
            })
    
    logger.info("Found %d matches out of %d jobs", len(matches), len(jobs or []))
    return {**state, "matches": matches}

#Node 4
def notify_user_node(state: dict) -> dict:
    from logger_config import get_logger
    logger = get_logger(__name__)
    
    matches = state.get("matches", [])
    logger.info("notify_user_node: Found %d matching jobs", len(matches))
    
    print(f"\n📢 Found {len(matches)} matching jobs:")
    for job in matches:
        print(f"  - {job['title']} at {job['company']} ({job['location']}) - Score: {job['match_score']:.1f}%")
    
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