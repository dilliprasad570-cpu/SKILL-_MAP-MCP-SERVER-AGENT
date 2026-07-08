# ────────────────────────────────────────────────────────────
#  SKILL MAP AGENT
#  Ask about any skill → get industry demand + job listings
# ────────────────────────────────────────────────────────────

# ── Imports ────────────────────────────────────────────────
import os
import json
import asyncio

import requests
import gradio as gr
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_nvidia_ai_endpoints import ChatNVIDIA
from langgraph.checkpoint.memory import InMemorySaver
from langchain_mcp_adapters.client import MultiServerMCPClient
from composio import Composio

# ── Load API keys from .env ────────────────────────────────
load_dotenv()

# ── Memory: lets the agent remember earlier messages ───────
checkpointer = InMemorySaver()
config = {"configurable": {"thread_id": "1"}}

# ── LLM: the "brain" that reads queries and picks tools ────
model = ChatNVIDIA(
    model="openai/gpt-oss-120b",
    api_key=os.getenv("NVIDIA_API_KEY"),
    temperature=1,
    top_p=0.95,
    max_completion_tokens=8192,
)


# ────────────────────────────────────────────────────────────
#  LOCAL TOOL — written in Python, runs on YOUR machine
# ────────────────────────────────────────────────────────────

@tool
def search_jobs(skill: str, location: str) -> str:
    """Search for jobs requiring a specific skill using JSearch API."""
    print(f"\n🔍 Searching jobs for: {skill} in {location}")

    url = "https://jsearch.p.rapidapi.com/search"
    headers = {
        "x-rapidapi-key": os.getenv("RAPIDAPI_KEY"),
        "x-rapidapi-host": "jsearch.p.rapidapi.com",
    }
    params = {
        "query": f"{skill} in {location}",
        "page": "1",
        "country": "in",
        "employment_types": "INTERN,FULLTIME",
        "job_requirements": "no_experience,under_3_years_experience",
    }

    data = requests.get(url, headers=headers, params=params).json()
    jobs = data.get("data", [])
    print(f"✅ Found {len(jobs)} jobs\n")

    result = [
        {
            "title": job.get("job_title"),
            "company": job.get("employer_name"),
            "location": job.get("job_city"),
            "apply_link": job.get("job_apply_link"),
        }
        for job in jobs
    ]
    return json.dumps(result) if result else "No job listings found."


# ────────────────────────────────────────────────────────────
#  MCP TOOL — loaded from a REMOTE server (not your machine)
#
#  What is MCP?
#  ────────────
#  MCP (Model Context Protocol) is like a USB port for AI tools.
#  Instead of writing code for every tool, you just CONNECT to a
#  server that already has the tool ready. The agent discovers it
#  automatically and uses it like any local tool.
#
#  Below we do 3 things:
#    1. CREATE  → tell Composio to spin up an MCP server
#    2. CONNECT → point our LangChain client at that server
#    3. FETCH   → download the tools so the agent can use them
# ────────────────────────────────────────────────────────────

composio_key = os.getenv("COMPOSIO_API_KEY")

# ── MCP Step 1: CREATE the server ─────────────────────────
# We ask Composio (an MCP hosting platform) to create a server
# that has the "tavily" web-search toolkit installed on it.
composio = Composio(api_key=composio_key)

server = composio.mcp.create(
    name="my-tavily-server",             # a name you choose
    toolkits=[{
        "toolkit": "tavily",             # which toolkit to install
        "auth_config": "ac_dxSMs_lC_rCG" # your Tavily auth ID from Composio dashboard
    }],
)

# ── MCP Step 2: CONNECT — get a URL to talk to that server ─
# Each user gets their own unique URL so sessions stay isolated.
instance = composio.mcp.generate(
    user_id="pg-test-99fcc94c-9ce9-44d5-ad7a-75cee054d67f",
    mcp_config_id=server.id,
)

# Now we tell LangChain: "here's an MCP server, connect to it over HTTP."
# MultiServerMCPClient is the bridge between LangChain and any MCP server.
client = MultiServerMCPClient({
    "tavily": {
        "transport": "http",             # talks to the server over HTTP
        "url": instance["url"],          # the unique URL from Step 2
        "headers": {"x-api-key": composio_key},
    }
})


# ── System Prompt ──────────────────────────────────────────
system_prompt = """\
You are a Skill-to-Career Mapping assistant that helps students \
understand skill demand and find matching job opportunities.

You have access to these tools:
- search tool: Search for industry demand, salary insights, and career trends
- search_jobs: Find actual job listings requiring specific skills

Help the student by researching the skill they ask about and finding \
relevant opportunities.

Present results in a clean, readable format with clear sections and \
proper spacing. Include all job details with apply links. \
Don't use markdown format."""


# ────────────────────────────────────────────────────────────
#  BUILD THE AGENT
#  This is async because MCP tools are fetched over the network.
# ────────────────────────────────────────────────────────────

async def build_agent():
    """Fetch MCP tools, merge with local tools, and create the agent."""

    # ── MCP Step 3: FETCH tools from the remote server ─────
    # This reaches out to the Composio MCP server over HTTP,
    # asks "what tools do you have?", and gets back a list.
    # Each tool comes with a name, description, and input schema.
    # LangChain wraps them as Tool objects — identical to @tool functions.
    mcp_tools = await client.get_tools()

    # Merge remote MCP tools + local Python tools into one list.
    # The agent sees them all the same — it doesn't know which
    # ones are local and which are remote.
    all_tools = mcp_tools + [search_jobs]

    # Create the agent with the LLM, tools, prompt, and memory.
    return create_agent(
        model=model,
        tools=all_tools,
        system_prompt=system_prompt,
        checkpointer=checkpointer,
    )


# Initialise the agent once when the app starts.
agent = asyncio.run(build_agent())


# ────────────────────────────────────────────────────────────
#  GRADIO UI — the web page the user sees
# ────────────────────────────────────────────────────────────

async def handle_query(query: str) -> str:
    """Pass the user's question to the agent and return the answer."""
    response = await agent.ainvoke(
        {"messages": [{"role": "user", "content": query}]},
        config=config,
    )
    return response["messages"][-1].content


demo = gr.Interface(
    fn=handle_query,
    inputs=gr.Textbox(lines=4, placeholder="Ask about a skill…", label="Your Query"),
    outputs=gr.Textbox(lines=15, label="Agent Response"),
    title="🗺️ Skill Map Agent",
    description="Ask about industry demand for any skill and find related job openings in India.",
)

if __name__ == "__main__":
    demo.launch(debug=True)