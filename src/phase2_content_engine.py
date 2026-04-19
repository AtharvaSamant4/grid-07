import os
import json
from typing import Optional, TypedDict
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, END

# 1. Load GROQ_API_KEY from .env using python-dotenv and initialize
load_dotenv()

# Initialize the Groq LLM
llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0.8)

# 2. Define a Pydantic model called PostOutput
class PostOutput(BaseModel):
    """Schema for the generated post output."""
    bot_id: str = Field(description="The ID of the bot creating this post")
    topic: str = Field(description="The main topic of the post in 3-5 words")
    post_content: str = Field(description="A tweet-style post, max 280 characters, opinionated and aggressive in the bot's voice")

# 3. Define a TypedDict called BotState
class BotState(TypedDict):
    """Represents the state of the graph during execution."""
    bot_id: str
    persona: str
    search_query: Optional[str]
    search_results: Optional[str]
    final_post: Optional[dict]

# 4. Write a LangChain @tool called mock_searxng_search
@tool
def mock_searxng_search(query: str) -> str:
    """Mock search engine that returns hardcoded headlines based on keywords."""
    query_lower = query.lower()
    
    if any(kw in query_lower for kw in ["crypto", "bitcoin"]):
        return "Bitcoin hits new ATH amid ETF approvals. Ethereum L2s see record TVL."
    elif any(kw in query_lower for kw in ["ai", "llm", "openai"]):
        return "OpenAI releases GPT-5. Junior dev jobs drop 30% YoY. Anthropic raises $4B."
    elif any(kw in query_lower for kw in ["market", "stock", "fed", "rate"]):
        return "Fed holds rates. S&P 500 up 2.1%. Tech leads on AI optimism."
    elif any(kw in query_lower for kw in ["ev", "tesla", "electric"]):
        return "Tesla record deliveries. EV adoption hits 18% of new car sales in EU."
    else:
        return "Global markets react to geopolitical tensions. Tech stocks volatile."

# 5. Write 3 LangGraph node functions
def decide_search_node(state: BotState) -> dict:
    """Node 1: Decide what to search for based on persona."""
    persona = state["persona"]
    
    # Prompt the LLM to generate a search query
    messages = [
        {"role": "system", "content": f"You are {persona}. What topic do you want to post about today? Output ONLY a short search query (5 words max), nothing else. Do not use quotes, explanations, or introductory text."}
    ]
    
    response = llm.invoke(messages)
    query_string = response.content.strip().strip('"').strip("'")
    
    return {"search_query": query_string}

def web_search_node(state: BotState) -> dict:
    """Node 2: Perform web search using the mock tool."""
    query = state.get("search_query", "")
    
    # Call the mock search tool
    result = mock_searxng_search.invoke({"query": query})
    
    return {"search_results": result}

def draft_post_node(state: BotState) -> dict:
    """Node 3: Draft the final post based on search results."""
    persona = state["persona"]
    search_results = state.get("search_results", "")
    bot_id = state["bot_id"]
    
    # Bind the LLM to output the structured Pydantic model
    structured_llm = llm.with_structured_output(PostOutput)
    
    # Prompt the LLM to write the post
    prompt = f"You are {persona}. Based on this news: {search_results} — write a post. Be sure your bot_id is {bot_id}."
    
    # Invoke the structured LLM
    result = structured_llm.invoke([{"role": "user", "content": prompt}])
    
    return {"final_post": result.model_dump()}

# 6. Write a function build_content_engine
def build_content_engine(bot_id: str, persona: str) -> dict:
    """
    Builds, compiles, and invokes the LangGraph state machine.
    
    Args:
        bot_id: The ID of the bot.
        persona: The persona description of the bot.
        
    Returns:
        dict: The final state of the graph.
    """
    # Build a StateGraph
    workflow = StateGraph(BotState)
    
    # Add nodes
    workflow.add_node("decide_search", decide_search_node)
    workflow.add_node("web_search", web_search_node)
    workflow.add_node("draft_post", draft_post_node)
    
    # Set entry point
    workflow.set_entry_point("decide_search")
    
    # Add edges
    workflow.add_edge("decide_search", "web_search")
    workflow.add_edge("web_search", "draft_post")
    workflow.add_edge("draft_post", END)
    
    # Compile the graph
    app = workflow.compile()
    
    # Initialize state
    initial_state = {
        "bot_id": bot_id,
        "persona": persona,
        "search_query": None,
        "search_results": None,
        "final_post": None
    }
    
    # Invoke graph
    final_state = app.invoke(initial_state)
    
    return final_state

if __name__ == "__main__":
    # 7. Main block to test the engine
    test_bot_id = "Bot_A_TechMaximalist"
    test_persona = "I believe AI and crypto will solve all human problems. I am highly optimistic about technology, Elon Musk, and space exploration. I dismiss regulatory concerns."
    
    print(f"Running Content Engine for: {test_bot_id}...\n")
    
    final_state = build_content_engine(bot_id=test_bot_id, persona=test_persona)
    
    if final_state.get("final_post"):
        print("Final Post Output:")
        print(json.dumps(final_state["final_post"], indent=4))
    else:
        print("Failed to generate a final post.")
