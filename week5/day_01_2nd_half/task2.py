
import json
import sqlite3
from datetime import datetime
from pathlib import Path

import httpx
import tiktoken
from fastapi import FastAPI, HTTPException

app = FastAPI()

OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "llama3.2:1b"

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
DB_PATH = BASE_DIR / "usage.db"

with open(CONFIG_PATH, "r") as file:
    pricing = json.load(file)

encoding = tiktoken.get_encoding("cl100k_base")


def init_db():
    with sqlite3.connect(DB_PATH) as connection:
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


def count_tokens(messages, model):
    if model not in pricing:
        raise HTTPException(status_code=400, detail="Unsupported model")

    token_count = 2

    for message in messages:
        token_count += 4
        token_count += len(encoding.encode(str(message.get("role", ""))))
        token_count += len(encoding.encode(str(message.get("content", ""))))

    context_limit = pricing[model]["context_limit"]

    if token_count > context_limit:
        raise HTTPException(
            status_code=413,
            detail="Request exceeds model context limit"
        )

    return token_count


def calculate_cost(model, prompt_tokens, completion_tokens):
    input_price = pricing[model]["input_price"]
    output_price = pricing[model]["output_price"]

    cost = (
        prompt_tokens * input_price / 1_000_000
        + completion_tokens * output_price / 1_000_000
    )

    return cost


def save_usage(model, prompt_tokens, completion_tokens, total_tokens, cost):
    with sqlite3.connect(DB_PATH) as connection:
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


def check_daily_budget():
    today = datetime.now().date().isoformat()

    with sqlite3.connect(DB_PATH) as connection:
        result = connection.execute("""
            SELECT COALESCE(SUM(cost), 0)
            FROM usage
            WHERE DATE(timestamp) = ?
        """, (today,)).fetchone()

    daily_cost = result[0]
    daily_budget = pricing["daily_budget"]

    if daily_cost >= daily_budget:
        raise HTTPException(
            status_code=429,
            detail="Daily usage budget exceeded"
        )


async def call_ollama(messages):
    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False
    }

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(OLLAMA_URL, json=payload)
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


def compare_tokens(estimated_tokens, actual_tokens):
    return {
        "estimated_tokens": estimated_tokens,
        "actual_tokens": actual_tokens,
        "difference": actual_tokens - estimated_tokens
    }


def track_usage(response, model):
    prompt_tokens = response.get("prompt_eval_count", 0)
    completion_tokens = response.get("eval_count", 0)
    total_tokens = prompt_tokens + completion_tokens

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


@app.post("/chat")
async def chat(messages: list[dict]):
    if not messages:
        raise HTTPException(
            status_code=400,
            detail="Messages cannot be empty"
        )

    estimated_tokens = count_tokens(messages, OLLAMA_MODEL)

    check_daily_budget()

    response = await call_ollama(messages)

    usage = track_usage(response, OLLAMA_MODEL)

    return {
        "message": response.get("message", {}).get("content", ""),
        "estimated_input_tokens": estimated_tokens,
        "usage": usage,
        "comparison": compare_tokens(
            estimated_tokens,
            usage["prompt_tokens"]
        )
    }


@app.get("/usage")
async def get_usage():
    today = datetime.now().date().isoformat()

    with sqlite3.connect(DB_PATH) as connection:
        result = connection.execute("""
            SELECT
                COALESCE(SUM(total_tokens), 0),
                COALESCE(SUM(cost), 0)
            FROM usage
            WHERE DATE(timestamp) = ?
        """, (today,)).fetchone()

    return {
        "date": today,
        "total_tokens": result[0],
        "total_cost_usd": round(result[1], 8)
    }


init_db()
