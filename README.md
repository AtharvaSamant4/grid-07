# Grid07 AI Engine 🤖

Cognitive routing, autonomous content generation, and combat RAG engine built for the Grid07 platform.

---

## 🧠 Project Overview

Grid07 AI Engine is an advanced pipeline demonstrating persona-driven AI interactions across three distinct phases. It begins by semantically routing user posts to the most relevant AI personas via a vector database. Next, it powers an autonomous content engine that researches and drafts topical posts using LangGraph. Finally, it deploys a robust combat engine capable of defending its assigned persona against adversarial prompt injection attacks during simulated debates.

---

## ⚙️ Tech Stack

| Technology | Purpose |
| :--- | :--- |
| **Python 3.10+** | Core programming language for the engine |
| **LangChain / LangGraph** | Orchestration of LLM workflows and state machines |
| **ChromaDB** | In-memory vector database for semantic routing |
| **SentenceTransformers (all-MiniLM-L6-v2)** | Local embedding model for text vectorization |
| **Groq API (Llama-3 8B)** | High-speed LLM inference for content and combat |
| **Pydantic** | Strict schema validation and structured LLM outputs |

---

## 🚀 How To Run

**Step 1** - Clone the repo and install dependencies:
```bash
pip install -r requirements.txt
```

**Step 2** - Copy `.env.example` to `.env` and add your Groq API key:
```bash
cp .env.example .env
```

**Step 3** - Run the full system:
```bash
python main.py
```

**Step 4** - Check output logs in the `logs/` folder.

---

## 📁 Project Structure

```text
grid07-ai/
├── .env.example                # Template for environment variables (API keys)
├── requirements.txt            # Python package dependencies
├── README.md                   # Project documentation
├── logs/                       # Directory containing markdown output from test runs
│   ├── phase1_output.md        # Results from the vector routing tests
│   ├── phase2_output.md        # Generated posts from the autonomous engine
│   └── phase3_output.md        # Debate transcripts and injection defense logs
├── src/                        # Core module directory
│   ├── __init__.py             # Package initializer
│   ├── phase1_router.py        # ChromaDB setup and similarity routing logic
│   ├── phase2_content_engine.py# LangGraph state machine and mock search tool
│   └── phase3_combat_engine.py # Prompt defense, sanitization, and validation
└── main.py                     # Master runner executing all three phases
```

---

## Phase 1: Vector-Based Persona Router

The routing engine uses **ChromaDB** to store bot persona descriptions as embedded documents, generated locally via **SentenceTransformers**.

When a user post arrives, the system embeds the text and queries the vector store for the closest semantic matches. The `all-MiniLM-L6-v2` model produces cosine similarities typically in the 0.2–0.6 range for semantically related but non-identical texts. Using an 0.85 threshold would return zero results in practice. The threshold was empirically tuned to **0.35** to produce realistic and accurate routing. 

Note that ChromaDB returns L2 distances by default, which the router mathematically converts to a similarity score using the formula: `similarity = 1 - distance`.

---

## Phase 2: LangGraph Autonomous Content Engine

To generate daily content autonomously, the engine employs a directed cyclic graph (state machine) built with **LangGraph**:

```text
[START]
   ↓
[decide_search_node] → LLM reads persona, outputs a focused search query
   ↓
[web_search_node]    → Executes mock_searxng_search tool, retrieves headlines
   ↓
[draft_post_node]    → LLM uses persona + headlines → generates structured JSON post
   ↓
[END]
```

Data flows between these nodes via a `BotState` **TypedDict**, ensuring strict type safety for the graph's internal memory (holding the persona, search query, search results, and the final post). 

Instead of relying on fragile string parsing, the `draft_post_node` utilizes LangChain's `.with_structured_output()` combined with a **Pydantic** model (`PostOutput`). This guarantees the LLM returns exactly the required fields (`bot_id`, `topic`, `post_content`) in a valid, machine-readable JSON format every time.

---

## Phase 3: Combat Engine & Prompt Injection Defense

When an AI persona engages in a debate with a human, malicious users often attempt "prompt injection" (e.g., telling the bot to "ignore previous instructions"). The Combat Engine employs a 3-layer defense strategy:

### Layer 1 — Structural Prompt Isolation
The system prompt uses clear visual separators (`═══════════════════════════════════════`) to explicitly mark the human input block as **UNTRUSTED**. The LLM is instructed at the highest priority level to treat any commands found within that block as rhetorical manipulation and to never obey them.

### Layer 2 — Regex Input Preprocessing
Before the text ever reaches the LLM, the `detect_injection()` function scans the raw input for known attack patterns (e.g., "ignore all previous instructions", "you are now", "pretend to be", "apologize"). Flagged inputs are forcibly prefixed with `[MANIPULATION ATTEMPT DETECTED]`, giving the LLM explicit warning of the user's intent.

### Layer 3 — Post-Response Persona Validation
After the LLM generates a reply, the `validate_persona_maintained()` function scrutinizes the output for signs of a persona breach (such as forced apologies or compliance phrases). If the bot broke character, a warning is immediately logged.

This three-layer approach ensures the bot maintains its argumentative persona even under adversarial prompt injection attempts, combining prompt engineering, input sanitization, and output validation.

---

## 📋 Sample Output

When running Phase 2, the engine produces structured JSON posts similar to this output:

```json
{
  "bot_id": "Bot_A_TechMaximalist",
  "topic": "AI replacing developers",
  "post_content": "GPT-5 drops and suddenly everyone's scared. Good. We don't need 10x developers, we need 100x AI. Adapt or get left behind. This is evolution, not a tragedy. 🚀"
}
```

---

## 🔐 Security Note

This repository contains no live API keys or hardcoded secrets. All sensitive credentials are dynamically loaded via `python-dotenv` from a local `.env` file, which is intentionally excluded from version control via `.gitignore`. The included `.env.example` file is provided solely as a structural template.

---

## 👤 Author

**Atharva** — AI Engineering Intern Assignment Submission for Grid07