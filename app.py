import streamlit as st
from agent_graph import run_multi_node_agent  # Make sure this is correctly imported
from logger_config import get_logger

logger = get_logger(__name__)

st.title("🧠 Resume Matcher with Groq Agent")

uploaded_file = st.file_uploader("Upload your resume (TXT format)", type=["txt"])

query = st.text_input("Job title you're targeting", "Data Scientist")
location = st.text_input("Preferred job location", "Remote")
pages = st.slider("Number of job pages to fetch", 1, 5, 2)

if uploaded_file and st.button("Match Resume"):
    # ✅ Correct way to read uploaded file in Streamlit
    resume = uploaded_file.read().decode("utf-8").strip()

    if not resume:
        st.error("Uploaded resume is empty!")
    else:
        with st.spinner("Matching jobs..."):
            logger.info("Starting matching for query=%s location=%s pages=%d", query, location, pages)
            results = run_multi_node_agent(resume, query, location, pages)
            logger.info("Matching finished")

        if "matches" in results:
            st.success(f"Found {len(results['matches'])} matching jobs!")
            for match in results["matches"]:
                st.write(f"Job Title: {match['title']}")
                st.write(f"Company Name: {match['company']}")
                st.write(f"Location: {match['location']}")  
                st.write(f"Score: {match['match_score']}%")
                st.write(f"[Apply Here]({match['url']})")
                st.write(f"**Salary:** {match.get('salary', 'N/A')}")
                st.divider()
        else:
            st.warning("No matches found.")
