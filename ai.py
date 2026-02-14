"""OpenAI integration for ideation chat and carousel generation."""

import json
import re
from openai import OpenAI

from config import OPENAI_API_KEY, OPENAI_MODEL
from prompts import IDEATION_SYSTEM, GENERATION_SYSTEM


def _get_client() -> OpenAI:
    if not OPENAI_API_KEY:
        raise ValueError(
            "OPENAI_API_KEY not set. Add it to .env or set the environment variable."
        )
    return OpenAI(api_key=OPENAI_API_KEY)


def chat_ideate(messages: list[dict], memory_context: str = "") -> str:
    """Continue the ideation conversation. Returns assistant message."""
    client = _get_client()
    system_content = IDEATION_SYSTEM
    if memory_context:
        system_content += f"\n\n{memory_context}"
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[{"role": "system", "content": system_content}] + messages,
    )
    return response.choices[0].message.content


def generate_carousel(topic: str) -> dict:
    """
    Generate a full carousel post for the given topic.
    Returns dict with: topic, hook, content_slides, cta
    """
    client = _get_client()
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "system", "content": GENERATION_SYSTEM},
            {
                "role": "user",
                "content": f"Generate a TikTok carousel for this topic: {topic}",
            },
        ],
    )
    text = response.choices[0].message.content.strip()

    # Strip markdown code blocks if present
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\n?", "", text)
        text = re.sub(r"\n?```\s*$", "", text)

    return json.loads(text)
