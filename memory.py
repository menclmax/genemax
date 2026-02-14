"""
Supabase-backed memory for the chatbot.
Stores conversations and distilled memories so the AI can reference past sessions.
"""

from datetime import datetime
from typing import Optional

from config import SUPABASE_URL, SUPABASE_SERVICE_KEY


def _get_client():
    if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
        return None
    try:
        from supabase import create_client
        return create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
    except Exception:
        return None


def is_available() -> bool:
    """Check if Supabase memory is configured and reachable."""
    client = _get_client()
    if not client:
        return False
    try:
        client.table("memory_facts").select("id").limit(1).execute()
        return True
    except Exception:
        return False


def get_memory_context() -> str:
    """
    Load recent memory facts and last conversation summary for AI context.
    Returns a string to inject into the system prompt.
    """
    client = _get_client()
    if not client:
        return ""

    parts = []

    try:
        # Recent memory facts (preferences, past topics, etc.)
        r = (
            client.table("memory_facts")
            .select("content, created_at")
            .order("created_at", desc=True)
            .limit(15)
            .execute()
        )
        if r.data and len(r.data) > 0:
            facts = [f"• {row['content']}" for row in r.data]
            parts.append(
                "What you remember from past sessions:\n" + "\n".join(facts)
            )

        # Last conversation's messages (for continuity)
        conv = (
            client.table("conversations")
            .select("id")
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        if conv.data:
            msg_r = (
                client.table("messages")
                .select("role, content")
                .eq("conversation_id", conv.data[0]["id"])
                .order("created_at")
                .limit(20)
                .execute()
            )
            if msg_r.data and len(msg_r.data) > 0:
                msgs = []
                for m in msg_r.data[-10:]:  # Last 10 messages
                    who = "User" if m["role"] == "user" else "You"
                    msgs.append(f"{who}: {m['content'][:200]}{'...' if len(m['content']) > 200 else ''}")
                parts.append(
                    "Last conversation (for context):\n" + "\n".join(msgs)
                )
    except Exception:
        pass

    if not parts:
        return ""

    return "\n\n---\n\n" + "\n\n".join(parts)


def start_conversation() -> Optional[str]:
    """Create a new conversation and return its ID."""
    client = _get_client()
    if not client:
        return None
    try:
        r = client.table("conversations").insert(
            {"created_at": datetime.utcnow().isoformat()}
        ).execute()
        if r.data and len(r.data) > 0:
            return r.data[0]["id"]
    except Exception:
        pass
    return None


def save_message(conversation_id: str, role: str, content: str) -> bool:
    """Append a message to a conversation."""
    client = _get_client()
    if not client:
        return False
    try:
        client.table("messages").insert(
            {
                "conversation_id": conversation_id,
                "role": role,
                "content": content,
                "created_at": datetime.utcnow().isoformat(),
            }
        ).execute()
        return True
    except Exception:
        return False


def add_memory_fact(fact: str) -> bool:
    """Store a distilled memory (e.g. approved topic, preference)."""
    client = _get_client()
    if not client:
        return False
    try:
        client.table("memory_facts").insert(
            {
                "content": fact[:500],
                "created_at": datetime.utcnow().isoformat(),
            }
        ).execute()
        return True
    except Exception:
        return False
