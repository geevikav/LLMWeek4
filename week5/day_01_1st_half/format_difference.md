# API Request and Response Format Differences

| Feature | OpenAI API | Anthropic Claude API |
|---|---|---|
| SDK | openai | anthropic |
| Client creation | `OpenAI(api_key=api_key)` | `Anthropic(api_key=api_key)` |
| API method | `chat.completions.create()` | `messages.create()` |
| Model parameter | `model=MODEL` | `model=MODEL` |
| Prompt parameter | `messages` | `messages` |
| System prompt | Inside messages using system role | Separate `system` parameter |
| Response text | `response.choices[0].message.content` | `response.content[0].text` |
| Token usage | `response.usage` | `response.usage` |

## Observation

OpenAI uses the `chat.completions.create()` method to send prompts and generate responses. The generated text is accessed through `response.choices[0].message.content`, and token information is available through `response.usage`.

Anthropic Claude uses the `messages.create()` method. The system prompt is passed separately using the `system` parameter. The generated text is accessed through `response.content[0].text`, and token information is available through `response.usage`.

Both APIs were tested with the same three questions. However, live responses could not be generated because the API accounts had insufficient credits.
