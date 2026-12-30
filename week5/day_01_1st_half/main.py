import os
from dotenv import load_dotenv
from openai import OpenAI
import time
load_dotenv()

openrouter_key = os.getenv("OPENROUTER_API_KEY")

if not openrouter_key:
    raise ValueError("OpenRouter API key not found in .env")

client = OpenAI(
    api_key=openrouter_key,
    base_url="https://openrouter.ai/api/v1"
)
MODEL = "openrouter/free"
MAX_TOKENS = 500

def ask_model(prompt):
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        max_tokens=MAX_TOKENS
    )
    return response


questions = [
    "What is Python?",
    "What is machine learning?",
    "What is an LLM?"
]

for i, question in enumerate(questions, 1):
    print(f"\nQuestion {i}: {question}")

    try:
        response = ask_model(question)

        answer = response.choices[0].message.content

        print("\nModel:", response.model)
        print("Answer:", answer if answer else "No text response received")
        print("Prompt Tokens:", response.usage.prompt_tokens)
        print("Completion Tokens:", response.usage.completion_tokens)
        print("Total Tokens:", response.usage.total_tokens)
        print("Cost:", getattr(response.usage, "cost", "Not available"))

    except Exception as e:
        print("\nError:", e)
    time.sleep(10)