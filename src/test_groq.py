
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

response = client.chat.completions.create(
    model=os.environ["GROQ_MODEL"],
    messages=[
        {
            "role": "user",
            "content": "Explain what a knowledge graph is in two sentences."
        }
    ],
    temperature=0
)

print(response.choices[0].message.content)
