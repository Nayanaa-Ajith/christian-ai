"""
Memory module — builds conversation context for multi-turn dialogue.
Implements sliding window to stay within token limits.
"""

MAX_HISTORY_TURNS = 10  # Keep last 10 turns (5 user + 5 assistant)


def build_conversation_context(messages: list) -> list:
    """
    Converts Streamlit session messages to Anthropic API format.
    Applies sliding window to prevent context overflow.
    Skips image/verse-only messages that don't add conversational value.
    """
    api_messages = []

    for msg in messages:
        role = msg.get("role")
        content = msg.get("content", "").strip()

        # Skip empty or image-only messages
        if not content or content.startswith("🖼️ Generated image"):
            continue

        if role in ("user", "assistant"):
            # Strip HTML from assistant messages (verse cards etc.)
            if role == "assistant":
                import re
                content = re.sub(r'<[^>]+>', '', content).strip()
                if not content:
                    continue

            api_messages.append({"role": role, "content": content})

    # Sliding window — keep last N turns
    if len(api_messages) > MAX_HISTORY_TURNS * 2:
        api_messages = api_messages[-(MAX_HISTORY_TURNS * 2):]

    # Ensure alternating roles (API requirement)
    cleaned = []
    last_role = None
    for msg in api_messages:
        if msg["role"] != last_role:
            cleaned.append(msg)
            last_role = msg["role"]

    return cleaned