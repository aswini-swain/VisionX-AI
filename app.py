"""VisionX AI - Smart Image Analyzer (main Streamlit app)."""

import html
from pathlib import Path

import markdown
import streamlit as st

from components.ai_engine import LANGUAGES, analyze_image
from components.image_processor import (
    get_image_info,
    image_to_base64,
    load_image,
    resize_image,
    validate_upload,
)

# ---------- Page setup (must be the first Streamlit command) ----------
st.set_page_config(page_title="VisionX AI", page_icon="👁️", layout="centered")

BASE_DIR = Path(__file__).parent

EXAMPLE_QUESTIONS = [
    "What is happening in this image?",
    "Describe everything you see.",
    "Identify the objects in this image.",
    "Explain this image in simple English.",
    "What is the purpose of the main object?",
]


# ---------- Helper functions ----------
def load_css():
    """Read assets/style.css and inject it into the page."""
    css = (BASE_DIR / "assets" / "style.css").read_text(encoding="utf-8")
    # Blank lines can break HTML blocks in Streamlit, so remove them
    css = "\n".join(line for line in css.splitlines() if line.strip())
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def answer_to_html(text):
    """Convert the AI's text (with **bold**, lists...) into safe HTML."""
    safe_text = html.escape(text, quote=False)  # stop the AI text from injecting HTML
    converted = markdown.markdown(safe_text, extensions=["nl2br", "tables", "fenced_code"])
    return "\n".join(line for line in converted.splitlines() if line.strip())


def set_question(text):
    """Called when an example button is clicked."""
    st.session_state.question = text


def clear_history():
    """Called when the Clear Chat History button is clicked."""
    st.session_state.history = []


def reset_image():
    """Called when Remove Image is clicked: a new key gives a fresh, empty uploader."""
    st.session_state.uploader_key += 1


# ---------- Session state (the app's memory between clicks) ----------
if "history" not in st.session_state:
    st.session_state.history = []
if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0
if "question" not in st.session_state:
    st.session_state.question = ""

load_css()

# ---------- Hero section ----------
st.markdown(
    """<div class="hero">
<div class="hero-logo">👁️</div>
<h1 class="hero-title">VisionX AI</h1>
<p class="hero-tagline">See Beyond Pixels. Understand Everything.</p>
</div>""",
    unsafe_allow_html=True,
)

# ---------- Section 1: Upload ----------
st.markdown('<div class="section-title">📤 1. Upload your image</div>', unsafe_allow_html=True)

uploaded_file = st.file_uploader(
    "Upload an image",
    type=["jpg", "jpeg", "png", "webp"],
    key=f"uploader_{st.session_state.uploader_key}",
    label_visibility="collapsed",
)

image = None  # stays None until we have a valid image

if uploaded_file is not None:
    is_valid, error_message = validate_upload(uploaded_file)
    if not is_valid:
        st.error(error_message)
    else:
        image = load_image(uploaded_file)
        info = get_image_info(uploaded_file, image)

        col_image, col_info = st.columns([3, 2])
        with col_image:
            st.image(image)
        with col_info:
            st.markdown(
                f"""<div class="glass-card">
<div class="section-title">🖼️ Image details</div>
<span class="info-chip">📄 {html.escape(info['name'])}</span>
<span class="info-chip">📐 {info['width']} × {info['height']} px</span>
<span class="info-chip">🎞️ {info['format']}</span>
<span class="info-chip">💾 {info['size_kb']} KB</span>
</div>""",
                unsafe_allow_html=True,
            )
            st.button("🗑️ Remove image", on_click=reset_image)
            st.caption("To replace it, remove it or simply drop a new image above.")

# ---------- Section 2: Ask a question (only after a valid upload) ----------
if image is not None:
    st.markdown('<div class="section-title">💬 2. Ask about your image</div>', unsafe_allow_html=True)

    # Example question buttons: first row of 3, second row of 2
    for row_number, row in enumerate([EXAMPLE_QUESTIONS[:3], EXAMPLE_QUESTIONS[3:]]):
        columns = st.columns(len(row))
        for column, example in zip(columns, row):
            with column:
                st.button(
                    example,
                    key=f"example_{row_number}_{example}",
                    on_click=set_question,
                    args=(example,),
                )

    st.text_area(
        "Your question",
        key="question",
        placeholder="Ask anything about your image...",
        height=110,
        label_visibility="collapsed",
    )

    # ---------- Language selector ----------
    st.markdown('<div class="section-title">🌐 3. Choose answer language</div>', unsafe_allow_html=True)

    st.radio(
        "Answer language",
        options=list(LANGUAGES.keys()),
        horizontal=True,
        key="language",
        label_visibility="collapsed",
    )

    # ---------- Analyze ----------
    if st.button("✨ Analyze Image"):
        question = st.session_state.question.strip()

        if not question:
            st.warning("Please type a question first, or click one of the examples.")
        else:
            loader = st.empty()  # an empty slot we fill with the loader, then clear
            loader.markdown(
                """<div class="loader-wrap">
<div class="loader"></div>
<div class="loader-text">VisionX AI is analyzing your image...</div>
</div>""",
                unsafe_allow_html=True,
            )

            try:
                small_image = resize_image(image)
                image_data = image_to_base64(small_image)
                language_name = LANGUAGES[st.session_state.language]
                answer, error_message = analyze_image(image_data, question, language_name)
            except Exception as exc:
                answer, error_message = "", f"Could not prepare the image: {exc}"

            loader.empty()  # remove the loader

            if error_message:
                st.error(error_message)
            else:
                st.session_state.history.append(
                    {
                        "question": question,
                        "answer": answer,
                        "image": uploaded_file.name,
                        "language": st.session_state.language,
                    }
                )

# ---------- Results: newest answer in a response card ----------
history = st.session_state.history

if history:
    latest = history[-1]
    st.markdown('<div class="section-title">🤖 AI Response</div>', unsafe_allow_html=True)
    st.markdown(
        f"""<div class="response-card">
<div class="chat-label">Question: {html.escape(latest['question'])} · {html.escape(latest.get('language', 'English'))}</div>
{answer_to_html(latest['answer'])}
</div>""",
        unsafe_allow_html=True,
    )

    # ---------- Chat history: all earlier questions ----------
    st.markdown('<div class="section-title">🕘 Chat history</div>', unsafe_allow_html=True)

    if len(history) == 1:
        st.caption("Your earlier questions will appear here.")

    for entry in history[:-1]:
        st.markdown(
            f"""<div class="chat-user">
<div class="chat-label">You · {html.escape(entry['image'])} · {html.escape(entry.get('language', 'English'))}</div>
{html.escape(entry['question'])}
</div>
<div class="chat-ai">
<div class="chat-label">VisionX AI</div>
{answer_to_html(entry['answer'])}
</div>""",
            unsafe_allow_html=True,
        )

    st.button("🧹 Clear Chat History", on_click=clear_history)