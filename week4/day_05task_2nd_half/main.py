
import re
from io import BytesIO
from fastapi import UploadFile, File, Form
from pypdf import PdfReader
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import asyncio
import tiktoken
import httpx
import os
from dotenv import load_dotenv
app = FastAPI()
load_dotenv()

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:1b")
async def call_ollama(messages, json_mode=False):
    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False
    }
    if json_mode:
        payload["format"] = "json"

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                OLLAMA_URL,
                json=payload
            )

            response.raise_for_status()
            return response.json()

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=503,
            detail="Local LLM request timed out"
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Could not connect to Ollama"
        )

    except httpx.HTTPStatusError:
        raise HTTPException(
            status_code=502,
            detail="Local LLM returned an error"
        )
config_path = Path(__file__).with_name("config.json")

with open(config_path, "r") as file:
    pricing = json.load(file)

def init_db():
    connection = sqlite3.connect("usage.db")

    connection.execute("""
        CREATE TABLE IF NOT EXISTS usage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            model TEXT,
            prompt_tokens INTEGER,
            completion_tokens INTEGER,
            total_tokens INTEGER,
            cost REAL
        )
    """)

    connection.commit()
    connection.close()

def save_usage(model, prompt_tokens, completion_tokens, total_tokens, cost):
    connection = sqlite3.connect("usage.db")

    connection.execute("""
        INSERT INTO usage
        (timestamp, model, prompt_tokens, completion_tokens, total_tokens, cost)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().isoformat(),
        model,
        prompt_tokens,
        completion_tokens,
        total_tokens,
        cost
    ))

    connection.commit()
    connection.close()

def calculate_cost(model, prompt_tokens, completion_tokens):
    input_price = pricing[model]["input_price"]
    output_price = pricing[model]["output_price"]

    cost = (
        (prompt_tokens * input_price / 1_000_000) +
        (completion_tokens * output_price / 1_000_000)
    )

    return cost

def track_usage(response, model):
    check_daily_budget()
    usage = response["usage"]

    prompt_tokens = usage["prompt_tokens"]
    completion_tokens = usage["completion_tokens"]
    total_tokens = usage["total_tokens"]

    cost = calculate_cost(
        model,
        prompt_tokens,
        completion_tokens
    )

    save_usage(
        model,
        prompt_tokens,
        completion_tokens,
        total_tokens,
        cost
    )

    return {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "cost_usd": round(cost, 8)
    }
def compare_tokens(estimated_tokens, actual_tokens):
    difference = actual_tokens - estimated_tokens

    return {
        "estimated_tokens": estimated_tokens,
        "actual_tokens": actual_tokens,
        "difference": difference
    }

def check_daily_budget():
    connection = sqlite3.connect("usage.db")

    today = datetime.now().date().isoformat()

    result = connection.execute("""
        SELECT COALESCE(SUM(cost), 0)
        FROM usage
        WHERE DATE(timestamp) = ?
    """, (today,)).fetchone()

    connection.close()

    daily_cost = result[0]
    daily_budget = pricing["daily_budget"]

    if daily_cost >= daily_budget:
        raise HTTPException(
            status_code=429,
            detail="Daily usage budget exceeded"
        )
init_db()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def count_tokens(messages, model):
    encoding = tiktoken.encoding_for_model(model)

    token_count = 0

    for message in messages:
        token_count += 4
        token_count += len(encoding.encode(message["role"]))
        token_count += len(encoding.encode(message["content"]))

    token_count += 2

    context_limits = {
        "gpt-4o-mini": 128000,
        "gpt-4o": 128000
    }

    limit = context_limits.get(model)

    if limit is None:
        raise ValueError("Unsupported model")

    if token_count > limit:
        raise HTTPException(
            status_code=413,
            detail="Request exceeds model context limit"
        )

    return token_count

async def generate_response(request: Request):
    words = [
        "Hello", "welcome", "to", "the", "LLM",
        "streaming", "application", "built", "using", "FastAPI."
    ]

    try:
        for word in words:
            if await request.is_disconnected():
                break

            yield f"data: {word} \n\n"
            await asyncio.sleep(0.5)

        if not await request.is_disconnected():
            yield "data: [DONE]\n\n"

    except asyncio.CancelledError:
        return


@app.post("/chat/stream")
async def chat_stream(request: Request):
    return StreamingResponse(
        generate_response(request),
        media_type="text/event-stream"
    )


@app.get("/health")
async def health():
    return {"status": "healthy"}
@app.post("/chat")
async def chat(messages: list[dict]):
    check_daily_budget()

    estimated_tokens = count_tokens(
        messages,
        "gpt-4o-mini"
    )

    response = await call_ollama(messages)

    answer = response["message"]["content"]

    prompt_tokens = response.get("prompt_eval_count", 0)
    completion_tokens = response.get("eval_count", 0)

    usage = {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": prompt_tokens + completion_tokens
    }
    cost = calculate_cost(
    OLLAMA_MODEL,
    prompt_tokens,
    completion_tokens
    )

    save_usage(
    OLLAMA_MODEL,
    prompt_tokens,
    completion_tokens,
    prompt_tokens + completion_tokens,
    cost
    )
    return {
        "message": answer,
        "usage": usage,
        "comparison": compare_tokens(
            estimated_tokens,
            prompt_tokens
        ),
        "cost_usd": cost
    }
@app.post("/chat/test")
async def test_chat():
    check_daily_budget()

    messages = [
        {"role": "user", "content": "Explain Python briefly"}
    ]

    estimated_tokens = count_tokens(messages, "gpt-4o-mini")

    mock_response = {
        "usage": {
            "prompt_tokens": estimated_tokens,
            "completion_tokens": 20,
            "total_tokens": estimated_tokens + 20
        }
    }

    usage_result = track_usage(mock_response, "gpt-4o-mini")

    comparison = compare_tokens(
        estimated_tokens,
        usage_result["prompt_tokens"]
    )

    return {
        "message": "Mock chat completed successfully",
        "usage": usage_result,
        "comparison": comparison
    }
@app.get("/usage")
async def get_usage():
    connection = sqlite3.connect("usage.db")

    today = datetime.now().date().isoformat()

    result = connection.execute("""
        SELECT
            COALESCE(SUM(total_tokens), 0),
            COALESCE(SUM(cost), 0)
        FROM usage
        WHERE DATE(timestamp) = ?
    """, (today,)).fetchone()

    connection.close()

    return {
        "date": today,
        "total_tokens": result[0],
        "total_cost_usd": round(result[1], 8)
    }
@app.post("/analyze")
async def analyze_resume(
    file: UploadFile = File(...),
    job_description: str = Form(...)
):
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    content = await file.read()

    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File size exceeds 5 MB")

    try:
        reader = PdfReader(BytesIO(content))
        resume_text = "\n".join(
            page.extract_text() or "" for page in reader.pages
        )
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid PDF file")

    if not resume_text.strip():
        raise HTTPException(status_code=400, detail="No readable text found in PDF")

    prompt = [
        {
            "role": "system",
            "content": (
                "Extract resume information as valid JSON with keys: "
                "candidate_name, skills, years_of_experience. "
                "Do not invent information. Use null if missing."
            )
        },
        {
            "role": "user",
            "content": f"Resume:\n{resume_text}\n\nJob description:\n{job_description}"
        }
    ]

    response = await call_ollama(prompt, json_mode=True)
    answer = response["message"]["content"]

    try:
        structured_data = json.loads(answer)
    except json.JSONDecodeError:
        raise HTTPException(status_code=502, detail="LLM returned invalid JSON")

    resume_skills = [
        skill.lower() for skill in structured_data.get("skills", [])
    ]
    job_words = set(re.findall(r"[a-zA-Z]+", job_description.lower()))
    matched_skills = [skill for skill in resume_skills if skill in job_words]

    score = round(
        len(matched_skills) / max(len(resume_skills), 1) * 100
    )

    return {
        "structured_output": structured_data,
        "match_score": score,
        "matched_skills": matched_skills,
        "reasoning": f"{len(matched_skills)} out of {len(resume_skills)} extracted skills matched the job description."
    }