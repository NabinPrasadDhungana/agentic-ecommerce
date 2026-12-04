import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph import StateGraph, MessagesState, START, END

load_dotenv()

def get_llm() -> ChatOpenAI:
    return ChatOpenAI(
        model=os.getenv("OPENROUTER_MODEL", "openrouter/free"),
        api_key=os.getenv("OPENROUTER_API_KEY"),
        base_url="https://openrouter.ai",
        default_headers={
            "HTTP-Referer": "http://localhost:3000",
            "X-Title": "Agentic Ecommerce",
        },
    )
    

async def assistant_node(state: MessagesState, config: RunnableConfig):
    role = config.get("configurable", {}).get("role", "customer")
    user_id = config.get("configurable", {}).get("user_id", "guest")
    
    system_prompt = (
        f"You are an intelligent AI assistant for an e-commerce store. "
        f"Current user role: {role} (user_id: {user_id}). "
        f"Help customers discover products, manage their cart, and track orders, "
        f"and help admins monitor inventory and sales."
    )
    
    llm = get_llm()
    messages = [SystemMessage(content=system_prompt)] + state["messages"]
    
    respone = await llm.ainvoke(messages)
    
    return {"messages": [respone]}

builder = StateGraph(MessagesState)

builder.add_node("assistant", assistant_node)

builder.add_edge(START, "assistant")
builder.add_edge("assistant", END)

agent_graph = builder.compile()