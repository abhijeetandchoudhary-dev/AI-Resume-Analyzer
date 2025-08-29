import streamlit as st
from pdfminer.high_level import extract_text
# To generate Embeddings of text
from sentence_transformers import SentenceTransformer
# To get Similarity Score of Resume and Job Description
from sklearn.metrics.pairwise import cosine_similarity
from groq import Groq                             # API to use LLM's
# To perform Regular Expression Functions
import re
# Loading API Key from .env file
from dotenv import load_dotenv
import os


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
