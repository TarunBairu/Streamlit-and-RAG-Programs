# AI Career Guidance Chatbot (`app.py`)


import streamlit as st
from groq import Groq
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.platypus.flowables import KeepTogether
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.colors import HexColor
from io import BytesIO
import re

# ==========================================
# CONFIGURATION
# ==========================================
GROQ_API_KEY = ""
client = Groq(api_key=GROQ_API_KEY)

st.set_page_config(
    page_title="AI Career Guidance Chatbot",
    page_icon="🎯",
    layout="wide"
)

# ==========================================
# AI CAREER GUIDANCE FUNCTION
# ==========================================
def get_career_guidance(name, education, interests, skills, goals, work_style):
    prompt = f"""
You are an expert career counselor.

Student Details:
Name: {name}
Education: {education}
Interests: {interests}
Skills: {skills}
Career Goals: {goals}
Preferred Work Style: {work_style}

Provide a detailed career guidance report using the following markdown format:

# Recommended Careers
- Career 1
- Career 2
- Career 3

# Why These Careers Match You
Write 4-6 lines explaining why these careers suit the student.

# Skills to Learn
- Skill 1
- Skill 2
- Skill 3

# Step-by-Step Roadmap
1. Step 1
2. Step 2
3. Step 3

# Project Ideas
- Project 1
- Project 2
- Project 3

# Certifications to Consider
- Certification 1
- Certification 2

# Entry-Level Salary Outlook (India)
Write salary ranges for freshers.

# Final Advice
Write 6-8 lines of motivational and practical advice.
"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": "You are a professional career counselor. Provide practical and encouraging guidance."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.4
    )

    return response.choices[0].message.content.strip()


# ==========================================
# PDF GENERATOR
# ==========================================
def create_pdf(student_name, content):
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
    elements.append(Paragraph("AI Career Guidance Report", title_style))
    elements.append(Paragraph(f"<b>Student Name:</b> {student_name}", body_style))
    elements.append(Spacer(1, 12))

    # Convert markdown-ish text to simple paragraphs
    for line in content.split("\n"):
        line = line.strip()
        if not line:
            elements.append(Spacer(1, 6))
            continue

        if line.startswith("# "):
            elements.append(Paragraph(f"<b>{line[2:]}</b>", styles['Heading2']))
        elif line.startswith("- "):
            elements.append(Paragraph(f"• {line[2:]}", body_style))
        else:
            elements.append(Paragraph(line, body_style))

    doc.build(elements)
    buffer.seek(0)
    return buffer


# ==========================================
# UI
# ==========================================
st.title("🎯 AI Career Guidance Chatbot")
st.write("Get personalized career recommendations, roadmap, skills, and project ideas.")

name = st.text_input("Enter Your Name")
education = st.text_input("Education", placeholder="B.Tech Computer Science")

interests = st.text_area(
    "Interests",
    placeholder="Artificial Intelligence, Programming, Problem Solving"
)

skills = st.text_area(
    "Current Skills",
    placeholder="Python, SQL, Communication"
)

goals = st.text_area(
    "Career Goals",
    placeholder="I want to become an AI Engineer."
)

work_style = st.selectbox(
    "Preferred Work Style",
    [
        "Analytical and Technical",
        "Creative and Design-Oriented",
        "Business and Communication",
        "Research and Problem Solving",
        "Leadership and Management"
    ]
)

# ==========================================
# GENERATE GUIDANCE
# ==========================================
if st.button("🚀 Get Career Guidance"):
    if not name.strip():
        st.warning("Please enter your name.")
    elif not education.strip():
        st.warning("Please enter your education.")
    elif not interests.strip():
        st.warning("Please enter your interests.")
    else:
        with st.spinner("Analyzing your profile and generating recommendations..."):
            try:
                guidance = get_career_guidance(
                    name,
                    education,
                    interests,
                    skills,
                    goals,
                    work_style
                )

                st.session_state.guidance = guidance
                st.session_state.student_name = name

            except Exception as e:
                st.error(f"Error: {str(e)}")

# ==========================================
# DISPLAY OUTPUT
# ==========================================
if "guidance" in st.session_state:
    st.success("Career Guidance Generated Successfully!")

    st.markdown(st.session_state.guidance)

    pdf_buffer = create_pdf(
        st.session_state.student_name,
        st.session_state.guidance
    )

    st.download_button(
        label="📥 Download PDF Report",
        data=pdf_buffer,
        file_name="career_guidance_report.pdf",
        mime="application/pdf"
    )

    if st.button("🔄 Start Over"):
        st.session_state.clear()
        st.rerun()

