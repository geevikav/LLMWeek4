
import os
import time
import threading
import itertools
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

MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"
MAX_TOKENS = 200


def show_spinner(stop_event):
    for symbol in itertools.cycle("|/-\\"):
        if stop_event.is_set():
            break
        print("\rWaiting " + symbol, end="", flush=True)
        time.sleep(0.1)

    print("\r", end="", flush=True)


def typing_effect(text, delay=0.03):
    for char in text:
        print(char, end="", flush=True)
        time.sleep(delay)
    print()


def ask_non_streaming(prompt):
    start_time = time.time()
    stop_event = threading.Event()
    spinner_thread = threading.Thread(
        target=show_spinner, args=(stop_event,)
    )
    spinner_thread.start()

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=MAX_TOKENS,
            temperature=0
        )
    finally:
        stop_event.set()
        spinner_thread.join()

    answer = response.choices[0].message.content
    total_time = time.time() - start_time
    first_output_time = total_time

    print("Model:", response.model)

    return answer, first_output_time, total_time


def ask_streaming(prompt):
    start_time = time.time()
    first_token_time = None
    chunks = []

    try:
        stream = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=MAX_TOKENS,
            temperature=0,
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


question = "What is 2 + 2? Reply with only the answer."

print("Non-streaming:")
normal_answer, normal_first, normal_time = ask_non_streaming(question)

print("Answer: ", end="")
typing_effect(normal_answer)

print("First output time:", round(normal_first, 2), "seconds")
print("Total time:", round(normal_time, 2), "seconds")

print("\nStreaming:")
stream_answer, first_token, stream_time = ask_streaming(question)

print("\nFirst token time:",
      round(first_token, 2) if first_token is not None else "Not received")
print("Total streaming time:", round(stream_time, 2), "seconds")

print("\nAnswers match:", normal_answer == stream_answer)

print("\nWhy streaming improves UX:")
print("1. Users see responses immediately.")
print("2. It reduces perceived waiting time.")
print("3. Users can read while the response is generated.")
print("4. It makes the application feel faster and more interactive.")
