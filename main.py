import os
import re
import streamlit as st
from dotenv import load_dotenv
from groq import Groq
from pdfminer.high_level import extract_text
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# --- Constants ---
SENTENCE_TRANSFORMER_MODEL = "all-MiniLM-L6-v2"
# GROQ_MODEL = "llama3-8b-8192"
GROQ_MODEL = "openai/gpt-oss-20b"
MAX_SCORE_PER_POINT = 5

# --- Load Environment Variables ---
load_dotenv()
api_key = os.getenv("GROQ_API_KEY")

# --- Streamlit Session State Initialization ---
if "form_submitted" not in st.session_state:
    st.session_state.form_submitted = False
if "resume" not in st.session_state:
    st.session_state.resume = ""
if "job_desc" not in st.session_state:
    st.session_state.job_desc = ""

# --- Page Configuration ---

st.set_page_config(page_title="AI Resume Analyzer", page_icon="📝")
st.title("AI Resume Analyzer 📝")

# --- Functions ---
def extract_text_from_pdf(pdf_file):
    """Extracts text from a PDF file."""
    try:
        return extract_text(pdf_file)
    except Exception as e:
        st.error(f"Error extracting text from PDF: {e}")
        return None

def generate_embeddings(text, model_name=SENTENCE_TRANSFORMER_MODEL):
    """Generates text embeddings using a sentence transformer model."""
    model = SentenceTransformer(model_name)
    return model.encode(text)

def calculate_similarity(embedding1, embedding2):
    """Calculates the cosine similarity between two embeddings."""
    return cosine_similarity([embedding1], [embedding2])[0][0]

def get_report(resume_text, job_desc_text):
    """Generates an analysis report using the Groq API."""
    if not api_key:
        st.error("Groq API key not found. Please set it in your .env file.")
        return None

    client = Groq(api_key=api_key)
    prompt = f"""
    # Context:
    - You are an AI Resume Analyzer. You will be given a candidate's resume and a job description.

    # Instruction:
    - Analyze the candidate's resume against the job description.
    - Evaluate each point from the job description and score it out of {MAX_SCORE_PER_POINT}.
    - Use ✅ if the resume aligns with a point, ❌ if it doesn't, and ⚠️ if uncertain.
    - Provide a detailed explanation for each point's score.
    - Conclude with a "Suggestions to improve your resume:" section.

    # Inputs:
    Candidate Resume: {resume_text}
    ---
    Job Description: {job_desc_text}

    # Output:
    - Start each point with the score (e.g., 3/5) and the corresponding emoji.
    """
    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=8192,
            top_p=1,
        )
        return response.choices[0].message.content
    except Exception as e:
        st.error(f"An error occurred while generating the report: {e}")
        return None

def extract_scores(text):
    """Extracts numerical scores from the report text."""
    pattern = r'(\d+(?:\.\d+)?)/5'
    scores = re.findall(pattern, text)
    return [float(score) for score in scores]

# --- Main Application Logic ---
if not st.session_state.form_submitted:
    with st.form("analysis_form"):
        resume_file = st.file_uploader("Upload Resume (PDF)", type="pdf")
        job_desc_input = st.text_area("Paste Job Description", height=200)
        submitted = st.form_submit_button("Analyze")

        if submitted:
            if resume_file and job_desc_input:
                with st.spinner("Analyzing..."):
                    st.session_state.resume = extract_text_from_pdf(resume_file)
                    st.session_state.job_desc = job_desc_input
                    if st.session_state.resume:
                        st.session_state.form_submitted = True
                        st.rerun()
            else:
                st.warning("Please upload a resume and provide a job description.")

if st.session_state.form_submitted:
    resume_text = st.session_state.resume
    job_desc_text = st.session_state.job_desc

    # --- Similarity Score ---
    with st.spinner("Calculating similarity score..."):
        resume_embedding = generate_embeddings(resume_text)
        job_desc_embedding = generate_embeddings(job_desc_text)
        similarity_score = calculate_similarity(resume_embedding, job_desc_embedding)

    # --- AI Report ---
    with st.spinner("Generating AI analysis report..."):
        report = get_report(resume_text, job_desc_text)

    if report:
        report_scores = extract_scores(report)
        if report_scores:
            avg_score = sum(report_scores) / (MAX_SCORE_PER_POINT * len(report_scores))
        else:
            avg_score = 0.0

        st.subheader("Analysis Results")
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Similarity Score", f"{similarity_score:.2f}")
        with col2:
            st.metric("AI Report Average Score", f"{avg_score:.2f}")

        st.subheader("AI Generated Analysis Report")
        st.markdown(report, unsafe_allow_html=True)

        st.download_button(
            label="Download Report",
            data=report,
            file_name="analysis_report.txt",
            mime="text/plain",
        )

    if st.button("Analyze Another"):
        st.session_state.form_submitted = False
        st.rerun()