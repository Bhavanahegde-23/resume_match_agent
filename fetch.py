import requests
import os
import time
from dotenv import load_dotenv
from matcher import compute_similarity_scores
from typing import List, Dict, Any
from logger_config import get_logger

load_dotenv()

logger = get_logger(__name__)

# RapidAPI configuration
RAPIDAPI_KEY = os.getenv("JOB_API")
RAPIDAPI_HOST = "jobs-api14.p.rapidapi.com"


def search_jobs(query: str, location: str = "", pages: int = 2) -> List[Dict[str, Any]]:
    """Step 1: Search for jobs and get job IDs from RapidAPI (paginated).

    Returns a list of job summary dicts with IDs (may be empty).
    """
    all_jobs = []
    for page in range(1, pages + 1):
        url = "https://jobs-api14.p.rapidapi.com/v2/bing/search"
        headers = {
            "X-RapidAPI-Key": RAPIDAPI_KEY,
            "X-RapidAPI-Host": RAPIDAPI_HOST
        }
        
        querystring = {
            "query": query,
            "location": location if location else "worldwide",
            "employmentTypes": "contractor;fulltime;parttime;temporary",
            "datePosted": "week"
        }
        
        try:
            logger.debug("Searching jobs: page=%d query=%s location=%s", page, query, location)
            resp = requests.get(url, headers=headers, params=querystring, timeout=10)
            resp.raise_for_status()
            resp_json = resp.json()
            
            logger.debug("Search API response keys: %s", list(resp_json.keys()))
            
            # Check for API errors
            if resp_json.get("hasError", False):
                errors = resp_json.get("errors", [])
                error_msgs = [e.get("message", "") for e in errors]
                logger.error("Search API returned error(s): %s", error_msgs)
                continue
            
            # Extract jobs from 'data' key
            jobs = resp_json.get("data", [])
            if not isinstance(jobs, list):
                logger.warning("Expected 'data' to be a list, got %s", type(jobs))
                jobs = []
            
            logger.info("Found %d jobs on page %d", len(jobs), page)
            all_jobs.extend(jobs)
            
            # Rate limiting between pages
            if page < pages:
                time.sleep(1.0)
            
        except requests.exceptions.Timeout:
            logger.error("Search request timeout for page %d", page)
            continue
        except requests.exceptions.HTTPError as e:
            logger.error("Search HTTP error on page %d: %s", page, e.response.status_code)
            try:
                err_body = e.response.json()
                errors = err_body.get("errors", [])
                error_msgs = [e.get("message", "") for e in errors]
                logger.error("API error details: %s", error_msgs)
            except:
                logger.error("Response text: %s", e.response.text)
            continue
        except Exception as e:
            logger.exception("Unexpected error searching jobs from page %d: %s", page, str(e))
            continue
    
    logger.info("Total jobs from search: %d", len(all_jobs))
    return all_jobs


def get_job_details(job_id: str, max_retries: int = 3, delay_between_requests: float = 0.5) -> Dict[str, Any]:
    """Step 2: Fetch full job description using job ID from RapidAPI.

    Returns job details dict with full description, or empty dict on error.
    Includes exponential backoff retry for rate limiting (429 errors).
    """
    url = "https://jobs-api14.p.rapidapi.com/v2/bing/get"
    headers = {
        "X-RapidAPI-Key": RAPIDAPI_KEY,
        "X-RapidAPI-Host": RAPIDAPI_HOST
    }
    
    params = {"id": job_id}
    
    # Add delay to respect rate limits
    time.sleep(delay_between_requests)
    
    for attempt in range(1, max_retries + 1):
        try:
            logger.debug("Fetching details for job_id=%s (attempt %d/%d)", job_id, attempt, max_retries)
            resp = requests.get(url, headers=headers, params=params, timeout=10)
            resp.raise_for_status()
            resp_json = resp.json()
            
            if resp_json.get("hasError", False):
                errors = resp_json.get("errors", [])
                error_msgs = [e.get("message", "") for e in errors]
                logger.warning("Details API error for job_id=%s: %s", job_id, error_msgs)
                return {}
            
            job_details = resp_json.get("data", {})
            logger.debug("Retrieved job details for job_id=%s", job_id)
            return job_details
            
        except requests.exceptions.Timeout:
            logger.error("Details request timeout for job_id=%s", job_id)
            return {}
        except requests.exceptions.HTTPError as e:
            # Handle 429 (rate limit) with exponential backoff
            if e.response.status_code == 429:
                wait_time = (2 ** (attempt - 1)) * 2  # Exponential backoff: 2, 4, 8 seconds
                logger.warning("Rate limited (429) for job_id=%s, retrying in %d seconds (attempt %d/%d)", 
                              job_id, wait_time, attempt, max_retries)
                if attempt < max_retries:
                    time.sleep(wait_time)
                    continue
            
            logger.error("Details HTTP error for job_id=%s: %s", job_id, e.response.status_code)
            try:
                err_body = e.response.json()
                errors = err_body.get("errors", [])
                error_msgs = [e.get("message", "") for e in errors]
                logger.error("API error details: %s", error_msgs)
            except:
                logger.error("Response text: %s", e.response.text)
            return {}
        except Exception as e:
            logger.exception("Unexpected error fetching details for job_id=%s: %s", job_id, str(e))
            return {}
    
    logger.error("Failed to fetch details for job_id=%s after %d retries", job_id, max_retries)
    return {}


