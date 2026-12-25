import os
from pathlib import Path
from dotenv import load_dotenv
from anthropic import Anthropic

load_dotenv(Path(__file__).parent / ".env")

client = Anthropic()

response = client.messages.create(
    model=os.getenv("CLAUDE_MODEL"),
    max_tokens=256,
    messages=[
        {
            "role": "user",
            "content": "Reply with: TripAgent AI is connected successfully."
        }
    ]
)

for block in response.content:
    if block.type == "text":
        print(block.text)

print("Input tokens:", response.usage.input_tokens)
print("Output tokens:", response.usage.output_tokens)