## Task 2 – Manual Testing Results

| Failure case | Status code | Message |
|---|---:|---|
| LLM Timeout | 503 | LLM service temporarily unavailable. Please try again. |
| Rate Limit | 503 | LLM service temporarily unavailable. Please try again. |
| Invalid JSON Response | 502 | Unable to process LLM response. Please try again. |
| LLM Server Error | 502 | Unable to process LLM response. Please try again. |
| Resume Exceeds Token Limit | 413 | Resume exceeds the allowed token limit |

All five failure cases were tested manually using FastAPI Swagger UI. The API returned the expected status codes and friendly error messages.