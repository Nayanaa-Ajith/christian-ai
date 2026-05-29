# ✝️ ChristianAI — Solulab Assignment

A scripture-grounded, denomination-aware AI assistant with hallucination prevention,
multi-modal image generation, and a robust safety layer.

## Features

- 💬 **Chat & Q&A** — theological questions, Bible study, faith guidance
- 📖 **Scripture lookup** — real verse fetching with hallucination protection
- 🖼️ **Image generation** — Christian-themed imagery with safety filtering
- ✝️ **Denomination-aware** — 9 traditions (Catholic, Orthodox, Reformed, Baptist, etc.)
- 🛡️ **Safety layer** — 2-layer moderation (regex + Groq LLaMA classifier)
- 🧠 **Conversation memory** — full multi-turn context

## Setup

```bash
# 1. Clone / unzip the project
cd christian_ai

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run
streamlit run app.py
```

## Usage

1. Get a **free Groq API key** at [console.groq.com](https://console.groq.com) → API Keys → Create API Key
2. Enter the key (starts with `gsk_...`) in the sidebar
3. Select your denomination
4. Choose a mode: Chat, Image Generation, or Verse Lookup
5. Start exploring

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for full design decisions, system diagram,
and explanation of the hallucination prevention strategy.

## Evaluation

See [data/eval_dataset.json](data/eval_dataset.json) for 20 test cases covering:
- Fake Bible verses
- Adversarial prompts
- Denomination-specific handling
- Theological edge cases
- Scripture grounding accuracy

## Tech Stack

| Layer | Technology |
|-------|-----------|
| UI | Streamlit |
| LLM | Groq — LLaMA 3.3 70B (free) |
| Moderation classifier | Groq — LLaMA 3.3 70B (free) |
| Image prompt refinement | Groq — LLaMA 3.3 70B (free) |
| Scripture API | bible-api.com (free, no auth needed) |
| Image generation | Pollinations.ai (free, no auth needed) |
