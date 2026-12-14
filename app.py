"""VisionX AI - Smart Image Analyzer (main Streamlit app)."""

import base64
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
st.set_page_config(page_title="VisionX AI", page_icon="👁️", layout="wide")

BASE_DIR = Path(__file__).parent

# ---------- EDIT THIS: your portfolio details ----------
CREATOR = {
    "name": "Aswini Swain",
    "role": "BCA Student & AI Developer",
    "bio": "I build AI-powered apps with Python. VisionX AI is one of my portfolio projects.",
    "github": "",  # e.g. "https://github.com/your-username"
    "linkedin": "https://www.linkedin.com/in/aswini-swain-a3ab66329",
    "portfolio": "https://www.foliov.com/u/aswini-swain",
    "email": "",   # e.g. "you@example.com"
}
TECH_STACK = ["Python", "Streamlit", "Groq Vision AI", "Pillow"]

EXAMPLE_QUESTIONS = [
    "What is happening in this image?",
    "Describe everything you see.",
    "Identify the objects in this image.",
    "Explain this image in simple English.",
    "What is the purpose of the main object?",
]

# Analysis modes: label shown to the user -> extra instruction sent to the AI
ANALYSIS_MODES = {
    "🧠 General": "",
    "🔎 Objects & details": (
        "Focus on listing every distinct object, person, animal and visible text, "
        "with their colours and positions in the image."
    ),
    "📝 Read text (OCR)": (
        "Focus on reading any text in the image exactly as written, then explain "
        "what the text means. If there is no text, say so."
    ),
    "♿ Accessibility description": (
        "Write a clear description for a visually impaired person: the scene, "
        "people, colours, mood and any text."
    ),
    "🧒 Explain like I'm 10": (
        "Explain the answer in very simple words, as if talking to a 10-year-old."
    ),
}


# ---------- Helper functions ----------
def clean_html(text):
    """Remove blank lines, which can break HTML blocks in Streamlit."""
    return "\n".join(line for line in text.splitlines() if line.strip())


def load_css():
    """Read assets/style.css and inject it into the page."""
    css = (BASE_DIR / "assets" / "style.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{clean_html(css)}</style>", unsafe_allow_html=True)


def answer_to_html(text):
    """Convert the AI's text (with **bold**, lists...) into safe HTML."""
    safe_text = html.escape(text, quote=False)  # stop the AI text from injecting HTML
    converted = markdown.markdown(safe_text, extensions=["nl2br", "tables", "fenced_code"])
    return clean_html(converted)


def creator_card_html():
    """Build the 'About the creator' card from the CREATOR settings."""
    name = html.escape(CREATOR["name"])
    initials = "".join(word[0] for word in CREATOR["name"].split()[:2]).upper() or "V"

    # Add your portrait to the assets folder.
    # Supported names: profile.jpg, profile.jpeg, profile.png, profile.webp
    photo_path = next(
        (
            BASE_DIR / "assets" / filename
            for filename in ("profile.jpg", "profile.jpeg", "profile.png", "profile.webp")
            if (BASE_DIR / "assets" / filename).is_file()
        ),
        None,
    )

    if photo_path is not None:
        encoded = base64.b64encode(photo_path.read_bytes()).decode("utf-8")
        mime_type = {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".webp": "image/webp",
        }.get(photo_path.suffix.lower(), "image/jpeg")
        avatar = (
            f'<img class="creator-photo" '
            f'src="data:{mime_type};base64,{encoded}" alt="{name}">'
        )
    else:
        avatar = f'<div class="creator-avatar">{html.escape(initials)}</div>'

    links = []
    for label, key in [("GitHub", "github"), ("LinkedIn", "linkedin"), ("Portfolio", "portfolio")]:
        url = CREATOR.get(key, "")
        if url.startswith(("http://", "https://")):  # only allow real web links
            safe_url = html.escape(url, quote=True)
            links.append(
                f'<a class="creator-link" href="{safe_url}" target="_blank" '
                f'rel="noopener noreferrer">{label}</a>'
            )
    if CREATOR.get("email"):
        links.append(
            f'<a class="creator-link" href="mailto:{html.escape(CREATOR["email"], quote=True)}">Email</a>'
        )
    links_html = "".join(links)
    stack_html = "".join(f'<span class="info-chip">{html.escape(tech)}</span>' for tech in TECH_STACK)

    return clean_html(
        f"""<div class="creator-card">
{avatar}
<div class="creator-body">
<div class="chat-label">Created by</div>
<div class="creator-name">{name}</div>
<div class="creator-role">{html.escape(CREATOR['role'])}</div>
<p class="creator-bio">{html.escape(CREATOR['bio'])}</p>
<div>{links_html}</div>
<div>{stack_html}</div>
</div>
</div>"""
    )


