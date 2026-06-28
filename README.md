# 🧠 Skill Map Agent

> An AI-powered agent that analyzes the **real-time industry demand** for any skill and surfaces **live job openings** — all through a clean web interface.

---

## 🎯 What It Does

You type a question like:

> *"What's the demand for Generative AI and show me related jobs in India?"*

The agent:
1. Searches the web to find current industry trends and demand signals for that skill
2. Queries a live job listings API to fetch real, filtered openings in India
3. Combines both results and delivers a comprehensive, readable answer

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    Gradio UI (Browser)                  │
│          gr.Interface — Input box + Output box          │
└────────────────────────┬────────────────────────────────┘
                         │  user query (text)
                         ▼
┌─────────────────────────────────────────────────────────┐
│                  skill_agent() function                 │
│           Wraps agent.invoke() with memory config       │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│              LangChain Agent  (create_agent)            │
│                                                         │
│  Model: NVIDIA NIM — openai/gpt-oss-120b (120B params)  │
│  Memory: InMemorySaver (LangGraph checkpointer)         │
│                                                         │
│  The agent decides WHICH tools to call and in           │
│  what order, based on the user's query.                 │
└────────────┬────────────────────────┬───────────────────┘
             │                        │
             ▼                        ▼
┌────────────────────┐    ┌───────────────────────────────┐
│  skill_demand_tool │    │         search_jobs           │
│                    │    │                               │
│  Tavily Search API │    │   JSearch API (RapidAPI)      │
│  • Web search      │    │   • Live job listings         │
│  • 5 top results   │    │   • Filtered: India           │
│  • Advanced depth  │    │   • Intern + Fulltime         │
│                    │    │   • 0–3 yrs experience        │
└────────────────────┘    └───────────────────────────────┘
             │                        │
             └──────────┬─────────────┘
                        │  tool results (strings)
                        ▼
              Agent synthesizes both results
              and returns a final text response
```

---

## 🔄 How It Works — Step by Step

| Step | What Happens |
|------|-------------|
| **1. User Input** | User types a skill-related question into the Gradio UI |
| **2. Agent Routing** | The LangChain agent reads the query and decides which tools to call |
| **3. Web Search** | `skill_demand_tool` calls the Tavily API to find industry trend articles |
| **4. Job Search** | `search_jobs` calls JSearch (RapidAPI) to fetch real job listings from India |
| **5. Synthesis** | The NVIDIA LLM combines all tool results into a coherent, readable answer |
| **6. Memory** | `InMemorySaver` stores the conversation thread so context is preserved |
| **7. Response** | The final answer is displayed in the Gradio output box |

---

## 🧩 Tech Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **LLM** | NVIDIA NIM (`openai/gpt-oss-120b`) | Reasoning, tool selection, response generation |
| **Agent Framework** | LangChain `create_agent` | Orchestrates tool calls in an agentic loop |
| **Memory** | LangGraph `InMemorySaver` | Persists conversation state across turns |
| **Web Search Tool** | Tavily Search API | Real-time web search for skill demand data |
| **Job Search Tool** | JSearch API (RapidAPI) | Live job listings filtered for India |
| **UI** | Gradio `gr.Interface` | Simple browser-based chat interface |
| **Config** | `.env` + `python-dotenv` | Secure API key management |

---

## 📁 Project Structure

```
SKILL_MAP_AGENT/
│
├── app.py          # Main file — agent, tools, and Gradio UI all in one
├── .env            # API keys (never commit this to GitHub)
└── README.md       # This file
```

---

## ⚙️ Setup & Installation

### 1. Clone the repository
```bash
git clone https://github.com/your-username/skill-map-agent.git
cd skill-map-agent
```

### 2. Install dependencies
```bash
pip install langchain langchain-tavily langchain-nvidia-ai-endpoints langgraph gradio requests python-dotenv
```

### 3. Set up API keys

Create a `.env` file in the project root:
```
NVIDIA_API_KEY=your_nvidia_nim_api_key
TAVILY_API_KEY=your_tavily_api_key
RAPIDAPI_KEY=your_rapidapi_key
```

| Key | Where to Get It |
|-----|----------------|
| `NVIDIA_API_KEY` | [build.nvidia.com](https://build.nvidia.com) |
| `TAVILY_API_KEY` | [tavily.com](https://tavily.com) |
| `RAPIDAPI_KEY` | [rapidapi.com → JSearch](https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch) |

### 4. Run the app
```bash
python app.py
```

Then open your browser at **http://127.0.0.1:7860**

---

## 💡 Example Queries

- `What's the demand for Generative AI and show me jobs in India?`
- `How in-demand is Python for data science? Find me jobs in Bangalore.`
- `Tell me about the demand for DevOps engineers and list openings in India.`
- `What skills are needed for LLM engineering and are there jobs in India?`

---

## 🔑 Key Design Decisions

### Why LangChain Agents?
Instead of hardcoding a fixed pipeline, the agent **reasons** about which tools to call. If the user only asks about demand (no jobs), it skips `search_jobs`. If they ask about multiple skills, it calls tools multiple times.

### Why Tavily for Web Search?
Tavily is purpose-built for AI agents — it returns clean, structured web results without the noise of raw HTML scraping.

### Why NVIDIA NIM?
NVIDIA NIM provides access to large open-source models (120B parameters) with fast inference, making it ideal for complex agentic reasoning tasks.

### Why InMemorySaver?
The `InMemorySaver` checkpointer (from LangGraph) gives the agent **conversation memory** — it can remember what was discussed earlier in the same session, enabling follow-up questions.

### Why Gradio `gr.Interface`?
`gr.Interface` is the simplest way to wrap a Python function into a web UI — one input, one output, zero boilerplate. Perfect for demos and portfolio projects.

---

## 🚀 Future Improvements

- [ ] Add streaming responses for real-time output
- [ ] Support multiple locations (not just India)
- [ ] Add a skill comparison feature
- [ ] Persist memory across sessions using a database
- [ ] Deploy to Hugging Face Spaces or a cloud server

---

## 👨‍💻 Author

Built as a personal project to demonstrate agentic AI, tool use, and real-time data integration using modern LLM frameworks.
