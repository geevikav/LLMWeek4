
import os
import time
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")

if not api_key:
    raise ValueError("OpenRouter API key not found in .env")

client = OpenAI(
    api_key=api_key,
    base_url="https://openrouter.ai/api/v1"
)

MODEL = "openrouter/free"
MAX_TOKENS = 200

def ask_non_streaming(prompt):
    start_time = time.time()

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=MAX_TOKENS
    )

    total_time = time.time() - start_time
    answer = response.choices[0].message.content
    print("Model:", response.model)
    return answer, total_time


def ask_streaming(prompt):
    start_time = time.time()
    first_token_time = None
    chunks = []

    try:
        
        stream = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=MAX_TOKENS,
            stream=True
        )
        
        print("Streaming response: ", end="", flush=True)

        for chunk in stream:
            content = chunk.choices[0].delta.content

            if content:
                if first_token_time is None:
                    first_token_time = time.time() - start_time

                print(content, end="", flush=True)
                chunks.append(content)

    except Exception as e:
        print("\nStream interrupted:", e)

    total_time = time.time() - start_time
    final_text = "".join(chunks)

    return final_text, first_token_time, total_time


question = "Explain Python in simple words."

print("Non-streaming:")
normal_answer, normal_time = ask_non_streaming(question)
print(normal_answer)
print("Total time:", round(normal_time, 2), "seconds")

print("\nStreaming:")
stream_answer, first_token, stream_time = ask_streaming(question)

print("\nFirst token time:", round(first_token, 2) if first_token is not None else "Not received")
print("Total streaming time:", round(stream_time, 2), "seconds")

print("\nAnswers match:", normal_answer == stream_answer)
