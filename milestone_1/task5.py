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
st.caption("Generate a customized test, submit your answers, and review your AI-graded results.")

DEFAULTS = {
    "questions": [], "topic": "", "difficulty": "", "provider": "Google Gemini",
    "question_type": "MCQ", "submitted": False, "answers": {}, "qna_results": {}, "result_id": 0, "ocr_text": ""
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

def make_prompt(topic: str, difficulty: str, count: int, q_type: str, source_text: str = "") -> str:
    type_instruction = ""
    if q_type == "MCQ":
        type_instruction = """
        All questions must be multiple choice ("type": "mcq").
        Format for mcq:
        { "type": "mcq", "question": "Question text", "options": {"A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"}, "correct_answer": "A", "explanation": "Brief explanation" }
        """
    elif q_type == "Q&A":
        type_instruction = """
        All questions must be open-ended Q&A ("type": "qna").
        Format for qna:
        { "type": "qna", "question": "Question text", "ideal_answer": "The ideal comprehensive answer", "explanation": "Brief explanation or key concepts to include" }
        """
    else:
        type_instruction = """
        Mix multiple-choice ("type": "mcq") and open-ended Q&A ("type": "qna") questions roughly equally.
        Format for mcq:
        { "type": "mcq", "question": "...", "options": {"A": "...", "B": "...", "C": "...", "D": "..."}, "correct_answer": "A", "explanation": "..." }
        Format for qna:
        { "type": "qna", "question": "...", "ideal_answer": "...", "explanation": "..." }
        """

    return f"""
Create exactly {count} accurate educational questions.
Topic: {topic}
Difficulty: {difficulty}

Source text extracted from uploaded image (if provided):
{source_text if source_text else "No image source text provided. Use the topic and general knowledge."}

When source text is provided, base questions and ideal answers on it. Do not invent details absent from the source.

{type_instruction}

Return ONLY a valid JSON object in this format:
{{
  "questions": [
    // Your questions here based on the format specified above
  ]
}}
Rules:
- Return exactly {count} questions.
- For MCQs, correct_answer must be exactly one letter: A, B, C, or D.
- Questions must be factually correct and appropriate for the requested difficulty.
- Do not include markdown fences or text outside the JSON.
"""

def make_eval_prompt(eval_payload: list) -> str:
    return f"""
You are an expert evaluator. Grade the following user answers against the ideal answers.
Return ONLY a valid JSON object matching this structure:
{{
  "evaluations": [
    {{
      "marks": <integer between 0 and 5>,
      "ai_feedback": "<Detailed feedback addressing what the candidate got right or missed>",
      "model_answer": "<The definitive correct answer>",
      "key_points": ["<Key point 1>", "<Key point 2>"]
    }}
  ]
}}

Data to evaluate:
{json.dumps(eval_payload, indent=2)}

Rules:
- The evaluations array must be in the exact same order as the input data.
- Return ONLY JSON.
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
        q_type = str(item.get("type", "mcq")).lower()
        question = str(item.get("question", "")).strip()
        explanation = str(item.get("explanation", "")).strip()

        if q_type == "mcq":
            options = item.get("options", {})
            correct = str(item.get("correct_answer", "")).strip().upper()
            if isinstance(options, list) and len(options) == 4:
                options = dict(zip("ABCD", [str(x) for x in options]))
            if not isinstance(options, dict):
                continue
            normalized = {letter: str(options.get(letter, options.get(letter.lower(), ""))).strip() for letter in "ABCD"}
            if question and all(normalized.values()) and correct in "ABCD" and len(correct) == 1:
                if len(set(normalized.values())) == 4:
                    cleaned.append({
                        "type": "mcq", "question": question, "options": normalized,
                        "correct_answer": correct, "explanation": explanation
                    })
        elif q_type == "qna":
            ideal = str(item.get("ideal_answer", "")).strip()
            if question and ideal:
                cleaned.append({
                    "type": "qna", "question": question, "ideal_answer": ideal,
                    "explanation": explanation
                })

    if len(cleaned) < expected_count:
        raise ValueError(f"The AI returned {len(cleaned)} valid questions, but {expected_count} were requested. Please try again.")
    return cleaned[:expected_count]

def generate_with_gemini(prompt_text: str) -> str:
    from google import genai
    from google.genai import types
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key: raise ValueError("GEMINI_API_KEY is missing.")
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
        contents=prompt_text,
        config=types.GenerateContentConfig(temperature=0.2, response_mime_type="application/json"),
    )
    return response.text

def generate_with_openai(prompt_text: str) -> str:
    from langchain_openai import ChatOpenAI
    from langchain_core.messages import HumanMessage, SystemMessage
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key: raise ValueError("OPENAI_API_KEY is missing.")
    model = ChatOpenAI(model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"), api_key=api_key, temperature=0.2)
    response = model.invoke([
        SystemMessage(content="You are an educational assessment generator. Return valid JSON only."),
        HumanMessage(content=prompt_text),
    ])
    return str(response.content)

def evaluate_qna(eval_payload: list, provider: str) -> list:
    prompt = make_eval_prompt(eval_payload)
    raw = generate_with_gemini(prompt) if provider == "Google Gemini" else generate_with_openai(prompt)
    data = extract_json(raw)
    return data.get("evaluations", [])

# OCR: upload an image and extract its text. Requires pytesseract and the Tesseract OCR engine.
st.subheader("🖼️ OCR — Extract text from an image")
st.caption("Upload a clear image or screenshot containing notes, a passage, or questions. Extracted text can be used as the source for the assessment.")
uploaded_image = st.file_uploader("Upload an image", type=["png", "jpg", "jpeg", "bmp", "tif", "tiff"], key="ocr_image_uploader")
if uploaded_image is not None:
    st.image(uploaded_image, caption="Uploaded image", use_container_width=True)
    if st.button("🔎 Extract text (OCR)", key="run_ocr"):
        try:
            from PIL import Image
            import pytesseract
            import io
            image = Image.open(io.BytesIO(uploaded_image.getvalue()))
            extracted = pytesseract.image_to_string(image).strip()
            if extracted:
                st.session_state.ocr_text = extracted
                st.success("Text extracted successfully. Review it below before generating questions.")
            else:
                st.session_state.ocr_text = ""
                st.warning("No text was detected. Try a clearer image with better lighting and resolution.")
        except ImportError:
            st.error("OCR dependencies are missing. Install them with: pip install pytesseract pillow, and install the Tesseract OCR engine for your operating system.")
        except Exception as exc:
            st.error("OCR failed. Check that the Tesseract OCR engine is installed and available on PATH.")
            st.caption(str(exc))

if st.session_state.ocr_text:
    st.markdown("**Extracted text (editable):**")
    st.session_state.ocr_text = st.text_area("Review or correct the extracted text", value=st.session_state.ocr_text, height=180, key="ocr_text_editor")
    if st.button("Clear extracted text", key="clear_ocr_text"):
        st.session_state.ocr_text = ""
        st.rerun()

st.divider()

with st.sidebar:
    st.header("Assessment setup")
    provider = st.selectbox("AI provider", ["Google Gemini", "OpenAI"])
    topic_choice = st.selectbox("Topic", ["Python", "SQL", "Machine Learning", "Data Structures", "Other"])
    custom_topic = st.text_input("Custom topic", placeholder="e.g. Cloud computing") if topic_choice == "Other" else ""
    question_type = st.selectbox("Question Type", ["Mixed", "MCQ", "Q&A"])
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
                prompt_text = make_prompt(selected_topic, difficulty, int(count), question_type, st.session_state.ocr_text)
                raw = generate_with_gemini(prompt_text) if provider == "Google Gemini" else generate_with_openai(prompt_text)
                st.session_state.questions = validate_questions(extract_json(raw), int(count))
            st.session_state.topic = selected_topic
            st.session_state.difficulty = difficulty
            st.session_state.provider = provider
            st.session_state.question_type = question_type
            st.session_state.submitted = False
            st.session_state.answers = {}
            st.session_state.qna_results = {}
            st.session_state.result_id += 1
            st.rerun()
        except Exception as exc:
            st.error("Could not generate the test.")
            st.code(str(exc))

questions = st.session_state.questions

if questions and not st.session_state.submitted:
    st.subheader(f"{st.session_state.topic} assessment")
    st.caption(f"{st.session_state.difficulty} · {len(questions)} questions · {st.session_state.question_type} format")
    
    with st.form(f"assessment_form_{st.session_state.result_id}"):
        selected_answers = {}
        for idx, q in enumerate(questions, start=1):
            st.markdown(f"**Q{idx}. {q['question']}**")
            
            if q["type"] == "mcq":
                labels = [f"{letter}) {q['options'][letter]}" for letter in "ABCD"]
                choice = st.radio("Choose one", labels, index=None, key=f"ans_{st.session_state.result_id}_{idx}", label_visibility="collapsed")
                selected_answers[str(idx)] = "ABCD"[labels.index(choice)] if choice else None
            else:
                choice = st.text_area("Your answer:", key=f"ans_{st.session_state.result_id}_{idx}", label_visibility="collapsed")
                selected_answers[str(idx)] = choice.strip() if choice.strip() else None
                
            st.divider()

        submitted = st.form_submit_button("Submit & Evaluate", type="primary", use_container_width=True)

    if submitted:
        st.session_state.answers = selected_answers
        
        # Gather Q&A for LLM Evaluation
        qna_eval_payload, qna_indices = [], []
        for idx, q in enumerate(questions, start=1):
            ans = selected_answers.get(str(idx))
            if q["type"] == "qna" and ans:
                qna_eval_payload.append({
                    "question": q["question"],
                    "ideal_answer": q["ideal_answer"],
                    "user_answer": ans
                })
                qna_indices.append(str(idx))
        
        if qna_eval_payload:
            with st.spinner("Grading free-text answers..."):
                try:
                    evals = evaluate_qna(qna_eval_payload, st.session_state.provider)
                    st.session_state.qna_results = {idx: result for idx, result in zip(qna_indices, evals)}
                except Exception as e:
                    st.error("Failed to evaluate Q&A responses.")
        
        st.session_state.submitted = True
        st.rerun()

if questions and st.session_state.submitted:
    answers = st.session_state.answers
    total_score = 0.0
    total_possible = 0.0
    right_mcq, skipped = 0, 0
    
    for idx, q in enumerate(questions, start=1):
        ans = answers.get(str(idx))
        if not ans:
            skipped += 1
            
        if q["type"] == "mcq":
            total_possible += 1.0
            if ans == q["correct_answer"]:
                right_mcq += 1
                total_score += 1.0
        else:
            total_possible += 5.0  # Q&A questions are marked out of 5
            qna_res = st.session_state.qna_results.get(str(idx), {})
            total_score += float(qna_res.get("marks", 0))
            
    percentage = round((total_score / total_possible) * 100, 1) if total_possible else 0

    st.subheader(" Assessment evaluation")
    
    score_col, mcq_col, skipped_col = st.columns(3)
    score_col.metric("Total Score", f"{total_score:g} / {total_possible:g}", f"{percentage}%")
    mcq_col.metric("MCQs Correct", right_mcq)
    skipped_col.metric("⏭ Skipped", skipped)
    st.progress(total_score / total_possible if total_possible else 0)

    st.subheader("Answer review")
    for idx, q in enumerate(questions, start=1):
        user_answer = answers.get(str(idx))
        
        with st.container(border=True):
            st.markdown(f"**Q{idx}. {q['question']}** ({'MCQ' if q['type'] == 'mcq' else 'Q&A'})")
            
            if q["type"] == "mcq":
                correct = q["correct_answer"]
                is_right = user_answer == correct
                st.markdown(f"**Result:** {'✅ Correct' if is_right else ('⏭ Skipped' if not user_answer else '❌ Incorrect')}")
                
                for letter in "ABCD":
                    option_text = q["options"][letter]
                    if letter == correct:
                        st.markdown(f"- **{letter}) {option_text} — Correct answer**")
                    elif letter == user_answer:
                        st.markdown(f"- **{letter}) {option_text} — Your answer**")
                    else:
                        st.markdown(f"- {letter}) {option_text}")
                st.caption(f"**Explanation:** {q['explanation']}")
                
            else:
                qna_res = st.session_state.qna_results.get(str(idx), {})
                marks = qna_res.get("marks", 0)
                feedback = qna_res.get("ai_feedback", "No feedback available.")
                model_answer = qna_res.get("model_answer", q.get("ideal_answer", ""))
                key_points = qna_res.get("key_points", [])
                
                st.markdown("**Your answer:**")
                if user_answer:
                    st.write(user_answer)
                else:
                    st.write("You did not answer this question.")
                    
                st.divider()
                
                st.markdown(f"**Marks:** {marks} / 5")
                st.divider()
                
                if user_answer:
                    st.markdown(f"🤖 **AI feedback:** {feedback}")
                    
                st.markdown(f"<span style='color: #4ade80;'>**Model answer:**</span> {model_answer}", unsafe_allow_html=True)
                
                if key_points:
                    st.markdown("**Key points:**")
                    for point in key_points:
                        st.markdown(f"- {point}")

    if st.button(" Create a new assessment", type="primary"):
        st.session_state.questions = []
        st.session_state.answers = {}
        st.session_state.qna_results = {}
        st.session_state.submitted = False
        st.rerun()

elif not questions:
    st.markdown("### Get started")
    st.write("Choose your topic and question types in the sidebar, then select **Generate test**.")