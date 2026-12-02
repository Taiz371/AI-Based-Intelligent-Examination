import json
import os
import re
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

# Load .env from this file's folder, then from the parent project folder.
APP_DIR = Path(__file__).resolve().parent
load_dotenv(APP_DIR / ".env")
load_dotenv(APP_DIR.parent / ".env", override=False)

st.set_page_config(page_title="AI Assessment", page_icon="📝", layout="wide")

st.markdown("""
<style>
.block-container {max-width: 1200px; padding-top: 1.5rem; padding-bottom: 3rem;}
h1 {font-size: 2.35rem !important;}
div.stButton > button, div.stDownloadButton > button {
    border-radius: 10px; padding: .55rem 1rem; font-weight: 600;
}
</style>
""", unsafe_allow_html=True)

st.title("📝 AI Assessment")
st.caption("Generate a multiple-choice test, submit your answers, and review your results.")

DEFAULTS = {
    "questions": [], "topic": "", "difficulty": "", "provider": "Google Gemini",
    "submitted": False, "answers": {}, "result_id": 0
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


def make_prompt(topic: str, difficulty: str, count: int) -> str:
    return f"""
Create exactly {count} accurate educational multiple-choice questions.
Topic: {topic}
Difficulty: {difficulty}

Return ONLY a valid JSON object in this format:
{{
  "questions": [
    {{
      "question": "Question text",
      "options": {{"A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"}},
      "correct_answer": "A",
      "explanation": "Brief explanation"
    }}
  ]
}}
Rules:
- Return exactly {count} questions.
- Each question must have four distinct options labelled A, B, C, D.
- correct_answer must be exactly one letter: A, B, C, or D.
- Only one option is correct.
- Questions must be factually correct and appropriate for the requested difficulty.
- Do not include markdown fences or text outside the JSON.
"""


def extract_json(text: str) -> dict:
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start:end + 1])
        raise ValueError("The AI did not return valid JSON. Please try generating again.")


def validate_questions(payload: dict, expected_count: int) -> list:
    items = payload.get("questions")
    if not isinstance(items, list):
        raise ValueError("The AI response did not contain a questions list.")

    cleaned = []
    for item in items:
        if not isinstance(item, dict):
            continue
        question = str(item.get("question", "")).strip()
        options = item.get("options", {})
        correct = str(item.get("correct_answer", "")).strip().upper()
        explanation = str(item.get("explanation", "")).strip()

        if isinstance(options, list) and len(options) == 4:
            options = dict(zip("ABCD", [str(x) for x in options]))
        if not isinstance(options, dict):
            continue
        normalized = {
            letter: str(options.get(letter, options.get(letter.lower(), ""))).strip()
            for letter in "ABCD"
        }
        if question and all(normalized.values()) and correct in "ABCD" and len(correct) == 1:
            if len(set(normalized.values())) == 4:
                cleaned.append({
                    "question": question,
                    "options": normalized,
                    "correct_answer": correct,
                    "explanation": explanation or "Review the concept behind the correct option."
                })

    if len(cleaned) < expected_count:
        raise ValueError(
            f"The AI returned {len(cleaned)} valid questions, but {expected_count} were requested. "
            "Please generate the test again."
        )
    return cleaned[:expected_count]


def generate_with_gemini(prompt_text: str) -> str:
    # Install package: pip install google-genai
    from google import genai
    from google.genai import types

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing. Add your Gemini API key to the .env file.")
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model_name,
        contents=prompt_text,
        config=types.GenerateContentConfig(
            temperature=0.2,
            response_mime_type="application/json",
        ),
    )
    if not response.text:
        raise ValueError("Gemini returned an empty response. Please try again.")
    return response.text


def generate_with_openai(prompt_text: str) -> str:
    from langchain_openai import ChatOpenAI
    from langchain_core.messages import HumanMessage, SystemMessage

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY is missing. Add it to the .env file.")
    model = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        api_key=api_key,
        temperature=0.2,
        max_retries=2,
    )
    response = model.invoke([
        SystemMessage(content="You create reliable MCQ assessments. Return valid JSON only."),
        HumanMessage(content=prompt_text),
    ])
    return response.content if isinstance(response.content, str) else str(response.content)


with st.sidebar:
    st.header("Assessment setup")
    provider = st.selectbox("AI provider", ["Google Gemini", "OpenAI"])
    topic_choice = st.selectbox(
        "Topic",
        ["Python", "SQL", "Java", "Machine Learning", "Deep Learning",
         "Data Structures and Algorithms", "DBMS", "Computer Networks",
         "Artificial Intelligence", "Other"]
    )
    custom_topic = st.text_input("Custom topic", placeholder="e.g. Cloud computing") if topic_choice == "Other" else ""
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)
    count = st.number_input("Number of questions", min_value=1, max_value=20, value=5, step=1)
    generate = st.button("✨ Generate test", type="primary", use_container_width=True)
    st.divider()
    st.caption("Keep API keys in a local .env file. Never share or commit it.")

if generate:
    selected_topic = custom_topic.strip() if topic_choice == "Other" else topic_choice
    if not selected_topic:
        st.warning("Please enter a custom topic.")
    else:
        try:
            with st.spinner(f"Generating your {provider} assessment..."):
                prompt_text = make_prompt(selected_topic, difficulty, int(count))
                raw = generate_with_gemini(prompt_text) if provider == "Google Gemini" else generate_with_openai(prompt_text)
                new_questions = validate_questions(extract_json(raw), int(count))

            st.session_state.questions = new_questions
            st.session_state.topic = selected_topic
            st.session_state.difficulty = difficulty
            st.session_state.provider = provider
            st.session_state.submitted = False
            st.session_state.answers = {}
            st.session_state.result_id += 1
            st.rerun()
        except Exception as exc:
            st.error("Could not generate the test.")
            st.caption("Check your API key, model access, internet connection, and installed packages.")
            st.code(str(exc))

