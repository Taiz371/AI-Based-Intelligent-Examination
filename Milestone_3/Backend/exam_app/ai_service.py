import os
import json
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from google import genai

# Automatically find and load the root .env file
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
env_path = BASE_DIR / '.env'
load_dotenv(dotenv_path=env_path)

def generate_questions_with_ai(topic, difficulty="Medium", mcq_count=5, short_count=0, extra_instructions=""):
    prompt = f"""
    Generate assessment questions for the topic: "{topic}".
    Difficulty Level: {difficulty}
    Generate:
    - {mcq_count} Multiple Choice Questions (MCQ)
    - {short_count} Short Answer Questions
    Extra Directives: {extra_instructions if extra_instructions else 'None'}

    Return ONLY a valid JSON array matching this exact schema:
    [
      {{
        "type": "MULTIPLE_CHOICE",
        "prompt": "Write question text here",
        "marks": 1,
        "difficulty": "{difficulty}",
        "options": [
          {{"text": "Option A text", "is_correct": true}},
          {{"text": "Option B text", "is_correct": false}},
          {{"text": "Option C text", "is_correct": false}},
          {{"text": "Option D text", "is_correct": false}}
        ],
        "explanation": "Brief explanation of why the answer is correct."
      }}
    ]
    """

    # 1. Try OpenAI API First
    openai_key = os.getenv("OPENAI_API_KEY")
    if openai_key:
        try:
            client = OpenAI(api_key=openai_key)
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
            )
            raw_content = response.choices[0].message.content.strip()
            if raw_content.startswith("```json"):
                raw_content = raw_content[7:-3].strip()
            elif raw_content.startswith("```"):
                raw_content = raw_content[3:-3].strip()
            return json.loads(raw_content)
        except Exception as e:
            print(f"OpenAI error: {e}. Falling back to Gemini...")

    # 2. Fallback to Google Gemini API
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key:
        try:
            client = genai.Client(api_key=gemini_key)
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )
            raw_content = response.text.strip()
            if raw_content.startswith("```json"):
                raw_content = raw_content[7:-3].strip()
            elif raw_content.startswith("```"):
                raw_content = raw_content[3:-3].strip()
            return json.loads(raw_content)
        except Exception as e:
            print(f"Gemini error: {e}")

    raise ValueError("No valid API key found in your .env file.")