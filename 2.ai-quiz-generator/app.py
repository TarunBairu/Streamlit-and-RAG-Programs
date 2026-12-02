# AI Quiz Generator (`app.py`)


import streamlit as st
import json
from groq import Groq


GROQ_API_KEY = ""
client = Groq(api_key=GROQ_API_KEY)

st.set_page_config(
    page_title="AI Quiz Generator",
    page_icon="🧠",
    layout="wide"
)


def generate_quiz(topic):
    prompt = f"""
Generate 10 multiple-choice questions on the topic: {topic}.

Return ONLY valid JSON in this exact format:
[
  {{
    "question": "What is Python?",
    "options": {{
      "A": "A programming language",
      "B": "A snake",
      "C": "A database",
      "D": "An operating system"
    }},
    "correct_answer": "A",
    "explanation": "Python is a programming language."
  }}
]

Rules:
- Generate exactly 10 questions.
- Each question must have 4 options: A, B, C, D.
- correct_answer must be one of A, B, C, or D.
- explanation should be short and clear.
- Return only JSON.
"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": "You are a quiz generator. Return only valid JSON."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.3
    )

    content = response.choices[0].message.content.strip()
    content = content.replace("```json", "").replace("```", "").strip()

    return json.loads(content)


# ==========================================
# SESSION STATE
# ==========================================
if "quiz_generated" not in st.session_state:
    st.session_state.quiz_generated = False
    st.session_state.quiz = []
    st.session_state.topic = ""
    st.session_state.submitted = False


# ==========================================
# HOME PAGE
# ==========================================
st.title("🧠 AI Quiz Generator")
st.write("Enter any topic and generate 10 AI-powered quiz questions.")

# Topic Input
if not st.session_state.quiz_generated:
    topic = st.text_input("Enter Topic", placeholder="Python Basics")

    if st.button("🚀 Generate Quiz"):
        if topic.strip():
            with st.spinner("Generating quiz..."):
                try:
                    quiz = generate_quiz(topic)

                    if len(quiz) != 10:
                        st.error("AI did not generate exactly 10 questions. Please try again.")
                    else:
                        st.session_state.quiz_generated = True
                        st.session_state.quiz = quiz
                        st.session_state.topic = topic
                        st.session_state.submitted = False
                        st.rerun()
                except Exception as e:
                    st.error(f"Error generating quiz: {e}")
        else:
            st.warning("Please enter a topic.")


# ==========================================
# QUIZ PAGE
# ==========================================
else:
    st.header(f"📘 Topic: {st.session_state.topic}")

    answers = {}

    with st.form("quiz_form"):
        for i, q in enumerate(st.session_state.quiz):
            st.subheader(f"Q{i+1}. {q['question']}")

            options = q["options"]

            selected = st.radio(
                "Select your answer:",
                options=["A", "B", "C", "D"],
                format_func=lambda x: f"{x}. {options[x]}",
                key=f"q_{i}"
            )

            answers[i] = selected

        submitted = st.form_submit_button("✅ Submit Quiz")

    # ==========================================
    # EVALUATE QUIZ
    # ==========================================
    if submitted:
        st.session_state.submitted = True

        correct = 0
        results = []

        for i, q in enumerate(st.session_state.quiz):
            user_answer = st.session_state[f"q_{i}"]
            correct_answer = q["correct_answer"]

            is_correct = user_answer == correct_answer

            if is_correct:
                correct += 1

            results.append({
                "question": q["question"],
                "user_answer": user_answer,
                "correct_answer": correct_answer,
                "explanation": q["explanation"],
                "is_correct": is_correct
            })

        total_questions = len(st.session_state.quiz)
        wrong = total_questions - correct
        percentage = (correct / total_questions) * 100

        if percentage >= 90:
            rating = "Excellent"
        elif percentage >= 75:
            rating = "Very Good"
        elif percentage >= 60:
            rating = "Good"
        elif percentage >= 40:
            rating = "Average"
        else:
            rating = "Needs Improvement"

        # ==========================================
        # FINAL REPORT
        # ==========================================
        st.title("📊 Quiz Report")

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Score", f"{correct}/{total_questions}")
        col2.metric("Correct", correct)
        col3.metric("Wrong", wrong)
        col4.metric("Percentage", f"{percentage:.1f}%")

        st.success(f"🏆 Rating: {rating}")

        st.divider()
        st.subheader("📝 Detailed Review")

        for i, result in enumerate(results):
            icon = "✅" if result["is_correct"] else "❌"
            st.markdown(f"### {icon} Q{i+1}: {result['question']}")
            st.write(f"**Your Answer:** {result['user_answer']}")
            st.write(f"**Correct Answer:** {result['correct_answer']}")
            st.write(f"**Explanation:** {result['explanation']}")
            st.divider()

        # Download report
        report = {
            "topic": st.session_state.topic,
            "score": correct,
            "total_questions": total_questions,
            "percentage": percentage,
            "rating": rating,
            "results": results
        }

        st.download_button(
            label="📥 Download Report (JSON)",
            data=json.dumps(report, indent=2),
            file_name="quiz_report.json",
            mime="application/json"
        )

        # Restart
        if st.button("🔄 Generate New Quiz"):
            st.session_state.clear()
            st.rerun()
