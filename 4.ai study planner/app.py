# AI Study Planner (`app.py`)

import streamlit as st
import json
import re
from groq import Groq
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.platypus.flowables import KeepTogether
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from io import BytesIO

# ==========================================
# CONFIGURATION
# ==========================================
GROQ_API_KEY = ""
client = Groq(api_key=GROQ_API_KEY)

st.set_page_config(
    page_title="AI Study Planner",
    page_icon="📚",
    layout="wide"
)

DIFFICULTY_LEVELS = ["Easy", "Medium", "Hard"]


# ==========================================
# GENERATE STUDY PLAN USING GROQ
# ==========================================
def generate_study_plan(subjects, days, hours_per_day, topics):
    subject_text = "\n".join(
        [f"- {s['name']} (Difficulty: {s['difficulty']})" for s in subjects]
    )

    topics_text = topics.strip() if topics.strip() else "No specific topics provided."

    prompt = f"""
Create a personalized day-by-day study plan.

Subjects:
{subject_text}

Number of Days Available: {days}
Daily Study Hours: {hours_per_day}

Topics to Cover:
{topics_text}

Instructions:
- Generate a study plan for exactly {days} days.
- Allocate more time to Hard subjects.
- Keep each day practical and realistic.
- Add revision on the final day.
- For each day, include a detailed description of exactly 4 meaningful lines.
- Each line should contain one complete sentence.
- Line 1: Explain the main learning goal for the day.
- Line 2: Explain which concepts or chapters should be covered.
- Line 3: Explain the best study method (notes, practice, revision, coding, etc.).
- Line 4: Provide a motivational tip or reminder.
- Each line should be 1-2 sentences long.
- Line 1: Explain the main learning goal for the day.
- Line 2: Explain the best study method (notes, practice, revision, coding, etc.).
- Line 3: Provide a motivational tip or reminder.
- The description should explain what to focus on, how to study, and include a motivational tip.

Return ONLY valid JSON in this format:
[
  {{
    "day": 1,
    "description": "Today, focus on understanding the core concepts and building a strong foundation in the selected topics.
Cover the important chapters carefully and make sure you understand each concept clearly.
Study actively by taking notes, solving examples, and practicing questions to reinforce your understanding.
Stay consistent and believe in your progress because small efforts every day lead to excellent results.",
    "tasks": [
      {{
        "subject": "Python",
        "topic": "Variables and Data Types",
        "hours": 2
      }},
      {{
        "subject": "Java",
        "topic": "OOP Basics",
        "hours": 1
      }}
    ]
  }}
]
"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": "You are an expert study planner. Return only valid JSON."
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

    # Extract JSON array if extra text is returned
    match = re.search(r"\[.*\]", content, re.DOTALL)
    if match:
        content = match.group(0)

    # Fix raw newlines inside description values
    content = re.sub(
        r'"description"\s*:\s*"(.*?)"',
        lambda m: '"description": "' + m.group(1).replace('\n', '\\n') + '"',
        content,
        flags=re.DOTALL
    )

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        st.error("AI returned invalid JSON. Please try again.")
        st.code(content)
        return []


# ==========================================
# PDF GENERATOR
# ==========================================
def create_pdf(student_name, plan, days, hours_per_day):
    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Heading1'],
        fontSize=22,
        leading=28,
        textColor=HexColor('#1E3A8A'),
        alignment=TA_LEFT,
        spaceAfter=12,
    )

    body_style = styles['BodyText']
    body_style.leading = 16

    elements = []

    elements.append(Paragraph("AI Study Planner Report", title_style))
    elements.append(Paragraph(f"<b>Student Name:</b> {student_name}", body_style))
    elements.append(Paragraph(f"<b>Total Days:</b> {days}", body_style))
    elements.append(Paragraph(f"<b>Daily Study Hours:</b> {hours_per_day}", body_style))
    elements.append(Spacer(1, 0.2 * inch))

    for day_data in plan:
        day_elements = []
        day_elements.append(
            Paragraph(f"<b>Day {day_data['day']}</b>", styles['Heading3'])
        )

        if day_data.get("description"):
            desc = day_data["description"].replace("\n", "<br/>")
            day_elements.append(Paragraph(desc, body_style))
            day_elements.append(Spacer(1, 0.1 * inch))

        for task in day_data["tasks"]:
            line = (
                f"• <b>{task['subject']}</b> - {task['topic']} "
                f"({task['hours']} hour(s))"
            )
            day_elements.append(Paragraph(line, body_style))

        day_elements.append(Spacer(1, 0.15 * inch))
        elements.append(KeepTogether(day_elements))

    doc.build(elements)
    buffer.seek(0)
    return buffer


# ==========================================
# UI
# ==========================================
st.title("📚 AI Study Planner")
st.write("Create a personalized day-by-day study plan using AI.")

student_name = st.text_input("Enter Your Name")

subjects_input = st.text_area(
    "Enter Subject Names (one per line or comma separated)",
    placeholder="Python\nJava\nMathematics"
)

selected_subjects = [
    subject.strip()
    for subject in re.split(r"[\n,]+", subjects_input)
    if subject.strip()
]

subject_details = []

if selected_subjects:
    st.subheader("Set Difficulty Level for Each Subject")

    for subject in selected_subjects:
        difficulty = st.selectbox(
            f"Difficulty for {subject}",
            DIFFICULTY_LEVELS,
            key=f"difficulty_{subject}"
        )

        subject_details.append({
            "name": subject,
            "difficulty": difficulty
        })

days = st.number_input(
    "Number of Days Available Until Exam",
    min_value=1,
    max_value=365,
    value=7
)

hours_per_day = st.number_input(
    "Daily Study Hours",
    min_value=1,
    max_value=12,
    value=3
)

topics = st.text_area(
    "Topics to Cover (Optional)",
    placeholder="Variables\nFunctions\nOOP"
)


# ==========================================
# GENERATE PLAN
# ==========================================
if st.button("🚀 Generate Study Plan"):
    if not student_name.strip():
        st.warning("Please enter your name.")
    elif not subject_details:
        st.warning("Please enter at least one subject.")
    else:
        with st.spinner("Generating your personalized study plan..."):
            plan = generate_study_plan(
                subject_details,
                days,
                hours_per_day,
                topics
            )

            if plan:
                st.session_state.plan = plan
                st.session_state.student_name = student_name
                st.session_state.days = days
                st.session_state.hours_per_day = hours_per_day


# ==========================================
# DISPLAY PLAN
# ==========================================
if "plan" in st.session_state:
    st.success("Study Plan Generated Successfully!")

    st.subheader("📅 Your Study Plan")

    for day_data in st.session_state.plan:
        with st.expander(f"Day {day_data['day']}"):
            if day_data.get("description"):
                st.info(day_data["description"])

            for task in day_data["tasks"]:
                st.write(
                    f"📘 **{task['subject']}** — {task['topic']} "
                    f"({task['hours']} hour(s))"
                )

    pdf_buffer = create_pdf(
        st.session_state.student_name,
        st.session_state.plan,
        st.session_state.days,
        st.session_state.hours_per_day
    )

    st.download_button(
        label="📥 Download Study Plan PDF",
        data=pdf_buffer,
        file_name="study_plan.pdf",
        mime="application/pdf"
    )

    if st.button("🔄 Create New Plan"):
        st.session_state.clear()
        st.rerun()
