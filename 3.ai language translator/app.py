import streamlit as st
from groq import Groq

# ==========================================
# CONFIGURATION
# ==========================================
GROQ_API_KEY = ""

client = Groq(api_key=GROQ_API_KEY)

st.set_page_config(
    page_title="AI Language Translator",
    page_icon="🌍",
    layout="wide"
)

# ==========================================
# LANGUAGE LIST
# ==========================================
LANGUAGES = [
    "English",
    "Telugu",
    "Hindi",
    "Tamil",
    "Kannada",
    "Malayalam",
    "Marathi",
    "Bengali",
    "Gujarati",
    "Punjabi",
    "Urdu",
    "French",
    "German",
    "Spanish",
    "Italian",
    "Portuguese",
    "Russian",
    "Chinese",
    "Japanese",
    "Korean",
    "Arabic"
]

# ==========================================
# TRANSLATION FUNCTION
# ==========================================
def translate_text(text, source_language, target_language):
    prompt = f"""
Translate the following text from {source_language} to {target_language}.

Rules:
- Preserve the original meaning.
- Return only the translated text.
- Do not include explanations.
- Do not include quotes.

Text:
{text}
"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": "You are a professional translator."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0
    )

    return response.choices[0].message.content.strip()


# ==========================================
# UI
# ==========================================
st.title("🌍 AI Language Translator")
st.write("Translate text between multiple languages using Groq AI.")

col1, col2 = st.columns(2)

with col1:
    source_language = st.selectbox(
        "From Language",
        LANGUAGES,
        index=0
    )

with col2:
    target_language = st.selectbox(
        "To Language",
        LANGUAGES,
        index=1
    )

# Swap languages
if st.button("🔄 Swap Languages"):
    source_language, target_language = target_language, source_language

# Input text
input_text = st.text_area(
    "Enter Text to Translate",
    height=200,
    placeholder="Type your text here..."
)

# Translate button
if st.button("🚀 Translate"):
    if not input_text.strip():
        st.warning("Please enter some text.")
    elif source_language == target_language:
        st.warning("Source and target languages must be different.")
    else:
        with st.spinner("Translating..."):
            try:
                translated_text = translate_text(
                    input_text,
                    source_language,
                    target_language
                )

                st.success("Translation Completed!")

                st.text_area(
                    "Translated Text",
                    value=translated_text,
                    height=200
                )

            except Exception as e:
                st.error(f"Error: {str(e)}")

# Footer
st.markdown("---")
st.caption("Built with Streamlit + Groq API + Llama 3.3 70B")