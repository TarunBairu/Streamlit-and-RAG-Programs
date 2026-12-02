# AI Interview Bot (`app.py`)


import streamlit as st
import random
import json
from groq import Groq

# ==========================================
# CONFIGURATION
# ==========================================
GROQ_API_KEY = "YOUR_GROQ_API_KEY"

client = Groq(api_key=GROQ_API_KEY)

st.set_page_config(
    page_title="AI Interview Bot",
    page_icon="🤖",
    layout="wide"
)

# ==========================================
# QUESTION BANK (20 HR QUESTIONS)
# ==========================================
QUESTION_BANK = {
    "HR Interview": [
        {"question": "Tell me about yourself.", "ideal_answer": "I am a motivated student with strong communication skills and a passion for learning new technologies."},
        {"question": "Why do you want to join our company?", "ideal_answer": "I want to join your company because it offers a great learning environment and opportunities to grow professionally."},
        {"question": "What are your strengths?", "ideal_answer": "My strengths are quick learning, adaptability, teamwork, and problem-solving."},
        {"question": "What are your weaknesses?", "ideal_answer": "Sometimes I focus too much on details, but I am improving my time management skills."},
        {"question": "Why should we hire you?", "ideal_answer": "I am hardworking, eager to learn, and I can contribute positively to the team."},
        {"question": "Where do you see yourself in five years?", "ideal_answer": "I see myself as a skilled software engineer taking on more responsibilities and contributing to impactful projects."},
        {"question": "What motivates you?", "ideal_answer": "Learning new technologies and solving challenging problems motivates me."},
        {"question": "How do you handle pressure?", "ideal_answer": "I stay calm, prioritize tasks, and focus on solutions."},
        {"question": "Describe a challenge you faced.", "ideal_answer": "I faced a tight deadline in a project and completed it by planning my time effectively."},
        {"question": "What do you know about our company?", "ideal_answer": "I know your company is known for innovation and delivering quality solutions."},
        {"question": "Are you a team player?", "ideal_answer": "Yes, I enjoy collaborating with others and contributing to team success."},
        {"question": "What is your biggest achievement?", "ideal_answer": "Completing meaningful academic projects and continuously improving my skills."},
        {"question": "How do you prioritize your work?", "ideal_answer": "I prioritize tasks based on urgency and importance."},
        {"question": "What are your career goals?", "ideal_answer": "My goal is to become a skilled software engineer and continue learning."},
        {"question": "How do you deal with failure?", "ideal_answer": "I learn from my mistakes and use them to improve."},
        {"question": "What makes you unique?", "ideal_answer": "My curiosity, dedication, and willingness to learn make me unique."},
        {"question": "Do you prefer working alone or in a team?", "ideal_answer": "I am comfortable with both, but I enjoy teamwork."},
        {"question": "How do you learn new skills?", "ideal_answer": "I use online courses, practice regularly, and build projects."},
        {"question": "What are your hobbies?", "ideal_answer": "My hobbies include reading, coding, and exploring new technologies."},
        {"question": "Do you have any questions for us?", "ideal_answer": "Yes, I would like to know about growth opportunities and training programs."}
    ]
}

# ==========================================
# STRICT EVALUATION FUNCTION
# ==========================================
def evaluate_answer(question, ideal_answer, user_answer):
    # Handle empty answers immediately
    if not user_answer.strip():
        return {
            "score": 0,
            "feedback": "No answer provided.",
            "strengths": [],
            "missing_points": ["Answer was empty."]
        }

    prompt = f"""
You are a professional HR interviewer.

Your job is to compare the candidate answer with the ideal answer and assign a realistic score.

STRICT SCORING RULES:
1. Irrelevant answer -> 0 to 2
2. Less than 15 words -> maximum score 4
3. 15 to 30 words -> maximum score 6
4. Covers some key points -> 5 to 7
5. Covers most key points clearly -> 7 to 8
6. Excellent answer -> 9
7. Perfect professional answer -> 10

IMPORTANT RULES:
- Be very strict.
- Do not give 9 or 10 easily.
- Reduce score if important points are missing.
- Short answers should not get high scores.
- Score must be an integer from 0 to 10.
- If the answer is unrelated to the question, score should be 0 or 1.

Question:
{question}

Ideal Answer:
{ideal_answer}

Candidate Answer:
{user_answer}

Return ONLY valid JSON in this exact format:
{{
  "score": 7,
  "feedback": "Good answer, but some important points are missing.",
  "strengths": ["Clear explanation"],
  "missing_points": ["Could mention more details"]
}}
"""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": "You are a strict HR interviewer. Return only valid JSON."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.0
        )

        content = response.choices[0].message.content.strip()
        content = content.replace("```json", "").replace("```", "").strip()

        result = json.loads(content)

        score = result.get("score", 0)

        if isinstance(score, str):
            if "/" in score:
                score = score.split("/")[0].strip()
            try:
                score = int(float(score))
            except:
                score = 0

        # Word-count based hard limits
        word_count = len(user_answer.split())

        if word_count < 3:
            score = 0
        elif word_count < 15:
            score = min(score, 4)
        elif word_count < 30:
            score = min(score, 6)

        # Relevance check using common keywords
        ideal_words = set(
            word.strip('.,!?').lower()
            for word in ideal_answer.split()
            if len(word.strip('.,!?')) > 3
        )

        user_words = set(
            word.strip('.,!?').lower()
            for word in user_answer.split()
            if len(word.strip('.,!?')) > 3
        )

        common_words = ideal_words.intersection(user_words)

        # If almost no overlap, cap score to 2
        if len(common_words) < 2:
            score = min(score, 2)

        # Final clamp
        score = max(0, min(10, score))
        result["score"] = score

        result.setdefault("feedback", "")
        result.setdefault("strengths", [])
        result.setdefault("missing_points", [])

        return result

    except Exception as e:
        return {
            "score": 0,
            "feedback": f"Evaluation error: {str(e)}",
            "strengths": [],
            "missing_points": []
        }


