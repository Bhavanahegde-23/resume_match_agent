from fastapi import FastAPI, Request
from pydantic import BaseModel
from store import save_jobs ,init_db
from fetch import find_best_matches

app = FastAPI()
init_db()

class JobRequest(BaseModel):
    resume: str
    query: str
    location: str = ""
    pages: int = 2

@app.post("/match_jobs/")
async def match_jobs(req: JobRequest):
    matches = find_best_matches(req.resume, req.query, req.location, req.pages)
    save_jobs(matches)
    return matches