def set_question(text):
    """Called when an example button is clicked."""
    st.session_state.question = text


def clear_history():
    """Called when the Clear Chat History button is clicked."""
    st.session_state.history = []


def reset_image():
    """Remove the image: new widget keys give fresh, empty uploader and camera."""
    st.session_state.uploader_key += 1
    st.session_state.rotation = 0
    st.session_state.image_id = None


def rotate_left():
    st.session_state.rotation = (st.session_state.rotation + 90) % 360


def rotate_right():
    st.session_state.rotation = (st.session_state.rotation - 90) % 360


# ---------- Session state (the app's memory between clicks) ----------
if "history" not in st.session_state:
    st.session_state.history = []
if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0
if "question" not in st.session_state:
    st.session_state.question = ""
if "rotation" not in st.session_state:
    st.session_state.rotation = 0
if "image_id" not in st.session_state:
    st.session_state.image_id = None

load_css()

# ---------- Hero section ----------
st.markdown(
    clean_html(
        f"""<div class="hero">
<div class="hero-logo">👁️</div>
<h1 class="hero-title">VisionX AI</h1>
<p class="hero-tagline">See Beyond Pixels. Understand Everything.</p>
<div class="hero-by">👨‍💻 Created by {html.escape(CREATOR['name'])}</div>
</div>"""
    ),
    unsafe_allow_html=True,
)

# ---------- Section 1: Upload or camera ----------
st.markdown('<div class="section-title">📤 1. Add your image</div>', unsafe_allow_html=True)

tab_upload, tab_camera = st.tabs(["📁 Upload file", "📷 Use camera"])

with tab_upload:
    uploaded_file = st.file_uploader(
        "Upload an image",
        type=["jpg", "jpeg", "png", "webp"],
        key=f"uploader_{st.session_state.uploader_key}",
        label_visibility="collapsed",
    )

with tab_camera:
    st.caption("Your browser will ask for permission to use the camera.")
    camera_photo = st.camera_input(
        "Take a photo",
        key=f"camera_{st.session_state.uploader_key}",
        label_visibility="collapsed",
    )

# Decide which one to use: an uploaded file wins, otherwise the camera photo
active_file = None
source_label = ""
if uploaded_file is not None:
    active_file = uploaded_file
    source_label = "📁 Upload"
elif camera_photo is not None:
    active_file = camera_photo
    source_label = "📷 Camera"
    if "." not in active_file.name:  # camera photos may arrive without an extension
        try:
            active_file.name = "camera_photo.jpg"
        except AttributeError:
            pass

st.caption("🔒 Your image is sent to Groq's AI to answer your question. This app does not save it.")

image = None  # stays None until we have a valid image

if active_file is not None:
    is_valid, error_message = validate_upload(active_file)
    if not is_valid:
        st.error(error_message)
    else:
        # A new image starts with no rotation
        image_id = f"{active_file.name}-{active_file.size}"
        if st.session_state.image_id != image_id:
            st.session_state.image_id = image_id
            st.session_state.rotation = 0

        original = load_image(active_file)
        info = get_image_info(active_file, original)
        if st.session_state.rotation:
            image = original.rotate(st.session_state.rotation, expand=True)
        else:
            image = original
        info["width"], info["height"] = image.size

        # 8 : 5 is close to the golden ratio (1.6), so the image and details feel balanced
        col_image, col_info = st.columns([8, 5], gap="medium")
        with col_image:
            st.image(image)
            btn_left, btn_right, btn_remove = st.columns(3)
            with btn_left:
                st.button("↺ Rotate left", on_click=rotate_left, key="rotate_left")
            with btn_right:
                st.button("↻ Rotate right", on_click=rotate_right, key="rotate_right")
            with btn_remove:
                st.button("🗑️ Remove", on_click=reset_image, key="remove_image")
        with col_info:
            st.markdown(
                clean_html(
                    f"""<div class="glass-card">
<div class="section-title">🖼️ Image details</div>
<span class="info-chip">{source_label}</span>
<span class="info-chip">📄 {html.escape(info['name'])}</span>
<span class="info-chip">📐 {info['width']} × {info['height']} px</span>
<span class="info-chip">🎞️ {info['format']}</span>
<span class="info-chip">💾 {info['size_kb']} KB</span>
</div>"""
                ),
                unsafe_allow_html=True,
            )

        with st.expander("🔍 View full-size preview"):
            st.image(image)

