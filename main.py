import os
# To perform Regular Expression Functions
import re

import streamlit as st
# Loading API Key from .env file
from dotenv import load_dotenv
from groq import Groq  # API to use LLM's
from pdfminer.high_level import extract_text
# To generate Embeddings of text
from sentence_transformers import SentenceTransformer
# To get Similarity Score of Resume and Job Description
from sklearn.metrics.pairwise import cosine_similarity

# Load environment variables from .env
load_dotenv()

# Fetch the key from the environment
api_key = os.getenv("GROQ_API_KEY")


#  Session States to store values
if "form_submitted" not in st.session_state:
    st.session_state.form_submitted = False

if "resume" not in st.session_state:
    st.session_state.resume = ""

if "job_desc" not in st.session_state:
    st.session_state.job_desc = ""


# Title of the Project, change according to your style
st.title("AI Resume Analyzer 📝")

# <--- Definig Functions ---> #


def extract_text_from_pdf(pdf_file):
    text = extract_text(pdf_file)
    return text


def generate_embeddings(text):
    model = SentenceTransformer("all-MiniLM-L6-v2")
    embeddings = model.encode(text)
    return embeddings


def calculate_similarity(embedding1, embedding2):
    similarity = cosine_similarity([embedding1], [embedding2])
    return similarity[0][0]


def analyze_resume(resume_text, job_desc_text):
    resume_embedding = generate_embeddings(resume_text)
    job_desc_embedding = generate_embeddings(job_desc_text)
    similarity = calculate_similarity(resume_embedding, job_desc_embedding)
    return similarity


def get_report(resume_text, job_desc_text):
    client = Groq(api_key=api_key)
    prompt = f"""
    # Context:
    - You are an AI Resume Analyzer, you will be given Candidate's resume and Job Description of the role he is applying for.

    # Instruction:
    - Analyze candidate's resume based on the possible points that can be extracted from job description,and give your evaluation on each point with the criteria below:  
    - Consider all points like required skills, experience,etc that are needed for the job role.
    - Calculate the score to be given (out of 5) for every point based on evaluation at the beginning of each point with a detailed explanation.  
    - If the resume aligns with the job description point, mark it with ✅ and provide a detailed explanation.  
    - If the resume doesn't align with the job description point, mark it with ❌ and provide a reason for it.  
    - If a clear conclusion cannot be made, use a ⚠️ sign with a reason.  
    - The Final Heading should be "Suggestions to improve your resume:" and give where and what the candidate can improve to be selected for that job role.

    # Inputs:
    Candidate Resume: {resume_text}
    ---
    Job Description: {job_desc_text}

    # Output:
    - Each any every point should be given a score (example: 3/5 ). 
    - Mention the scores and  relevant emoji at the beginning of each point and then explain the reason.
    """
    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=1,
        max_completion_tokens=8192,
        top_p=1,
        reasoning_effort="medium",
        # stream=True,
        stop=None
    )
    return response.choices[0].message.content


def extract_scores(text):
    pattern = r'(\d+(?:\.\d+)?)/5'
    scores = re.findall(pattern, text)
    return [float(score) for score in scores]


# Displays Form only if the form is not submitted
if not st.session_state.form_submitted:
    with st.form("my_form"):

        # Taking input a Resume (PDF) file
        resume_file = st.file_uploader(
            label="Upload your Resume/CV in PDF format", type="pdf")

        # Taking input Job Description
        st.session_state.job_desc = st.text_area(
            "Enter the Job Description of the role you are applying for:", placeholder="Job Description...")

        # Form Submission Button
        submitted = st.form_submit_button("Analyze")
        if submitted:

            #  Allow only if Both Resume and Job Description are Submitted
            if st.session_state.job_desc and resume_file:
                st.info("Extracting Information")

                # Calling the function to extract text from Resume
                st.session_state.resume = extract_text_from_pdf(resume_file)

                st.session_state.form_submitted = True
                st.rerun()                 # Refresh the page to close the form and give results

            # Donot allow if not uploaded
            else:
                st.warning(
                    "Please Upload both Resume and Job Description to analyze")


if st.session_state.form_submitted:
    score_place = st.info("Generating Scores...")

    # Call the function to get ATS Score
    ats_score = analyze_resume(
        st.session_state.resume, st.session_state.job_desc)

    col1, col2 = st.columns(2, border=True)
    with col1:
        st.write("Few ATS uses this score to shortlist candidates, Similarity Score:")
        st.subheader(str(ats_score))

    # Call the function to get the Analysis Report from LLM (Groq)
    report = get_report(st.session_state.resume, st.session_state.job_desc)

    # Calculate the Average Score from the LLM Report
    # Example : [3/5, 4/5, 5/5,...]
    report_scores = extract_scores(report)
    avg_score = sum(report_scores) / (5*len(report_scores))  # Example: 2.4

    with col2:
        st.write("Total Average score according to our AI report:")
        st.subheader(str(avg_score))
    score_place.success("Scores generated successfully!")

    st.subheader("AI Generated Analysis Report:")

    # Displaying Report
    st.markdown(f"""
            <div style='text-align: left; background-color: #000000; padding: 10px; border-radius: 10px; margin: 5px 0;'>
                {report}
            </div>
            """, unsafe_allow_html=True)

    # Download Button
    st.download_button(
        label="Download Report",
        data=report,
        file_name="report.txt",
        icon=":material/download:",
    )
