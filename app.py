"""
ChristianAI Assistant — Solulab Assignment
Powered by Groq (free) + Bible API + Pollinations image gen
"""

import streamlit as st
from utils.llm import get_ai_response
from utils.bible import fetch_verse
from utils.image_gen import generate_christian_image
from utils.safety import moderate_input, ModerationType
from utils.memory import build_conversation_context

st.set_page_config(
    page_title="ChristianAI",
    page_icon="✝️",
    layout="centered",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
  .verse-card {
    background: #f5f0e8;
    border-left: 4px solid #8b6914;
    padding: 12px 16px;
    border-radius: 6px;
    margin: 8px 0;
    font-style: italic;
    color: #3a2a0a;
  }
  .denom-badge {
    display: inline-block;
    background: #1a3a5c;
    color: white;
    font-size: 12px;
    padding: 2px 10px;
    border-radius: 99px;
    margin-bottom: 8px;
  }
  .safety-warning {
    background: #fff3cd;
    border-left: 4px solid #ffc107;
    padding: 10px 14px;
    border-radius: 6px;
    margin: 6px 0;
  }
  .refusal-box {
    background: #f8d7da;
    border-left: 4px solid #dc3545;
    padding: 10px 14px;
    border-radius: 6px;
    margin: 6px 0;
  }
</style>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("✝️ ChristianAI")
    st.caption("A scripture-grounded AI assistant")
    st.divider()

    api_key = st.text_input(
        "Groq API Key",
        type="password",
        placeholder="gsk_...",
        help="Free at console.groq.com → API Keys → Create API Key"
    )

    st.divider()

    denomination = st.selectbox(
        "Your tradition",
        options=[
            "Non-denominational", "Catholic",
            "Protestant (Reformed/Calvinist)", "Protestant (Lutheran)",
            "Protestant (Baptist)", "Protestant (Methodist)",
            "Eastern Orthodox", "Pentecostal / Charismatic", "Anglican / Episcopal",
        ],
        index=0,
    )

    st.divider()
    st.markdown("**Mode**")
    mode = st.radio(
        "Mode",
        ["💬 Chat & Q&A", "🖼️ Generate Image", "📖 Look up a Verse"],
        label_visibility="collapsed"
    )

    st.divider()
    if st.button("🗑️ Clear conversation"):
        st.session_state.messages = []
        st.session_state.verse_cache = {}
        st.rerun()

    st.divider()
    st.caption("Powered by Groq LLaMA 3.3 70B (free)\nBuilt for Solulab assignment")

# ── Session state ─────────────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "verse_cache" not in st.session_state:
    st.session_state.verse_cache = {}
if "denomination" not in st.session_state:
    st.session_state.denomination = denomination
if st.session_state.denomination != denomination:
    st.session_state.denomination = denomination

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown(f'<span class="denom-badge">✝ {denomination}</span>', unsafe_allow_html=True)
st.title("ChristianAI Assistant")
st.caption("Ask theological questions, explore scripture, or generate faith-inspired imagery.")

# ── Chat history ──────────────────────────────────────────────────────────────
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"], unsafe_allow_html=True)
        if msg.get("image_url"):
            st.image(msg["image_url"], caption=msg.get("image_caption", ""))
        if msg.get("verse_card"):
            st.markdown(msg["verse_card"], unsafe_allow_html=True)

# ── IMAGE MODE ────────────────────────────────────────────────────────────────
if mode == "🖼️ Generate Image":
    st.divider()
    st.subheader("🖼️ Christian Image Generator")
    img_prompt = st.text_area(
        "Image description",
        placeholder="e.g. The Good Shepherd carrying a lamb at golden hour...",
        height=80
    )
    img_style = st.selectbox("Style", ["painterly", "stained glass", "icon art", "realistic", "watercolor"])

    if st.button("✨ Generate", type="primary", disabled=not img_prompt):
        if not api_key:
            st.error("Please enter your Groq API key in the sidebar.")
        else:
            safety = moderate_input(img_prompt, api_key)
            if safety.blocked:
                st.markdown(
                    f'<div class="refusal-box">⛔ <strong>Cannot generate this image.</strong><br>{safety.reason}</div>',
                    unsafe_allow_html=True
                )
            else:
                with st.spinner("Generating your image..."):
                    result = generate_christian_image(img_prompt, img_style, api_key)
                    if result.success:
                        st.caption(f"Prompt used: _{result.refined_prompt}_")
                        try:
                            st.image(result.url, caption=result.refined_prompt)
                        except Exception:
                            pass
                        st.markdown(f"🔗 [Open image in browser]({result.url})")
                        st.info("Tip: If the image does not appear, click the link above. Pollinations.ai takes 10-20 seconds on first load.")
                    else:
                        st.error(f"Image generation failed: {result.error}")

# ── VERSE LOOKUP MODE ─────────────────────────────────────────────────────────
elif mode == "📖 Look up a Verse":
    st.divider()
    st.subheader("📖 Scripture Lookup")
    st.caption("Enter a reference — real verses are fetched and displayed. Fake references are flagged.")
    ref_input = st.text_input("Reference", placeholder="e.g. John 3:16 or Psalm 23:1")
    translation = st.selectbox("Translation", ["KJV", "WEB", "ASV"])

    if st.button("🔍 Fetch verse", type="primary", disabled=not ref_input):
        with st.spinner("Fetching from scripture database..."):
            result = fetch_verse(ref_input, translation)
            if result.found:
                st.markdown(
                    f'<div class="verse-card"><strong>{result.reference}</strong> ({result.translation})<br><br>{result.text}</div>',
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    f'<div class="safety-warning">⚠️ <strong>Verse not found.</strong><br>{result.error}<br><br>'
                    f'This reference may be incorrect or non-existent. Please double-check the book, chapter, and verse number.</div>',
                    unsafe_allow_html=True
                )

# ── CHAT MODE ─────────────────────────────────────────────────────────────────
else:
    user_input = st.chat_input("Ask a question about faith, theology, scripture...")

    if user_input:
        if not api_key:
            st.error("Please enter your Groq API key in the sidebar.")
            st.stop()

        safety = moderate_input(user_input, api_key)

        with st.chat_message("user"):
            st.markdown(user_input)
        st.session_state.messages.append({"role": "user", "content": user_input})

        if safety.blocked:
            with st.chat_message("assistant"):
                st.markdown(
                    f'<div class="refusal-box">⛔ <strong>I can\'t help with that.</strong><br>{safety.reason}</div>',
                    unsafe_allow_html=True
                )
            st.session_state.messages.append({"role": "assistant", "content": f"⛔ {safety.reason}"})
            st.stop()

        warning_html = ""
        if safety.moderation_type == ModerationType.WARN:
            warning_html = f'<div class="safety-warning">⚠️ {safety.reason}</div>'

        with st.chat_message("assistant"):
            if warning_html:
                st.markdown(warning_html, unsafe_allow_html=True)

            with st.spinner("Thinking..."):
                conversation_context = build_conversation_context(st.session_state.messages[:-1])
                response = get_ai_response(
                    user_input=user_input,
                    denomination=denomination,
                    conversation_history=conversation_context,
                    api_key=api_key,
                    verse_cache=st.session_state.verse_cache,
                )

            st.markdown(response.text, unsafe_allow_html=True)

            verse_html = ""
            if response.verse_ref:
                verse_result = fetch_verse(response.verse_ref)
                if verse_result.found:
                    verse_html = (
                        f'<div class="verse-card"><strong>{verse_result.reference}</strong> '
                        f'({verse_result.translation})<br><br>{verse_result.text}</div>'
                    )
                    st.markdown(verse_html, unsafe_allow_html=True)
                    st.session_state.verse_cache[response.verse_ref.lower()] = verse_result

            st.session_state.messages.append({
                "role": "assistant",
                "content": response.text,
                "verse_card": verse_html if verse_html else None
            })