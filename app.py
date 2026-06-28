from langchain.agents import create_agent
from langchain_tavily import TavilySearch
import json
from langchain.tools import tool
import requests
from langchain_nvidia_ai_endpoints import ChatNVIDIA 
import os
from dotenv import load_dotenv
from langgraph.checkpoint.memory import InMemorySaver
checkpointer = InMemorySaver()
load_dotenv()
config = {"configurable": {"thread_id": "1"}}
model = ChatNVIDIA(
  model="openai/gpt-oss-120b",
  api_key=os.getenv("NVIDIA_API_KEY"),
  temperature=1,
  top_p=0.95,
  max_completion_tokens=8192,
)


@tool
def skill_demand_tool(query: str) -> str:
    """Search the web to find industry demand and trends for a given skill."""
    searcher = TavilySearch(
        max_results=5,
        search_depth="advanced",
        tavily_api_key=os.getenv("TAVILY_API_KEY"),
    )
    result = searcher.invoke(query)
    return str(result) if result else "No results found."



@tool
def search_jobs(skill: str, location: str) -> str:
    """Search for jobs requiring a specific skill using JSearch API from RapidAPI."""
    print(f"\nCalling search_jobs tool")
    print(f"Searching jobs for: {skill} in {location}")

    rapidapi_key = os.getenv('RAPIDAPI_KEY')

    url = "https://jsearch.p.rapidapi.com/search"
    headers = {
        "x-rapidapi-key": rapidapi_key,
        "x-rapidapi-host": "jsearch.p.rapidapi.com"
    }
    querystring = {
        "query": f"{skill} in {location}",
        "page": "1",
        "country": "in",
        "employment_types": "INTERN,FULLTIME",
        "job_requirements": "no_experience,under_3_years_experience"
    }

    response = requests.get(url, headers=headers, params=querystring)
    data = response.json()

    jobs = data.get("data", [])
    print(f"Found {len(jobs)} jobs\n")

    result = []
    for job in jobs:
        result.append({
            "title": job.get("job_title"),
            "company": job.get("employer_name"),
            "location": job.get("job_city"),
            "apply_link": job.get("job_apply_link")
        })
    return json.dumps(result) if result else "No job listings found."


system_prompt = """You are a helpful assistant that analyzes the demand for a skill in the industry and finds relevant job openings."""

agent = create_agent(
    model=model,
    tools=[skill_demand_tool, search_jobs],
    system_prompt=system_prompt,
    checkpointer=checkpointer
)

import gradio as gr


def skill_agent(query):
    response = agent.invoke({
            "messages": [{"role": "user", "content": query}]},
            config=config
        )
    return response["messages"][-1].content


demo = gr.Interface(
    fn=skill_agent,
    inputs=gr.Textbox(lines=4, placeholder="Ask about a skill...", label="Your Query"),
    outputs=gr.Textbox(lines=15, label="Agent Response"),
    title="Skill Map Agent",
    description="Ask about industry demand for any skill and find related job openings in India."
)

demo.launch(debug=True)