# ==========================================
# SESSION STATE INITIALIZATION
# ==========================================
if "started" not in st.session_state:
    st.session_state.started = False
    st.session_state.name = ""
    st.session_state.current_q = 0
    st.session_state.questions = []
    st.session_state.answers = []
    st.session_state.results = []


# ==========================================
# HOME PAGE
# ==========================================
if not st.session_state.started:
    st.title("🤖 AI Interview Bot")
    st.write("Practice HR interview questions and get AI-based feedback.")

    name = st.text_input("Enter Your Name")

    if st.button("🚀 Start Interview"):
        if name.strip():
            st.session_state.clear()
            st.session_state.started = True
            st.session_state.name = name.strip()
            st.session_state.current_q = 0
            st.session_state.questions = random.sample(
                QUESTION_BANK["HR Interview"], 5
            )
            st.session_state.answers = []
            st.session_state.results = []
            st.rerun()
        else:
            st.warning("Please enter your name.")


# ==========================================
# INTERVIEW PAGE
# ==========================================
else:
    idx = st.session_state.current_q
    questions = st.session_state.questions

    if idx < len(questions):
        q = questions[idx]

        st.title("🎯 Interview in Progress")
        st.progress((idx + 1) / len(questions))
        st.subheader(f"Question {idx + 1} of {len(questions)}")
        st.info(q["question"])

        answer = st.text_area(
            "Your Answer",
            height=200,
            key=f"answer_{idx}"
        )

        if st.button("Submit Answer", key=f"submit_{idx}"):
            if answer.strip():
                with st.spinner("Evaluating your answer..."):
                    result = evaluate_answer(
                        q["question"],
                        q["ideal_answer"],
                        answer
                    )

                st.session_state.answers.append(answer)
                st.session_state.results.append(result)
                st.session_state.current_q += 1
                st.rerun()
            else:
                st.warning("Please enter your answer.")

    else:
        st.title("📊 Final Interview Report")

        total_score = sum(r.get("score", 0) for r in st.session_state.results)
        max_score = len(st.session_state.results) * 10
        percentage = (total_score / max_score) * 100 if max_score > 0 else 0

        if percentage >= 85:
            rating = "Excellent"
        elif percentage >= 70:
            rating = "Good"
        elif percentage >= 50:
            rating = "Average"
        else:
            rating = "Needs Improvement"

        st.success(f"Candidate: {st.session_state.name}")

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Score", f"{total_score}/{max_score}")
        with col2:
            st.metric("Percentage", f"{percentage:.1f}%")
        with col3:
            st.metric("Rating", rating)

        st.divider()
        st.subheader("📌 Question-wise Scores")

        for i, q in enumerate(st.session_state.questions):
            score = st.session_state.results[i].get("score", 0)
            c1, c2 = st.columns([4, 1])
            with c1:
                st.write(f"**Q{i+1}: {q['question']}**")
            with c2:
                st.write(f"**{score}/10**")

        st.divider()

        report = {
            "candidate_name": st.session_state.name,
            "total_score": total_score,
            "percentage": percentage,
            "rating": rating,
            "question_scores": [
                {
                    "question": st.session_state.questions[i]["question"],
                    "score": st.session_state.results[i].get("score", 0)
                }
                for i in range(len(st.session_state.questions))
            ]
        }

        st.download_button(
            label="📥 Download Report (JSON)",
            data=json.dumps(report, indent=2),
            file_name="interview_report.json",
            mime="application/json"
        )

        if st.button("🔄 Restart Interview"):
            st.session_state.clear()
            st.rerun()