questions = st.session_state.questions

# Candidate test: correct answers stay hidden until submission.
if questions and not st.session_state.submitted:
    st.subheader(f"{st.session_state.topic} assessment")
    st.caption(
        f"{st.session_state.difficulty} · {len(questions)} questions · "
        f"Generated with {st.session_state.provider}"
    )
    st.info("Select one answer for each question. Correct answers are hidden until you submit.")

    with st.form(f"assessment_form_{st.session_state.result_id}"):
        selected_answers = {}
        for idx, question in enumerate(questions, start=1):
            st.markdown(f"**Q{idx}. {question['question']}**")
            labels = [f"{letter}) {question['options'][letter]}" for letter in "ABCD"]
            choice = st.radio(
                "Choose one answer",
                labels,
                index=None,
                key=f"answer_{st.session_state.result_id}_{idx}",
                label_visibility="collapsed",
            )
            selected_answers[str(idx)] = "ABCD"[labels.index(choice)] if choice else None
            st.divider()

        submitted = st.form_submit_button("Submit answers", type="primary", use_container_width=True)

    if submitted:
        st.session_state.answers = selected_answers
        st.session_state.submitted = True
        st.rerun()

# Evaluation screen: calculate and show results only after submit.
if questions and st.session_state.submitted:
    answers = st.session_state.answers
    total = len(questions)
    right = sum(
        1 for idx, q in enumerate(questions, start=1)
        if answers.get(str(idx)) == q["correct_answer"]
    )
    skipped = sum(1 for idx in range(1, total + 1) if not answers.get(str(idx)))
    wrong = total - right - skipped
    percentage = round((right / total) * 100, 1) if total else 0

    st.subheader(" Assessment evaluation")
    st.caption(f"{st.session_state.topic} · {st.session_state.difficulty} · Results")

    score_col, right_col, wrong_col, skipped_col = st.columns(4)
    score_col.metric("Score", f"{right}/{total}", f"{percentage}%")
    right_col.metric(" Right", right)
    wrong_col.metric(" Wrong", wrong)
    skipped_col.metric("⏭ Skipped", skipped)
    st.progress(right / total if total else 0)

    if percentage >= 80:
        st.success("Excellent work! You have a strong understanding of this topic.")
    elif percentage >= 60:
        st.info("Good effort. Review the explanations for the questions you missed.")
    else:
        st.warning("There is room for improvement. Review the concepts below and try again.")

    st.subheader("Answer review")
    strong_topics, weak_topics = [], []
    for idx, q in enumerate(questions, start=1):
        user_answer = answers.get(str(idx))
        correct = q["correct_answer"]
        is_right = user_answer == correct
        (strong_topics if is_right else weak_topics).append(q["question"])

        with st.container(border=True):
            st.markdown(f"**Q{idx}. {q['question']}**")
            if is_right:
                st.markdown("**Result:**  Correct")
            elif user_answer:
                st.markdown("**Result:**  Incorrect")
            else:
                st.markdown("**Result:**  Skipped")

            for letter in "ABCD":
                option_text = q["options"][letter]
                if letter == correct:
                    st.markdown(f"- **{letter}) {option_text} — Correct answer**")
                elif letter == user_answer:
                    st.markdown(f"-  **{letter}) {option_text} — Your answer**")
                else:
                    st.markdown(f"- {letter}) {option_text}")

            if user_answer:
                st.markdown(f"**Your answer:** {user_answer}) {q['options'][user_answer]}")
            else:
                st.markdown("**Your answer:** Not answered")
            st.markdown(f"**Explanation:** {q['explanation']}")

    strengths_col, improve_col = st.columns(2)
    with strengths_col:
        st.markdown("###  Strengths")
        if strong_topics:
            st.write(f"You answered **{len(strong_topics)}** question(s) correctly.")
            for text in strong_topics[:5]:
                st.markdown(f"- {text}")
        else:
            st.write("No correct answers this time. Use the explanations to build your understanding.")

    with improve_col:
        st.markdown("###  Areas to improve")
        if weak_topics:
            st.write(f"Review **{len(weak_topics)}** incorrect or skipped question(s):")
            for text in weak_topics[:5]:
                st.markdown(f"- {text}")
        else:
            st.write("Great job—you answered every question correctly.")

    result = {
        "topic": st.session_state.topic,
        "difficulty": st.session_state.difficulty,
        "score": f"{right}/{total}",
        "percentage": percentage,
        "right": right,
        "wrong": wrong,
        "skipped": skipped,
        "answers": [
            {
                "question": q["question"],
                "your_answer": answers.get(str(i)),
                "correct_answer": q["correct_answer"],
                "options": q["options"],
                "explanation": q["explanation"],
            }
            for i, q in enumerate(questions, start=1)
        ],
    }
    st.download_button(
        "Download evaluation (JSON)",
        data=json.dumps(result, indent=2, ensure_ascii=False),
        file_name="assessment_results.json",
        mime="application/json",
    )

    if st.button(" Create a new assessment", type="primary"):
        st.session_state.questions = []
        st.session_state.answers = {}
        st.session_state.submitted = False
        st.session_state.topic = ""
        st.session_state.difficulty = ""
        st.rerun()

elif not questions:
    st.markdown("### Get started")
    st.write("Choose your topic and settings in the sidebar, then select **Generate test**.")
