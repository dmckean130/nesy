from dotenv import load_dotenv; load_dotenv()
from groq import Groq
r = Groq().chat.completions.create(
    model="openai/gpt-oss-120b",
    messages=[{"role": "user", "content": "Say OK."}],
    temperature=0,
)
print(r.choices[0].message.content)
