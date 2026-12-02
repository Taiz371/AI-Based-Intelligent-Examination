

import os

from dotenv import load_dotenv                          # reads keys from the .env file
from google import genai                                # Google SDK: used only to LIST models
from langchain_google_genai import ChatGoogleGenerativeAI   # LangChain wrapper for Gemini
from langchain_openai import ChatOpenAI                 # LangChain wrapper for ChatGPT
from openai import OpenAI                               # OpenAI SDK: used only to LIST models

# IMPORTANT: must run before os.getenv(), otherwise the keys will be None
load_dotenv()

# ---------- API keys ----------
OPENAI_KEY = os.getenv("OPENAI_API_KEY")
# Accept either variable name for the Gemini key
GEMINI_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

# Optional overrides: set OPENAI_MODEL / GEMINI_MODEL in .env to force a model.
# If they are not set (None), the script picks one automatically below.
OPENAI_MODEL = os.getenv("OPENAI_MODEL")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")

# The same prompt is sent to both models so the answers are comparable
PROMPT = """
Explain Machine Learning to a beginner.
Give:
1. A simple definition
2. Three real-world examples
3. A short Python example
"""


# ---------- 1. List models ----------
def list_openai_models() -> list[str]:
    """Return every model ID your OpenAI key can see (chat, embeddings, tts, ...)."""
    client = OpenAI(api_key=OPENAI_KEY)
    return sorted(m.id for m in client.models.list().data)


def list_gemini_flash_models() -> list[str]:
    """Return Gemini 'flash' models that support text generation."""
    client = genai.Client(api_key=GEMINI_KEY)
    names = []
    for m in client.models.list():
        name = (m.name or "").lower()
        # "generateContent" filters out embedding-only models.
        # Image/TTS flash models can still appear in this list, so don't pick
        # blindly from it (see pick() below).
        if "flash" in name and "generateContent" in (m.supported_actions or []):
            # API returns "models/gemini-..."; LangChain wants just "gemini-..."
            names.append(m.name.replace("models/", ""))
    return sorted(names)


# ---------- 2. Pick a model that actually exists ----------
def pick(available: list[str], preferred: list[str], fallback_filter) -> str | None:
    """
    Choose a model in this order:
      1. First name from `preferred` that exists in `available`
      2. Otherwise the first model that passes `fallback_filter`
      3. Otherwise None (no usable model found)
    This avoids crashes from hardcoding a model name your account can't use.
    """
    for name in preferred:
        if name in available:
            return name
    candidates = [n for n in available if fallback_filter(n)]
    return candidates[0] if candidates else None


# ---------- 3. Run ----------
def main():
    # Fail early with a clear message instead of a confusing SDK error
    if not OPENAI_KEY:
        print("OPENAI_API_KEY is missing from your .env file.")
    if not GEMINI_KEY:
        print("GEMINI_API_KEY (or GOOGLE_API_KEY) is missing from your .env file.")

    openai_models, gemini_models = [], []

    # Each provider has its own try/except so one failure doesn't stop the other
    if OPENAI_KEY:
        print("\n===== OPENAI MODELS =====")
        try:
            openai_models = list_openai_models()
            for n in openai_models:
                print(n)
        except Exception as e:
            print("OpenAI listing error:", e)

    if GEMINI_KEY:
        print("\n===== GEMINI FLASH MODELS =====")
        try:
            gemini_models = list_gemini_flash_models()
            for n in gemini_models:
                print(n)
        except Exception as e:
            print("Gemini listing error:", e)

    # Model choice priority: .env override > preferred list > first reasonable match.
    # NOTE: older models like gemini-2.5-flash may return 404 for new accounts,
    # so newer ones are listed first. Edit these lists if names change.
    openai_model = OPENAI_MODEL or pick(
        openai_models,
        ["gpt-4.1-mini", "gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"],
        # Exclude audio/realtime models: they can't be used as normal chat models
        lambda n: n.startswith("gpt") and "audio" not in n and "realtime" not in n,
    )
    gemini_model = GEMINI_MODEL or pick(
        gemini_models,
        ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash"],
        # Exclude "lite" to prefer the full model; image/tts models can slip through,
        # so set GEMINI_MODEL in .env if the auto-pick gives a wrong one.
        lambda n: n.startswith("gemini") and "lite" not in n,
    )

    print(f"\nUsing OpenAI model: {openai_model}")
    print(f"Using Gemini model: {gemini_model}")

    # ----- ChatGPT via LangChain -----
    if OPENAI_KEY and openai_model:
        print("\n========== CHATGPT RESPONSE ==========")
        try:
            # temperature: lower = more focused/consistent, higher = more creative
            llm = ChatOpenAI(model=openai_model, temperature=0.3, api_key=OPENAI_KEY)
            print(llm.invoke(PROMPT).content)   # invoke() waits for the full answer
        except Exception as e:
            print("OpenAI error:", e)

    # ----- Gemini via LangChain -----
    if GEMINI_KEY and gemini_model:
        print("\n========== GEMINI RESPONSE ==========")
        base_kwargs = dict(
            model=gemini_model,
            temperature=0.3,
            google_api_key=GEMINI_KEY,
            timeout=60,       # give up after 60s instead of hanging forever
            max_retries=1,    # default is higher and hides slow failures
        )
        # "thinking_level=low" makes Gemini 3 models answer much faster.
        # If the model rejects that setting, the 2nd attempt runs without it.
        attempts = [
            {**base_kwargs, "thinking_level": os.getenv("GEMINI_THINKING_LEVEL", "low")},
            base_kwargs,
        ]
        for kwargs in attempts:
            try:
                llm = ChatGoogleGenerativeAI(**kwargs)
                # stream() prints text as it is generated (no long blank wait)
                for chunk in llm.stream(PROMPT):
                    text = chunk.content
                    # Some library versions return a list of content blocks
                    # instead of a plain string, so convert to text safely
                    if isinstance(text, list):
                        text = "".join(
                            b.get("text", "") if isinstance(b, dict) else str(b)
                            for b in text
                        )
                    print(text, end="", flush=True)
                print()
                break   # success: don't run the fallback attempt
            except Exception as e:
                # 503 = Google servers busy (temporary). Wait and rerun,
                # or set GEMINI_MODEL=gemini-3.5-flash-lite in .env.
                # If streaming failed halfway, partial text above is normal.
                print("\nGemini error:", e)


# Runs main() only when this file is executed directly (python task1.py)
if __name__ == "__main__":
    main()