# Resume Match Agent - API Changes

## Migration from RapidAPI to ProxyCurl

### What Changed

The job search API has been switched from RapidAPI (Bing Jobs API) to **ProxyCurl** for better job data and simpler integration.

### Key Improvements

✅ **Single API call**: ProxyCurl returns complete job data in one response (no need for separate detail fetches)  
✅ **Better job data**: Includes job descriptions, salary info, and more details upfront  
✅ **Simpler architecture**: Removed pagination and multi-step API logic  
✅ **Better rate limiting**: More predictable rate limits with ProxyCurl  

### Setup Instructions

1. **Get ProxyCurl API Key**:
   - Sign up at https://www.proxycurl.com/
   - Get your API key from the dashboard

2. **Update .env file**:
   ```bash
   PROXYCURL_API_KEY=YOUR_API_KEY_HERE
   ```
   
   Or copy from `.env.example`:
   ```bash
   cp .env.example .env
   # Edit .env and add your API key
   ```

3. **Test the integration**:
   ```bash
   python test_api.py
   ```

### API Parameters

The ProxyCurl API supports these configurable parameters in `fetch.py`:

- **keyword**: Job title/keyword search (required)
- **experience_level**: `entry_level`, `mid_level`, `senior_level`, `executive`
- **when**: `past-week`, `past-month`, `past-3-months`
- **flexibility**: `remote`, `hybrid`, `on-site`
- **job_type**: `fulltime`, `parttime`, `contract`, `anything`
- **geo_id**: Geographic ID (default `92000000` for worldwide)

### Code Changes

**File: `fetch.py`**
- Replaced RapidAPI with ProxyCurl endpoints
- Removed multi-step API flow (no more `get_job_details()`)
- Simplified `fetch_jobs()` to single API call
- Updated error handling for ProxyCurl response format
- Removed rate limiting retry logic (ProxyCurl is more stable)

**File: `.env.example`**
- Added ProxyCurl configuration template

**File: `test_api.py`**
- Updated to test ProxyCurl API

### Environment Variables

```bash
# ProxyCurl API
PROXYCURL_API_KEY=your_api_key_here

# Logging (unchanged)
LOG_LEVEL=INFO
LOG_TO_FILE=true
LOG_FILE=logs/resume_match_agent.log

# Groq API (for resume improvement)
GROQ_API_KEY=your_groq_key_here
GROQ_API_URL=https://api.groq.com/openai/v1/chat/completions
```

### Running the App

```bash
# Install dependencies (if needed)
pip install -r requirements.txt

# Set environment variables
export PROXYCURL_API_KEY=your_api_key
export GROQ_API_KEY=your_groq_key

# Run the app
streamlit run app.py
```

### Troubleshooting

**"PROXYCURL_API_KEY is not defined"**
- Make sure your `.env` file has the API key set
- Run: `python -c "import os; from dotenv import load_dotenv; load_dotenv(); print(os.getenv('PROXYCURL_API_KEY'))"`

**"API returned error"**
- Check the logs: `Get-Content logs/resume_match_agent.log -Tail 50`
- Verify your API key is valid
- Check your API quota at https://www.proxycurl.com/dashboard

**No jobs found**
- Try different keywords or location settings
- Check API response in logs with `LOG_LEVEL=DEBUG`

### Testing

```bash
# Quick test
python test_api.py

# With debug logging
LOG_LEVEL=DEBUG python test_api.py
```

### Next Steps

- Customize job search parameters in `search_jobs()` function
- Add filters for salary range, experience level, etc.
- Implement job caching to reduce API calls
- Add pagination if needed for large result sets
