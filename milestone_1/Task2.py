import os
import re
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate


# Load .env from the main project folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


# Configure page
st.set_page_config(
    page_title="AI MCQ Generator",
    page_icon="📝",
    layout="wide"
)


# Custom CSS to create a compact layout like your first screenshot
st.markdown("""
<style>
    .block-container {
        max-width: 1250px;
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }

    h1 {
        font-size: 2.7rem !important;
        margin-bottom: 1.5rem !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 14px;
    }

    div[data-testid="stAlert"] {
        border-radius: 12px;
    }

    div.stButton > button {
        border-radius: 10px;
        padding: 0.55rem 1.2rem;
        font-weight: 500;
    }

    div[data-testid="stMarkdownContainer"] h3 {
        font-size: 1.2rem;
    }
</style>
""", unsafe_allow_html=True)


# Application title
st.title("AI MCQ Generator")


# Check API key
api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    st.error("OPENAI_API_KEY was not found in your .env file.")
    st.stop()


# Initialize OpenAI model
llm = ChatOpenAI(
    model="gpt-3.5-turbo",
    api_key=api_key,
    temperature=0.3,
    max_retries=2
)


# Prompt template
prompt = ChatPromptTemplate.from_template("""
You are an expert teacher who creates accurate multiple-choice questions.

Topic: {topic}
Difficulty: {difficulty}
Number of questions: {number}

Generate exactly {number} multiple-choice questions.

Requirements:
- Give each question four options: A, B, C, and D.
- Ensure there is exactly one correct answer per question.
- Keep all options relevant and avoid duplicate options.
- Include the correct answer and a short explanation.
- Match the requested difficulty.
- Questions must be accurate and educational.
- Use Markdown formatting.
- For code examples, use valid triple-backtick code fences.
- Do not wrap the entire response in a code block.

Format each question exactly like this:

### Q1. [Question text]

A) [Option A]

B) [Option B]

C) [Option C]

D) [Option D]

**Correct Answer:** [Letter and answer]

**Explanation:** [Explanation]

Return only the questions.
""")


# Create LangChain chain
chain = prompt | llm


# Store generated questions across Streamlit reruns
if "mcq_text" not in st.session_state:
    st.session_state.mcq_text = ""

if "mcq_topic" not in st.session_state:
    st.session_state.mcq_topic = ""

if "mcq_difficulty" not in st.session_state:
    st.session_state.mcq_difficulty = ""


# Input panel
with st.container(border=True):

    # Three controls in one horizontal row
    col1, col2, col3 = st.columns([1, 1, 1])

    with col1:
        topic_choice = st.selectbox(
            "Topic",
            [
                "Python",
                "SQL",
                "Java",
                "Machine Learning",
                "Deep Learning",
                "Data Structures and Algorithms",
                "DBMS",
                "Computer Networks",
                "Artificial Intelligence",
                "Other"
            ]
        )

    with col2:
        difficulty = st.selectbox(
            "Difficulty",
            ["Easy", "Medium", "Hard"],
            index=1
        )

    with col3:
        number = st.number_input(
            "Questions",
            min_value=1,
            max_value=20,
            value=10,
            step=1
        )

    # Custom topic field
    custom_topic = st.text_input(
        "Custom topic (used when Topic is 'Other')",
        placeholder="Enter your custom topic..."
    )

    # Generate button
    generate = st.button("Generate", type="secondary")


# Generate MCQs
if generate:

    if topic_choice == "Other":
        selected_topic = custom_topic.strip()
    else:
        selected_topic = topic_choice

    if not selected_topic:
        st.warning("Please enter a custom topic.")

    else:
        try:
            with st.spinner("Generating questions..."):

                response = chain.invoke({
                    "topic": selected_topic,
                    "difficulty": difficulty,
                    "number": int(number)
                })

                # Store the result
                st.session_state.mcq_text = response.content
                st.session_state.mcq_topic = selected_topic
                st.session_state.mcq_difficulty = difficulty

        except Exception as e:
            st.error("Failed to generate MCQs. Check your API key, "
                     "billing, model access, and internet connection.")
            st.code(str(e))


# Display generated questions
if st.session_state.mcq_text:

    question_count = len(
        re.findall(
            r"(?im)^\s*(?:#{1,6}\s*)?Q(?:uestion)?\s*\d+\s*[.:)]",
            st.session_state.mcq_text
        )
    )

    if question_count == 0:
        question_count = int(number)

    st.success(
        f"{question_count} {st.session_state.mcq_difficulty} "
        f"{st.session_state.mcq_topic} questions generated by "
        f"ChatGPT (gpt-3.5-turbo)."
    )

    # Option to show or hide answers and explanations
    show_answers = st.checkbox("Show answers")

    # Display each question
    mcq_text = st.session_state.mcq_text

    if not show_answers:
        # Hide correct answers and explanations
        mcq_text = re.sub(
            r"(?im)^\s*\*\*Correct Answer:\*\*.*(?:\n|$)",
            "",
            mcq_text
        )
        mcq_text = re.sub(
            r"(?im)^\s*\*\*Explanation:\*\*.*(?:\n|$)",
            "",
            mcq_text
        )

    # Render Markdown
    st.markdown(mcq_text)

    # Download generated questions
    st.download_button(
        label="Download MCQs",
        data=st.session_state.mcq_text,
        file_name="generated_mcqs.md",
        mime="text/markdown"
    )
