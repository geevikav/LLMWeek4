# API Request and Response Format

| Feature | OpenRouter API |
|---|---|
| SDK | openai |
| Client creation | `OpenAI(api_key=api_key, base_url=...)` |
| API method | `chat.completions.create()` |
| Model parameter | `model=MODEL` |
| Prompt parameter | `messages` |
| Token limit | `max_tokens=500` |
| Response text | `response.choices[0].message.content` |
| Token usage | `response.usage` |
| Cost tracking | `response.usage.cost` |

## Observation

OpenRouter provides an OpenAI-compatible API format. It allows us to send prompts using the `chat.completions.create()` method.

Three questions were tested using the OpenRouter free model router.

The generated text was accessed through `response.choices[0].message.content`. Prompt tokens, completion tokens, total tokens and estimated cost were also displayed.

A maximum output token limit of 500 was set to control token usage. All three questions received responses successfully, and the reported cost was zero for the test requests.