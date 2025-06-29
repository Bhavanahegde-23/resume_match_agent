import sqlite3

def init_db():
    conn = sqlite3.connect("jobs.db")
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS matched_jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            company TEXT,
            location TEXT,
            match REAL,
            url TEXT
        )
    """)
    conn.commit()
    conn.close()

def save_jobs(jobs):
    conn = sqlite3.connect("jobs.db")
    c = conn.cursor()
    for job in jobs:
        c.execute("""
            INSERT INTO matched_jobs (title, company, location, match, url)
            VALUES (?, ?, ?, ?, ?)
        """, (job["title"], job["company"], job["location"], job["match"], job["url"]))
    conn.commit()
    conn.close()