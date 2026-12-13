import os
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq


load_dotenv(Path(__file__).resolve().parent / ".env")

MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")


def get_llm_client():

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise RuntimeError("GROQ_API_KEY is missing")

    return Groq(
        api_key=api_key,
        timeout=30.0,
        max_retries=2
    )


def generate_response(system_prompt, user_prompt):

    client = get_llm_client()

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],
        temperature=0.3,
        max_completion_tokens=1024
    )

    content = response.choices[0].message.content

    if not content:
        raise RuntimeError("LLM returned an empty response")

    return content.strip()


if __name__ == "__main__":

    result = generate_response(
        "You are a simulated PhonePe business AI agent.",
        "Suggest a potential partnership with a food delivery company in two sentences."
    )

    print("\nLLM Response:\n")
    print(result)