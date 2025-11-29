# Resume Match Agent - Setup Guide

## Prerequisites

- Python 3.8+
- RapidAPI account with Jobs API access
- Groq API account for resume improvement

## Installation

1. **Install dependencies**:
```bash
pip install -r requirements.txt
```

2. **Set up environment variables** (create `.env` file):
```bash
# Copy from example
cp .env.example .env

# Edit .env and add your API keys:
JOB_API=your_rapidapi_key
GROQ_API_KEY=your_groq_key
```

## Running the Application

### Streamlit Web App
```bash
streamlit run app.py
```

Then open http://localhost:8501 in your browser.

### Test the API
```bash
python test_api.py
```

## Features

✅ **Job Search**: Search for jobs using RapidAPI  
✅ **Resume Matching**: Uses semantic similarity with sentence-transformers  
✅ **Resume Improvement**: AI-powered resume enhancement with Groq  
✅ **Comprehensive Logging**: File-based logging with rotation  

## How It Works

1. **Upload Resume**: User uploads their resume as a text file
2. **Search Jobs**: System searches for jobs matching the query
3. **Improve Resume**: AI improves the resume for better matching
4. **Calculate Similarity**: Uses vectorized embeddings to compute similarity scores
5. **Display Matches**: Shows best matching jobs ranked by score

## Configuration

### Job Search Parameters

Edit `search_jobs()` in `fetch.py` to customize:

```python
params = {
    "query": query,
    "location": location,
    "employmentTypes": "contractor;fulltime;parttime;temporary",
    "datePosted": "week"
}
```

### Logging

Control logging via environment variables:

```bash
LOG_LEVEL=DEBUG          # DEBUG, INFO, WARNING, ERROR
LOG_TO_FILE=true         # Enable file logging
LOG_FILE=logs/app.log    # Log file path
LOG_MAX_BYTES=5242880    # Max log file size (5MB)
LOG_BACKUP_COUNT=5       # Number of backup files
```

Check logs:
```bash
Get-Content logs/resume_match_agent.log -Tail 100
```

## Troubleshooting

**"API Key not found"**
- Ensure your `.env` file has `JOB_API` and `GROQ_API_KEY` set
- Run: `python -c "import os; from dotenv import load_dotenv; load_dotenv(); print(os.getenv('JOB_API'))"`

**"No jobs found"**
- Try different keywords or location
- Check logs: `LOG_LEVEL=DEBUG python test_api.py`
- Verify RapidAPI key has access to Jobs API

**Slow matching**
- First run loads the ML model (~30s)
- Subsequent runs are faster
- Consider using fewer pages for faster results

## Performance

- **Resume Improvement**: ~3-5 seconds (Groq API)
- **Job Search**: ~1-2 seconds per page
- **Similarity Matching**: ~0.1 seconds per job (vectorized)

## Files

- `app.py` - Streamlit web interface
- `fetch.py` - Job fetching and matching logic
- `matcher.py` - Semantic similarity computation
- `agent_graph.py` - LLM-based resume improvement agent
- `logger_config.py` - Centralized logging setup
- `requirements.txt` - Python dependencies