# ---------- Sections 2-4: only after a valid image ----------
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

    st.markdown('<div class="section-title">🎯 3. Choose analysis mode</div>', unsafe_allow_html=True)
    st.selectbox(
        "Analysis mode",
        options=list(ANALYSIS_MODES.keys()),
        key="mode",
        label_visibility="collapsed",
    )

    st.markdown('<div class="section-title">🌐 4. Choose answer language</div>', unsafe_allow_html=True)
    st.radio(
        "Answer language",
        options=list(LANGUAGES.keys()),
        horizontal=True,
        key="language",
        label_visibility="collapsed",
    )

    # ---------- Analyze ----------
    st.write("")  # a little breathing room above the main button
    if st.button("✨ Analyze Image", key="analyze_btn"):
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

                # Add the analysis-mode instruction in front of the user's question
                mode_instruction = ANALYSIS_MODES[st.session_state.mode]
                if mode_instruction:
                    final_question = f"{mode_instruction}\n\nUser question: {question}"
                else:
                    final_question = question

                answer, error_message = analyze_image(image_data, final_question, language_name)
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
                        "image": active_file.name,
                        "language": st.session_state.language,
                        "mode": st.session_state.mode,
                    }
                )

# ---------- Results: newest answer in a response card ----------
history = st.session_state.history

if history:
    latest = history[-1]
    latest_language = latest.get("language", "English")
    latest_mode = latest.get("mode", "🧠 General")

    st.markdown('<div class="section-title">🤖 AI Response</div>', unsafe_allow_html=True)
    st.markdown(
        clean_html(
            f"""<div class="response-card">
<div class="chat-label">Question: {html.escape(latest['question'])} · {html.escape(latest_language)} · {html.escape(latest_mode)}</div>
{answer_to_html(latest['answer'])}
</div>"""
        ),
        unsafe_allow_html=True,
    )

    # Download the answer as a text file (works for Hindi, Odia and Telugu too)
    download_text = (
        "VisionX AI - Image Analysis\n"
        f"Image: {latest['image']}\n"
        f"Question: {latest['question']}\n"
        f"Language: {latest_language}\n"
        f"Mode: {latest_mode}\n\n"
        f"{latest['answer']}\n"
    )
    st.download_button(
        "⬇️ Download this answer",
        data=download_text.encode("utf-8"),
        file_name="visionx_answer.txt",
        mime="text/plain",
        key="download_latest",
    )

    # ---------- Chat history: all earlier questions ----------
    st.markdown('<div class="section-title">🕘 Chat history</div>', unsafe_allow_html=True)

    if len(history) == 1:
        st.caption("Your earlier questions will appear here.")

    for entry in history[:-1]:
        st.markdown(
            clean_html(
                f"""<div class="chat-user">
<div class="chat-label">You · {html.escape(entry['image'])} · {html.escape(entry.get('language', 'English'))}</div>
{html.escape(entry['question'])}
</div>
<div class="chat-ai">
<div class="chat-label">VisionX AI</div>
{answer_to_html(entry['answer'])}
</div>"""
            ),
            unsafe_allow_html=True,
        )

    st.button("🧹 Clear Chat History", on_click=clear_history)

# ---------- Footer: about the creator ----------
st.markdown('<div class="section-title">👨‍💻 About the creator</div>', unsafe_allow_html=True)
st.markdown(creator_card_html(), unsafe_allow_html=True)