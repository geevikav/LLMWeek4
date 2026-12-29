# AI Resume Analyzer with LLM Usage Tracking

## Purpose

This project is a FastAPI-based application that demonstrates resume analysis using a local LLM (Ollama). It accepts a PDF resume and job description, extracts structured candidate information, calculates a job-match score, and provides reasoning for the result.

The application also demonstrates LLM chat, response streaming, token usage tracking, and estimated cost monitoring.

## Architecture

- **FastAPI:** Handles API requests and file uploads.
- **Ollama:** Runs the local LLM (`llama3.2:1b`) for resume extraction and chat responses.
- **PDF Processing:** Extracts text from uploaded PDF resumes using pypdf.
- **Resume Analysis:** Returns structured candidate information in JSON format.
- **Job Matching:** Compares extracted skills with the job description and calculates a match score.
- **SQLite:** Stores token usage and estimated cost information.
- **Server-Sent Events (SSE):** Demonstrates streaming responses.
- **HTML:** Provides the streaming frontend.

## Requirements

- Python 3.10+
- FastAPI
- Uvicorn
- Ollama
- pypdf
- httpx
- tiktoken

## Setup

### 1. Install Python dependencies

```bash
pip install fastapi uvicorn pypdf httpx tiktoken python-dotenv
```

### 2. Install and start Ollama

Install Ollama and download the model:

```bash
ollama pull llama3.2:1b
```

Make sure Ollama is running locally.

### 3. Configuration

The application currently uses these Ollama settings in `main.py`:

- Ollama URL: `http://localhost:11434/api/chat`
- Model: `llama3.2:1b`

The `config.json` file contains model pricing and the daily usage budget.

Do not commit private API keys or secrets to GitHub.

## Run the Application

Open the terminal inside the project folder:

```bash
uvicorn main:app --reload
```

Open the API documentation:

http://127.0.0.1:8000/docs

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Checks application status |
| POST | `/analyze` | Uploads and analyzes a PDF resume |
| POST | `/chat` | Sends messages to the local LLM |
| POST | `/chat/stream` | Streams a sample response using SSE |
| POST | `/chat/test` | Tests usage tracking with a mock response |
| GET | `/usage` | Returns today's token usage and estimated cost |

## Resume Analysis

The `/analyze` endpoint accepts:

- A PDF resume.
- A job description.

It validates the uploaded file, extracts resume text, and sends the content to the local LLM.

The response includes:

- Structured candidate information.
- Job-match score.
- Matched skills.
- Reasoning for the match score.

### Example cURL Request

```bash
curl.exe -X POST "http://127.0.0.1:8000/analyze" -F "file=@sample_resume.pdf;type=application/pdf" -F "job_description=Looking for Python, SQL and Machine Learning skills"
```

## Streaming Demo

The `/chat/stream` endpoint demonstrates Server-Sent Events (SSE).

Example request:

```bash
curl.exe -N -X POST http://127.0.0.1:8000/chat/stream
```

Expected output:

```text
data: Hello
data: welcome
data: to
data: the
data: LLM
data: streaming
data: application
data: built
data: using
data: FastAPI.
data: [DONE]
```

## Usage Tracking

The application uses SQLite to store:

- Prompt tokens.
- Completion tokens.
- Total tokens.
- Estimated cost.
- Request timestamp.
The `/usage` endpoint displays the total token usage and estimated cost for the current day.

## Limitations

- Resume analysis depends on the quality of extracted PDF text.
- Scanned PDFs without readable text are not supported.
- The LLM may return inaccurate or incomplete information.
- Match scores are estimates based on extracted skills and job-description keywords.
- The streaming endpoint currently uses predefined sample words.
- The application does not include authentication.
- Ollama must be running locally for LLM features.

## Fairness Note

Resume analysis may produce inaccurate or biased results. The match score should be treated as an estimate, not a final hiring decision. Human review is necessary. Automated results should not be the sole basis for employment decisions.

## Demo Evidence

Screenshots of successful resume analysis and a failure case are included in the project folder. A short screen recording is also included.