
import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

BACKEND_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BACKEND_DIR / ".env")

API_KEY = os.getenv("GROQ_API_KEY")

MODEL_NAME = os.getenv(
    "GROQ_MODEL",
    "llama-3.3-70b-versatile"
)

client = None

if API_KEY:
    client = Groq(api_key=API_KEY)


def generate_ai_response(prompt: str):

    if client is None:
        raise RuntimeError(
            "Groq API key is missing. Check backend/.env"
        )

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are RoadGuard AI, an assistant for "
                        "road safety and public accountability. "
                        "Give accurate, clear and practical "
                        "information. Never invent detections, "
                        "locations, government actions or "
                        "complaint submission confirmations."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.3,
            max_completion_tokens=1024
        )

        answer = response.choices[0].message.content

        if not answer:
            raise RuntimeError("Groq returned an empty response.")

        return answer

    except Exception as error:
        raise RuntimeError(
            f"Groq API request failed: {str(error)}"
        )
