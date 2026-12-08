import json
import os
from dotenv import load_dotenv
from groq import Groq
import streamlit as st

load_dotenv()

MODEL_ID = "openai/gpt-oss-120b"

st.set_page_config(page_title="AI Quiz Generator", page_icon="📝", layout="centered")
st.title("📝 AI Quiz Generator")
st.caption(f"Powered by Groq (`{MODEL_ID}`)")

# Sidebar configuration
with st.sidebar:
    st.header("Settings")
    env_key = os.getenv("GROQ_API_KEY", "")
    api_key = st.text_input(
        "Groq API Key",
        value=env_key,
        type="password",
        help="Get a free API key from console.groq.com or set GROQ_API_KEY in a .env file.",
    )
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)
    num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)


def generate_quiz(client: Groq, topic: str, difficulty: str, num_questions: int) -> list[dict]:
    system_prompt = (
        "You are a quiz generator. Return ONLY valid JSON matching this exact structure:\n"
        "{\n"
        '  "questions": [\n'
        "    {\n"
        '      "question": "Question text",\n'
        '      "options": ["Option A", "Option B", "Option C", "Option D"],\n'
        '      "answer": "Exact matching string from options",\n'
        '      "explanation": "Brief explanation of why the answer is correct"\n'
        "    }\n"
        "  ]\n"
        "}"
    )

    user_prompt = (
        f"Create {num_questions} {difficulty.lower()} multiple-choice questions about: {topic}. "
        "Each question must have exactly 4 distinct options."
    )

    response = client.chat.completions.create(
        model=MODEL_ID,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.4,
    )

    content = response.choices[0].message.content
    data = json.loads(content)
    questions = data.get("questions", [])
    if not isinstance(questions, list) or not questions:
        raise ValueError("Model returned an empty or invalid quiz format.")
    return questions


# Initialize session state
if "quiz" not in st.session_state:
    st.session_state.quiz = None
if "submitted" not in st.session_state:
    st.session_state.submitted = False

topic = st.text_input(
    "Enter a quiz topic",
    placeholder="e.g., Python Data Structures, World War II, Operating Systems",
)

if st.button("Generate Quiz", type="primary"):
    if not api_key.strip():
        st.error("Please enter your Groq API key in the sidebar or set `GROQ_API_KEY`.")
    elif not topic.strip():
        st.warning("Please enter a topic first.")
    else:
        try:
            with st.spinner("Generating questions..."):
                client = Groq(api_key=api_key.strip())
                st.session_state.quiz = generate_quiz(
                    client=client,
                    topic=topic.strip(),
                    difficulty=difficulty,
                    num_questions=num_questions,
                )
                st.session_state.submitted = False
        except json.JSONDecodeError:
            st.error("Failed to parse the model response as JSON. Please try again.")
        except Exception as exc:
            st.error(f"Error generating quiz: {exc}")

# Render quiz questions
if st.session_state.quiz:
    st.divider()
    user_answers = {}

    for idx, item in enumerate(st.session_state.quiz):
        st.subheader(f"Q{idx + 1}. {item['question']}")
        user_answers[idx] = st.radio(
            "Choose an answer:",
            options=item["options"],
            key=f"q_{idx}",
            index=None,
            label_visibility="collapsed",
        )

    if st.button("Submit Quiz"):
        st.session_state.submitted = True

    if st.session_state.submitted:
        score = 0
        st.divider()
        st.header("Results")

        for idx, item in enumerate(st.session_state.quiz):
            chosen = user_answers.get(idx)
            correct = item["answer"]
            is_correct = chosen == correct
            if is_correct:
                score += 1

            status = "✅ Correct" if is_correct else "❌ Incorrect"
            st.markdown(f"**Q{idx + 1}: {status}**")
            st.write(f"- Your answer: {chosen if chosen is not None else 'No answer selected'}")
            st.write(f"- Correct answer: **{correct}**")
            st.info(item.get("explanation", ""))

        st.success(f"Final Score: {score} / {len(st.session_state.quiz)}")
