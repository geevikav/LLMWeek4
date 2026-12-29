# LLM Streaming Application

## Purpose
This project demonstrates a simple LLM-style chat application using FastAPI and Server-Sent Events (SSE). It streams responses word by word to the client.

## Architecture
- **FastAPI:** Handles API requests.
- **Server-Sent Events (SSE):** Sends streaming responses.
- **HTML:** Provides the frontend interface.
- **AsyncIO:** Handles asynchronous response streaming.

## Setup

### Requirements
- Python 3.10+
- FastAPI
- Uvicorn

### Install dependencies

```bash
pip install fastapi uvicorn
```

## Run the Application

Open the terminal inside the project folder and run:

```bash
uvicorn main:app --reload
```

Open the API documentation:

http://127.0.0.1:8000/docs

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Checks API status |
| POST | `/chat/stream` | Streams response using SSE |

## Example Request

```bash
curl.exe -N -X POST http://127.0.0.1:8000/chat/stream
```

## Expected Output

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

## Limitations
- The current streaming response uses predefined sample words.
- It does not generate responses from a real LLM.
- The application does not include authentication.
- The demo is intended for learning and testing.

## Fairness Note
The current application uses predefined text and does not make decisions about people. If an LLM is integrated in the future, its outputs should be checked for accuracy and potential bias. It should not be used as the only basis for important decisions.