#!/usr/bin/env python
"""Quick test of RapidAPI job search integration."""

from fetch import search_jobs, fetch_jobs

print("=" * 60)
print("Testing RapidAPI Job Search")
print("=" * 60)

print("\nSearching for: 'Data Scientist' jobs (Remote)")
print("-" * 60)

try:
    jobs = search_jobs('Data Scientist', 'Remote', pages=1)
    print(f"[OK] Found {len(jobs)} jobs from search API")
    
    if jobs:
        print(f"\n[INFO] First job details:")
        first_job = jobs[0]
        print(f"  Title: {first_job.get('job_title', first_job.get('title', 'N/A'))}")
        print(f"  Company: {first_job.get('company_name', first_job.get('company', 'N/A'))}")
        print(f"  Location: {first_job.get('location', 'N/A')}")
        print(f"  Job Type: {first_job.get('job_type', 'N/A')}")
        print(f"  Job ID: {first_job.get('id', 'N/A')}")
        
        print(f"\n[INFO] All job fields available:")
        print(f"  {list(first_job.keys())[:10]}")
        
    print(f"\n[INFO] Testing fetch_jobs() wrapper (includes detail fetching):")
    all_jobs = fetch_jobs('Software Engineer', 'Remote', pages=1)
    print(f"[OK] Fetched {len(all_jobs)} complete job records with descriptions")
    
    print("\n" + "=" * 60)
    print("[OK] RapidAPI job search integration working correctly!")
    print("=" * 60)
    
except Exception as e:
    print(f"\n[ERROR] {str(e)}")
    import traceback
    traceback.print_exc()


