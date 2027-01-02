
import os
import httpx
from dotenv import load_dotenv
from openai import OpenAI, APIStatusError
from tenacity import retry, wait_exponential, stop_after_attempt
from tenacity import retry_if_exception

# Load existing OpenRouter API key
load_dotenv(r"C:\genAi\LLM\week5\day_01_1st_half\.env")

api_key = os.getenv("OPENROUTER_API_KEY")

if not api_key:
    raise ValueError("OPENROUTER_API_KEY not found in .env")

client = OpenAI(
    api_key=api_key,
    base_url="https://openrouter.ai/api/v1"
)

MODEL = "openrouter/free"


# Retry only on 429 and 5xx errors
def should_retry(exception):
    if isinstance(exception, APIStatusError):
        return (
            exception.status_code == 429
            or 500 <= exception.status_code < 600
        )
    return False


# Log every retry attempt and waiting time
def log_retry(retry_state):
    print(
        f"Attempt {retry_state.attempt_number} failed "
        f"-> wait {retry_state.next_action.sleep:.0f} s"
    )


# Retry configuration
retry_settings = {
    "wait": wait_exponential(min=1, max=20),
    "stop": stop_after_attempt(5),
    "retry": retry_if_exception(should_retry),
    "before_sleep": log_retry,
    "reraise": True
}


# Actual OpenRouter API call
@retry(**retry_settings)
def call_llm():
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "user", "content": "Explain Python in two lines."}
        ]
    )
    return response.choices[0].message.content


# Simulate 429 errors twice and then succeed
mock_attempts = 0


@retry(**retry_settings)
def mock_api_call():
    global mock_attempts
    mock_attempts += 1

    if mock_attempts <= 2:
        raise APIStatusError(
            "Rate limit exceeded",
            response=httpx.Response(
                429,
                request=httpx.Request(
                    "POST", "https://example.com"
                )
            ),
            body=None
        )

    print(f"Attempt {mock_attempts} succeeded")
    return "Request successful"


# Test that 400 and 401 are not retried
def test_no_retry(status_code):
    attempts = 0

    @retry(**retry_settings)
    def failing_call():
        nonlocal attempts
        attempts += 1

        raise APIStatusError(
            f"HTTP {status_code}",
            response=httpx.Response(
                status_code,
                request=httpx.Request(
                    "POST", "https://example.com"
                )
            ),
            body=None
        )

    try:
        failing_call()
    except APIStatusError:
        print(
            f"HTTP {status_code}: attempts = {attempts} "
            "(not retried)"
        )


if __name__ == "__main__":

    print("Mock retry test:")
    print(mock_api_call())

    print("\nChecking 400 and 401:")
    test_no_retry(400)
    test_no_retry(401)

    print("\nCalling OpenRouter API:")
    try:
        print(call_llm())
    except Exception as error:
        print("API call failed:", error)

    print("\nExponential backoff and jitter:")
    print("1. Exponential backoff increases waiting time after failures.")
    print("2. The waiting time increases from 1 to 2 to 4 seconds.")
    print("3. Jitter adds random variation to retry waiting times.")
    print("4. This prevents many clients from retrying simultaneously.")
