
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import asyncio

app = FastAPI()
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
