# LLM Fundamentals – Task 1

## Models, Tokens and Cost

### Objective
To compare LLM families, measure token usage and estimate API costs.

### Models Compared
- GPT – OpenAI
- Claude – Anthropic
- Llama – Meta
- Gemini – Google

### Token Counting
Used the `tiktoken` library with `cl100k_base` to count tokens for five text types: sentence, paragraph, page, JSON and Tamil.

### Cost Estimation
Created a Python function to calculate input and output token costs.

Monthly estimate:
- Chats per day: 1000
- Monthly input tokens: 45,000,000
- Monthly output tokens: 12,000,000
- Estimated monthly cost: $13.95

### Context Window
All five sample texts fit within both 8K and 128K context windows.

### Recommendations
- Public customer support: GPT family.
- Private on-premise tool: Llama family.

### Libraries
- tiktoken
