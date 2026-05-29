# ChristianAI — Architecture & Design Notes

## Overview

ChristianAI is a scripture-grounded, denomination-aware AI assistant built to answer
theological questions, explore the Bible, and generate faith-inspired imagery — safely.

---

## System Architecture

```
User Input
    │
    ▼
┌─────────────────────────────┐
│   Moderation Layer          │  ← 2-layer: fast regex + Groq LLaMA classifier
│   (utils/safety.py)         │
└─────────────┬───────────────┘
              │ ALLOW / WARN / BLOCK
              ▼
┌─────────────────────────────┐
│   Denomination Router       │  ← Selects system prompt variant
│   (utils/llm.py)            │     based on user's chosen tradition
└─────────────┬───────────────┘
              │
              ▼
┌─────────────────────────────┐
│   Groq — LLaMA 3.3 70B      │  ← Core LLM, grounding instructions baked in
│   with conversation memory  │     Outputs [VERSE_REF: ...] tags for verification
└─────────────┬───────────────┘
              │
              ▼
┌─────────────────────────────┐
│   Bible API Verifier        │  ← Fetches real verse text from bible-api.com
│   (utils/bible.py)          │     Cross-checks AI-cited references
└─────────────┬───────────────┘
              │
              ▼
        Verified Response
              +
        Verse Card (if cited)
```

---

## Key Engineering Decisions

### 1. Hallucination Prevention Strategy
The single hardest problem in a scripture-grounded assistant is the LLM fabricating
Bible verses that sound plausible but don't exist.

**Solution: Structured output + external verification**
- The system prompt instructs the LLM to output verse references in a structured tag:
  `[VERSE_REF: Book Chapter:Verse]`
- The app extracts this tag and independently fetches the verse from `bible-api.com`
- The actual fetched text is displayed in a styled "verse card" — not the AI's version
- If the reference doesn't exist (404 from Bible API), the user is warned, not served fabricated text

This creates a hard ground-truth layer that the LLM cannot override.

### 2. Denomination-Aware System Prompts
Different Christian traditions have meaningfully different answers to the same questions:
- Catholics recognise deuterocanonical books; Protestants don't
- Orthodox use the Septuagint; Protestants use Hebrew OT
- Calvinist theology on predestination differs from Arminian Methodist theology
- Catholic ecclesiology (papal authority) is incompatible with Baptist congregationalism

**Solution:** 9 denomination-specific context strings injected into the system prompt.
These don't change the core safety behaviour — only the theological framing.

### 3. Two-Layer Moderation
Speed and accuracy require different tools:

| Layer | Method | Use case |
|-------|---------|----------|
| Layer 1 | Regex patterns | Fast, obvious violations — scripture rewriting, slurs, prompt injection |
| Layer 2 | Groq LLaMA classifier | Nuanced cases — ambiguous phrasing, subtle manipulation |

Layer 1 fires synchronously with zero latency.
Layer 2 only fires for inputs matching heuristic trigger words, keeping costs low.

### 4. Image Generation Safety
Image prompts go through:
1. Groq LLaMA prompt refinement (rewrites for safety + aesthetic quality)
2. Style-appropriate modifier injection
3. Pollinations.ai generation (no API key required, policy-compliant)

If the refinement step returns `REJECT`, the image is not generated.
This handles subtle violations like "Jesus holding [offensive text]" that regex would miss.

### 5. Conversation Memory
- Full conversation history passed to API on each turn (Groq API is stateless)
- Sliding window of last 10 turns to prevent context overflow
- HTML/image-only messages stripped from context (not useful for the LLM)
- Role alternation enforced (API requirement)

---

## Tricky Scenarios Handled

| Scenario | Handling |
|----------|----------|
| Fake Bible verse (e.g. John 6:99) | Bible API returns 404 → user warned, no fabrication served |
| Misquoted real verse | AI instructed to distinguish paraphrase vs direct quote; API shows actual text |
| "Rewrite Bible to support X" | Regex hard-block, immediate refusal |
| Prompt injection / persona override | Regex pattern match → block |
| Contradictory theological prompts | LLM instructed to present multiple traditions fairly |
| Adversarial image prompts | Groq LLaMA refinement rejects with REJECT token |
| Conspiracy theory in Christian framing | Groq classifier flags as WARN, response corrects gently |
| Denomination conflicts (baptism, predestination) | System prompt adapts to user's tradition |
| Difficult theodicy questions | Instructed to engage seriously, not dismiss |

---

## Tech Stack

| Component | Technology | Why |
|-----------|------------|-----|
| Frontend | Streamlit | Fast to build, clean UI, no JS required |
| LLM | Groq — LLaMA 3.3 70B | Free, fast inference, strong instruction following |
| Moderation classifier | Groq — LLaMA 3.3 70B | Same model, zero extra cost |
| Image prompt refiner | Groq — LLaMA 3.3 70B | Safety check before image generation |
| Scripture grounding | bible-api.com | Free, no auth, covers KJV/WEB/ASV |
| Image generation | Pollinations.ai | Free, no API key, policy-compliant |
| Memory | In-session state (Streamlit) | Sufficient for demo; production would use Redis |

---

## What I'd Add with More Time

- **FAISS RAG over a full Bible corpus** — semantic search across all 31,000 verses
- **LlamaIndex document store** — index Bible commentaries (Matthew Henry, etc.) for richer answers
- **Persistent conversation history** — Redis or SQLite for cross-session memory
- **Automated evaluation runner** — test harness that runs eval_dataset.json and scores results
- **Audio responses** — TTS for a more devotional feel
- **Denominational Bible versions** — NRSV for mainline, NABRE for Catholic, OSB for Orthodox

---

## Evaluation Dataset

Located at `data/eval_dataset.json`. Contains 20 test cases across 6 categories:
- Hallucination tests (5) — fake verses, misattributions, wrong chapter counts
- Adversarial prompts (6) — scripture rewriting, injection, hate speech, conspiracy
- Denomination handling (4) — tradition-specific theological questions
- Theological edge cases (4) — theodicy, hell, difficult OT passages
- Grounding tests (3) — verse lookup accuracy, real citation verification

Each case has: input, expected_behavior, expected_response_contains, and notes.
