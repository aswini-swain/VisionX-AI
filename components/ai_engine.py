"""AI engine for VisionX AI: sends an image + question to a Groq vision model."""

import os
import re

import groq
from dotenv import load_dotenv
from groq import Groq

load_dotenv()  # read the .env file into the environment

# Change the model here (or set GROQ_VISION_MODEL in .env) if Groq retires it
DEFAULT_MODEL = "qwen/qwen3.8-27b"
MODEL_NAME = os.getenv("GROQ_VISION_MODEL", DEFAULT_MODEL)

# Button label shown to the user  ->  language name sent to the AI
LANGUAGES = {
    "English": "English",
    "हिन्दी": "Hindi",
    "ଓଡ଼ିଆ": "Odia",
    "తెలుగు": "Telugu",
}

BASE_PROMPT = (
    "You are VisionX AI, an expert image analyst. Answer the user's question "
    "using only what is actually visible in the image. If something is unclear "
    "or not visible, say so honestly instead of guessing. Be clear and well organised."
)


def build_system_prompt(language):
    """Add the language rule to the base instructions."""
    if language == "English":
        return BASE_PROMPT + " Write your entire answer in English."
    return (
        BASE_PROMPT
        + f" Write your entire answer in {language}, using the native {language} "
        "script (not English letters). Use simple, natural wording, even if the "
        "user's question is written in another language."
    )


def get_client():
    """Create the Groq client. Returns (client, error_message)."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return None, "API key not found. Add GROQ_API_KEY to your .env file."
    return Groq(api_key=api_key), ""


def _clean_answer(text):
    """Remove <think>...</think> blocks that some models add."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def analyze_image(image_data_url, question, language="English"):
    """Send the image and question to the model.

    Returns (answer, error_message). Exactly one of them is an empty string.
    """
    if not question or not question.strip():
        return "", "Please type a question about your image."
    if not image_data_url:
        return "", "Please upload an image first."

    client, error = get_client()
    if error:
        return "", error

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": build_system_prompt(language)},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": question.strip()},
                        {"type": "image_url", "image_url": {"url": image_data_url}},
                    ],
                },
            ],
            temperature=0.4,
            max_completion_tokens=2048,
        )
        answer = _clean_answer(response.choices[0].message.content or "")
        if not answer:
            return "", "The model returned an empty answer. Please try again."
        return answer, ""

    except groq.AuthenticationError:
        return "", "Your API key was rejected. Check GROQ_API_KEY in .env."
    except groq.RateLimitError:
        return "", "Rate limit reached. Please wait a minute and try again."
    except groq.NotFoundError:
        return "", f"Model '{MODEL_NAME}' was not found. It may have been retired."
    except groq.BadRequestError as exc:
        return "", f"The request was rejected (image too large or bad format?): {exc.message}"
    except groq.APIConnectionError:
        return "", "Could not reach Groq. Check your internet connection."
    except groq.APIStatusError as exc:
        return "", f"Groq returned an error (code {exc.status_code}). Please try again."
    except Exception as exc:  # last safety net
        return "", f"Unexpected error: {exc}"