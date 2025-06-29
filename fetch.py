import requests
import os
from dotenv import load_dotenv
from matcher import calculate_similarity

load_dotenv()

RAPIDAPI_KEY =os.getenv("RAPID_API_KEY")
def fetch_jobs(query, location="", pages=2):
    all_jobs = []
    for page in range(1, pages + 1):
        url = "https://jsearch.p.rapidapi.com/search"
        headers = {
            "X-RapidAPI-Key": RAPIDAPI_KEY,
            "X-RapidAPI-Host": "jsearch.p.rapidapi.com"
        }
        params = {"query": query, "location": location, "page": str(page)}
        resp = requests.get(url, headers=headers, params=params)
        resp.raise_for_status()
        jobs = resp.json().get("data", [])
        all_jobs.extend(jobs)
    return all_jobs

def find_best_match(resume_txt,query,page = 2 ,location="",threshold=20):
    job_descriptions = fetch_jobs(query,location)
    
    matches =[]
   
    for job in job_descriptions:
        # ✅ Skip bad or missing entries
        if not isinstance(job, dict):
            continue

        # job_loc = job.get("location", "").lower()
        # if location and location.lower() not in job_loc:
        #     continue

        jd = job.get("job_description") or job.get("job_highlights") or ""
        if not jd.strip():
            continue

        try:
            score = calculate_similarity(resume_txt, jd)
            print(score)
            if score >= threshold:
                matches.append({
                    "title": job.get("job_title"),
                    "company": job.get("company_name") or job.get("employer_name"),
                    "location": job.get("job_location"),
                    "url": job.get("job_apply_link") or job.get("apply_link"),
                    "salary": job.get("job_max_salary") or job.get("job_min_salary") or "N/A",
                    "match_score": score,
                })
        except Exception as e:
            print("⚠️ Error processing a job entry:", e)
            continue
    print(matches)
    return sorted(matches,key=lambda x:x["match_score"],reverse=True)
