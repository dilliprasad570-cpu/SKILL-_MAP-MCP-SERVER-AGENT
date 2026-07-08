# 🗺️ Skill Map Agent with MCP Server

An AI agent that tells you **how in-demand a skill is** and finds you **real job openings** — all through a simple web interface.

> **🔌 Built with MCP (Model Context Protocol)**
> This project uses an **MCP server** to connect AI tools over the network — no local tool code needed. The agent discovers and calls remote tools (like Tavily web search) automatically via a Composio-hosted MCP endpoint, just like plugging a USB device into your computer.

---

## What It Does

You ask a question like:

> *"What's the demand for Generative AI and show me jobs in India?"*

The agent searches the web for trends, fetches live job listings, and gives you one clean answer.

---

## Architecture

```
 YOU (browser)
  │
  ▼
┌──────────────┐
│  Gradio UI   │  ← web page with a text box
└──────┬───────┘
       │
       ▼
┌──────────────────────────────────────────────┐
│            LangChain Agent (LLM)             │
│                                              │
│  Reads your question, decides which tools    │
│  to call, then combines the results.         │
└──────┬──────────────────────────┬────────────┘
       │                          │
       ▼                          ▼
┌──────────────────┐   ┌───────────────────────┐
│  MCP Tool        │   │  Local Tool           │
│  (Tavily Search) │   │  (search_jobs)        │
│                  │   │                       │
│  Runs on a       │   │  Runs right here in   │
│  REMOTE server   │   │  your Python code     │
│  via Composio    │   │  via RapidAPI         │
└──────────────────┘   └───────────────────────┘
```

---

## 🔌 What is MCP? (The Simple Version)

**MCP = Model Context Protocol**

Think of it like a **USB port for AI tools**.

- A **USB port** lets you plug in any device (keyboard, mouse, webcam) without writing a driver.
- **MCP** lets you plug in any tool (web search, GitHub, Slack) without writing Python code for it.

### Without MCP (the old way)

```
You want Tavily search? → Write Python wrapper → Handle auth → Parse results
You want GitHub?        → Write another wrapper → Handle auth → Parse results
You want Slack?         → Write yet another one → Handle auth → Parse results
```

### With MCP (the new way)

```
You want Tavily search? → Connect to a URL → Done. Agent uses it automatically.
You want GitHub?        → Connect to a URL → Done.
You want Slack?         → Connect to a URL → Done.
```

Someone else has already built and hosted the tool. You just **connect**.

---

## 🔌 MCP in This Project — 3 Simple Steps

The MCP code in `app.py` does exactly 3 things. Here they are:

### Step 1: CREATE the server

```python
composio = Composio(api_key=composio_key)

server = composio.mcp.create(
    name="my-tavily-server",
    toolkits=[{
        "toolkit": "tavily",
        "auth_config": "ac_dxSMs_lC_rCG"
    }]
)
```

> **What's happening:** You tell Composio — *"Make me a server that has the Tavily web search tool on it."* Composio creates it in the cloud.

### Step 2: CONNECT to it

```python
instance = composio.mcp.generate(user_id="...", mcp_config_id=server.id)

client = MultiServerMCPClient({
    "tavily": {
        "transport": "http",
        "url": instance["url"],
        "headers": {"x-api-key": composio_key}
    }
})
```

> **What's happening:** Composio gives you a unique URL for that server. You point `MultiServerMCPClient` at that URL — this is LangChain's bridge to any MCP server.

### Step 3: FETCH the tools

```python
mcp_tools = await client.get_tools()
all_tools = mcp_tools + [search_jobs]  # combine remote + local tools
```

> **What's happening:** Your app asks the server — *"What tools do you have?"* The server sends back tool names, descriptions, and input formats. LangChain wraps them as Tool objects. The agent now uses MCP tools **exactly like** local `@tool` functions — it can't tell the difference.

### That's it. Three steps: CREATE → CONNECT → FETCH.

```
Your App ──HTTP──▶ Composio MCP Server ──API──▶ Tavily
                   (hosts the tool)              (does the search)
```

---

## Tech Stack

| What | Technology | Why |
|------|-----------|-----|
| Brain | NVIDIA NIM (120B model) | Decides which tools to call |
| Agent | LangChain `create_agent` | Runs the tool-calling loop |
| Memory | LangGraph `InMemorySaver` | Remembers earlier messages |
| Web Search | Tavily (via MCP + Composio) | Searches the web for skill demand |
| Job Search | JSearch API (RapidAPI) | Finds live job listings |
| UI | Gradio | Simple browser interface |

---

## Setup

### 1. Clone & install

```bash
git clone https://github.com/your-username/skill-map-agent.git
cd skill-map-agent
python -m venv .venv
.venv\Scripts\activate         # Windows
pip install langchain langchain-nvidia-ai-endpoints langgraph gradio requests python-dotenv composio langchain-mcp-adapters
```

### 2. Create `.env`

```env
NVIDIA_API_KEY=your_key_here
RAPIDAPI_KEY=your_key_here
COMPOSIO_API_KEY=your_key_here
```

| Key | Get it from |
|-----|------------|
| `NVIDIA_API_KEY` | [build.nvidia.com](https://build.nvidia.com) |
| `RAPIDAPI_KEY` | [rapidapi.com → JSearch](https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch) |
| `COMPOSIO_API_KEY` | [composio.dev](https://app.composio.dev) |

### 3. Set up Composio auth for Tavily

```bash
pip install composio-core
composio login
composio add tavily
```

Copy the `auth_config` ID from the Composio dashboard and paste it in `app.py`.

### 4. Run

```bash
python app.py
```

Open **http://127.0.0.1:7860** in your browser.

---

## Example Queries

- *What's the demand for Generative AI and show me jobs in India?*
- *How in-demand is Python for data science? Find me jobs in Bangalore.*
- *Tell me about DevOps demand and list openings in India.*

---

## Project Files

```
SKILL_MAP_AGENT/
├── app.py        ← agent + tools + MCP setup + UI (everything in one file)
├── .env          ← API keys (never commit this)
├── .gitignore
└── README.md     ← you are here
```
