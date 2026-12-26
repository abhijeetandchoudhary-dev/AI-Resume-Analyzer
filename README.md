# AI Resume Analyzer

This project is an AI-powered resume analyzer that helps you evaluate how well a candidate's resume aligns with a job description. It provides a similarity score, a detailed analysis report, and suggestions for improvement.

## Features

- **Resume Parsing**: Extracts text from PDF resumes.
- **Similarity Score**: Calculates a cosine similarity score between the resume and the job description.
- **AI-Powered Analysis**: Generates a detailed report using a Large Language Model (LLM) to evaluate the resume against the job description.
- **Downloadable Reports**: Allows you to download the analysis report as a text file.

## Technologies Used

- **Streamlit**: For creating the web application interface.
- **Groq**: For accessing the LLM for analysis.
- **Sentence-Transformers**: For generating text embeddings.
- **Scikit-learn**: For calculating cosine similarity.
- **Pdfminer.six**: For extracting text from PDF files.

## Project Structure
```
.
├── .env.example
├── .gitignore
├── Hany Medhat try CV.pdf
├── job description.txt
├── main.py
├── pyproject.toml
├── README.md
├── report.txt
├── requirements.txt
├── uv.lock
```

## Installation

1. **Clone the repository**:

    ```bash
    git clone https://github.com/abhijeetandchoudhary-dev/AI-Resume-Analyzer.git
    cd AI-Resume-Analyzer
    ```

2. **Create a virtual environment and activate it**:

    ```bash
    python -m venv .venv
    .venv\Scripts\activate
    ```

3. **Install the required dependencies**:

    ```bash
    pip install -r requirements.txt
    ```

4. **Create a `.env` file**:
    Create a `.env` file in the root directory of the project and add your Groq API key to it. You can get your API key from the [Groq website](https://console.groq.com/keys).

    ```bash
    GROQ_API_KEY="your_groq_api_key_here"
    ```

## How to Run

Once you have completed the installation steps, you can run the application using the following command:

```bash
streamlit run main.py
```

## How to Use

1. **Upload a resume**:
    Upload the candidate's resume in PDF format.

2. **Enter the job description**:
    Paste the job description into the text area.

3. **Analyze**:
    Click the "Analyze" button to start the analysis.

4. **View the results**:
    The application will display the similarity score and a detailed analysis report.

5. **Download the report**:
    You can download the report as a text file by clicking the "Download Report" button.

## Contributing

Contributions are welcome! Please feel free to submit a pull request or open an issue if you have any suggestions or find any bugs.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.