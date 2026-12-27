
import os
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from pydantic import ValidationError
from pypdf import PdfReader
from io import BytesIO
import tiktoken
import asyncio
import logging
import uuid
import json

load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if OPENAI_API_KEY:
    print("API key loaded successfully")
else:
    print("API key not found")

app = FastAPI()
encoding = tiktoken.get_encoding("cl100k_base")
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MAX_RESUME_TOKENS = 4000
LLM_TIMEOUT = 5
MAX_RETRIES = 2

MAX_CONCURRENT = 2
batch_semaphore = asyncio.Semaphore(MAX_CONCURRENT)

class ResumeData(BaseModel):
    candidate_name: str
    skills: list[str] = Field(min_length=1)
    years_of_experience: int = Field(ge=0, le=50)
    education: list[str]
    strengths: list[str]
    gaps: list[str]


@app.get("/health")
def health_check():
    return {"status": "healthy"}


def extract_section(text, start_marker, end_marker=None):
    if start_marker not in text:
        return []

    section = text.split(start_marker, 1)[1]

    if end_marker and end_marker in section:
        section = section.split(end_marker, 1)[0]

    return [
        line.strip()
        for line in section.splitlines()
        if line.strip()
    ]


def match_resume(resume, job_details):
    required_skills = job_details["required_skills"]
    candidate_skills = resume["skills"]

    matched_skills = [
        skill for skill in required_skills
        if skill.lower() in [s.lower() for s in candidate_skills]
    ]

    missing_skills = [
        skill for skill in required_skills
        if skill not in matched_skills
    ]

    if not required_skills:
        return {
            "candidate_name": resume["candidate_name"],
            "score": 0,
            "matched_skills": [],
            "missing_skills": [],
            "reasoning": "No matching skills found in job description."
        }

    score = round(
        len(matched_skills) / len(required_skills) * 100
    )

    return {
        "candidate_name": resume["candidate_name"],
        "score": score,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "reasoning": f"Matched {len(matched_skills)} out of {len(required_skills)} required skills."
    }

class RateLimitError(Exception):
    pass


async def mock_llm_call(resume_text, scenario):
    if scenario == "timeout":
        await asyncio.sleep(LLM_TIMEOUT + 2)

    elif scenario == "rate_limit":
        raise RateLimitError("Rate limit exceeded")

    elif scenario == "invalid_json":
        return "This is not valid JSON"

    elif scenario == "server_error":
        raise Exception("LLM service unavailable")

    return json.dumps({
        "status": "success",
        "message": "Resume processed successfully"
    })
async def call_llm_with_retry(resume_text, scenario):
    last_error = None

    for attempt in range(MAX_RETRIES + 1):
        try:
            response = await asyncio.wait_for(
                mock_llm_call(resume_text, scenario),
                timeout=LLM_TIMEOUT
            )

            result = json.loads(response)
            return result

        except asyncio.TimeoutError:
            last_error = "timeout"
            logger.warning("LLM timeout. Attempt %s", attempt + 1)

        except RateLimitError:
            last_error = "rate_limit"
            logger.warning("Rate limit. Attempt %s", attempt + 1)

        except json.JSONDecodeError:
            last_error = "invalid_json"
            logger.warning("Invalid JSON. Attempt %s", attempt + 1)

        except Exception:
            last_error = "server_error"
            logger.warning("LLM error. Attempt %s", attempt + 1)

    if last_error in ["timeout", "rate_limit"]:
        raise HTTPException(
            status_code=503,
            detail="LLM service temporarily unavailable. Please try again."
        )

    raise HTTPException(
        status_code=502,
        detail="Unable to process LLM response. Please try again."
    )
@app.post("/analyze")
async def analyze_resume(
    resume: UploadFile = File(...),
    job_description: str = Form(...),
    scenario: str = Form("success")
):
    request_id = str(uuid.uuid4())
    logger.info("Request started: %s", request_id)
    if resume.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    resume_content = await resume.read()

    if len(resume_content) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="File size must be below 5 MB"
        )

    try:
        pdf_reader = PdfReader(BytesIO(resume_content))
        resume_text = ""

        for page in pdf_reader.pages:
            resume_text += page.extract_text() or ""

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid or corrupted PDF file"
        )

    if not resume_text.strip():
        raise HTTPException(
            status_code=400,
            detail="No readable text found in PDF"
        )

    candidate_name = None

    for line in resume_text.splitlines():
        if line.startswith("Name:"):
            candidate_name = line.replace("Name:", "").strip()
            break

    skills = extract_section(
        resume_text, "Skills:", "Experience:"
    )

    education = extract_section(
        resume_text, "Education:", "Skills:"
    )

    strengths = extract_section(
        resume_text, "Strengths:", "Experience:"
    )

    years_of_experience = 0

    if "Experience:" in resume_text:
        experience_text = resume_text.split("Experience:", 1)[1].strip()
        experience_value = experience_text.split()[0]

        if experience_value.isdigit():
            years_of_experience = int(experience_value)

    job_details = {
        "required_skills": [
            skill for skill in [
                "Python", "SQL", "Machine Learning", "Pandas",
                "Excel", "Power BI", "Tableau", "Data Analysis",
                "Deep Learning", "Problem Solving"
            ]
            if skill.lower() in job_description.lower()
        ]
    }

    try:
        resume_data = ResumeData(
            candidate_name=candidate_name or "Unknown",
            skills=skills,
            years_of_experience=years_of_experience,
            education=education,
            strengths=strengths,
            gaps=job_details["required_skills"]
        )
    except ValidationError as e:
        raise HTTPException(
            status_code=422,
            detail=e.errors()
        )

    match_result = match_resume(
        resume_data.model_dump(), job_details
    )

    resume_data.gaps = match_result["missing_skills"]

    input_text = resume_text + job_description
    token_count = len(encoding.encode(input_text))
    if len(encoding.encode(resume_text)) > MAX_RESUME_TOKENS:
        logger.warning("Resume token limit exceeded: %s", request_id)
        raise HTTPException(
            status_code=413,
            detail="Resume exceeds the allowed token limit"
        )
    llm_result = await call_llm_with_retry(resume_text, scenario)
    estimated_cost = (token_count / 1_000_000) * 0.15
    logger.info("Request completed: %s", request_id)
    
    return {
        "message": "Resume analyzed successfully",
        "llm_result": llm_result,
        "request_id": request_id,
        "resume_text": resume_text,
        "candidate_name": resume_data.candidate_name,
        "skills": resume_data.skills,
        "years_of_experience": resume_data.years_of_experience,
        "education": resume_data.education,
        "strengths": resume_data.strengths,
        "gaps": resume_data.gaps,
        "filename": resume.filename,
        "job_description": job_description,
        "match_result": match_result,
        "token_usage": {
            "total_tokens": token_count
        },
        "estimated_cost_usd": estimated_cost
    }
@app.post("/analyze-batch")
async def analyze_batch(
    resumes: list[UploadFile] = File(...),
    job_description: str = Form(...),
    scenario: str = Form("success")
):
    async def process_resume(resume):
        async with batch_semaphore:
            try:
                result = await analyze_resume(
                    resume, job_description, scenario
                )
                return {
                    "filename": resume.filename,
                    "status": "success",
                    "result": result
                }

            except HTTPException as e:
                return {
                    "filename": resume.filename,
                    "status": "failed",
                    "status_code": e.status_code,
                    "message": e.detail
                }

    results = await asyncio.gather(
        *[process_resume(resume) for resume in resumes]
    )

    return {
        "total_resumes": len(resumes),
        "results": results
    }