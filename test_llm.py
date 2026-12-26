import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(
    api_key=os.environ["GEMINI_API_KEY"],
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    max_retries=0, timeout=30)  # fail fast and show the real error

r = client.chat.completions.create(
    model=os.getenv("LLM_MODEL", "gemini-3.8-flash"),
    messages=[{"role": "user", "content": "Say hello"}])
print(r.choices[0].message.content)