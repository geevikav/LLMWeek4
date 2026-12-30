
import os
from dotenv import load_dotenv
from openai import OpenAI
from anthropic import Anthropic

load_dotenv()

openai_key = os.getenv("OPENAI_API_KEY")
anthropic_key = os.getenv("ANTHROPIC_API_KEY")

if not openai_key:
    raise ValueError("OpenAI API key not found in .env")

if not anthropic_key:
    raise ValueError("Anthropic API key not found in .env")

openai_client = OpenAI(api_key=openai_key)
claude_client = Anthropic(api_key=anthropic_key)

OPENAI_MODEL = "gpt-4o-mini"
CLAUDE_MODEL = "claude-sonnet-4-5"

def ask_openai(prompt):
    response = openai_client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=500
    )
    return response

def ask_claude(prompt, system):
    response = claude_client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}],
        system=system
    )
    return response

questions = [
    "What is Python?",
    "Explain machine learning in simple words.",
    "What is the difference between AI and LLM?"
]

system_prompt = "You are a helpful AI assistant. Answer clearly and simply."

for i, question in enumerate(questions, 1):
    print(f"\nQuestion {i}: {question}")

    try:
        openai_response = ask_openai(question)
        print("\nOpenAI Model:", OPENAI_MODEL)
        print("OpenAI Answer:", openai_response.choices[0].message.content)
        print("OpenAI Token Usage:", openai_response.usage)
    except Exception as e:
        print("\nOpenAI Error:", e)

    try:
        claude_response = ask_claude(question, system_prompt)
        print("\nClaude Model:", CLAUDE_MODEL)
        print("Claude Answer:", claude_response.content[0].text)
        print("Claude Token Usage:", claude_response.usage)
    except Exception as e:
        print("\nClaude Error:", e)