def fetch_jobs(query: str, location: str = "", pages: int = 2) -> List[Dict[str, Any]]:
    """Fetch jobs using search API.

    Returns a list of job dicts with search results (title, company, location, etc).
    """
    # Search for jobs - returns results with job title, company, location, highlights, etc.
    search_results = search_jobs(query, location, pages)
    logger.info("Total jobs fetched from search: %d", len(search_results))
    
    return search_results


def find_best_match(resume_txt: str, query: str, pages: int = 2, location: str = "", threshold: float = 20.0):
    """Find best job matches for a resume string.

    This function fetches jobs, builds job description list, computes similarities in a
    single batched call, and returns sorted matches.
    """
    job_entries = fetch_jobs(query, location, pages)
    logger.debug("Fetched %d job entries for query=%s location=%s pages=%d", len(job_entries), query, location, pages)

    if job_entries:
        logger.debug("First job keys: %s", list(job_entries[0].keys()))

    # Extract valid job descriptions and track their original job dicts
    valid_jobs = []
    jds = []
    for job in job_entries:
        if not isinstance(job, dict):
            continue
        # Try multiple possible keys for job description
        jd = (job.get("job_description") or 
              job.get("job_highlights") or 
              job.get("description") or 
              job.get("highlights") or
              job.get("title") or  # Fallback to title if no description
              "")
        if not jd or not jd.strip():
            logger.debug("Skipping job with no description: %s", job.get("title", "Unknown"))
            continue
        valid_jobs.append(job)
        jds.append(jd)

    if not valid_jobs:
        logger.info("No valid job descriptions found after filtering for query=%s", query)
        return []

    # Compute similarity scores in bulk (resume embedding once)
    try:
        logger.debug("Computing similarity scores for %d job descriptions", len(jds))
        scores = compute_similarity_scores(resume_txt, jds)
    except Exception as e:
        logger.exception("Error computing similarity scores, falling back to pairwise calculation")
        # fallback to pairwise if batch fails
        from matcher import calculate_similarity
        results = []
        for job, jd in zip(valid_jobs, jds):
            try:
                score = calculate_similarity(resume_txt, jd)
            except Exception:
                score = 0.0
            if score >= threshold:
                results.append({
                    "title": job.get("job_title") or job.get("title") or "N/A",
                    "company": job.get("company_name") or job.get("employer_name") or job.get("company") or "N/A",
                    "location": job.get("job_location") or job.get("location") or "N/A",
                    "url": job.get("job_apply_link") or job.get("apply_link") or job.get("url") or "#",
                    "salary": job.get("job_max_salary") or job.get("job_min_salary") or job.get("salary") or "N/A",
                    "match_score": score,
                })
        return sorted(results, key=lambda x: x["match_score"], reverse=True)

    matches = []
    for job, score in zip(valid_jobs, scores):
        if score >= threshold:
            matches.append({
                "title": job.get("job_title") or job.get("title") or "N/A",
                "company": job.get("company_name") or job.get("employer_name") or job.get("company") or "N/A",
                "location": job.get("job_location") or job.get("location") or "N/A",
                "url": job.get("job_apply_link") or job.get("apply_link") or job.get("url") or "#",
                "salary": job.get("job_max_salary") or job.get("job_min_salary") or job.get("salary") or "N/A",
                "match_score": score,
            })

    logger.info("Found %d matches above threshold=%.2f for query=%s", len(matches), threshold, query)
    return sorted(matches, key=lambda x: x["match_score"], reverse=True)
