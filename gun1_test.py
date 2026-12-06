import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

response = client.chat.completions.create(
    model="openai/gpt-oss-120b",
    messages=[
        {
            "role": "user",
            "content": "Bilişim Sistemleri ve Teknolojileri öğrencisi olarak otomasyon yolculuğuma başladım. Bana tek cümlelik teknik bir motivasyon ver."
        }
    ]
)

print(response.choices[0].message.content)