import os

from agent.tools import ADMIN_TOOLS, CUSTOMER_TOOLS
from dotenv import load_dotenv
from langchain_core.messages import SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph

load_dotenv()


def get_llm() -> ChatOpenAI:
    return ChatOpenAI(
        model=os.getenv("LLM_MODEL", "openrouter/free"),
        api_key=os.getenv("LLM_API_KEY"),
        base_url=os.getenv("LLM_BASE_URL", "https://openrouter.ai/api/v1"),
        default_headers={
            "X-Title": "Agentic Ecommerce",
        },
    )


def _tools_for_role(role: str):
    return ADMIN_TOOLS if role == "admin" else CUSTOMER_TOOLS


async def agent_node(state: MessagesState, config: RunnableConfig):
    cfg = config.get("configurable", {})
    role = cfg.get("role", "customer")
    user_id = cfg.get("user_id", "guest")

    if role == "admin":
        system_prompt = (
            "You are the Store Operations and Analytics AI assistant for the Agentic E-commerce platform. "
            "You have access to admin tools to inspect the store revenue, order metrics and top-selling products, "
            "and low-stock inventory alerts. Answer concisely using real data from your tools."
        )
    else:
        system_prompt = (
            f"You are a helpful AI assistant for the Agentic E-commerce platform. "
            f"Current customer identifier is {user_id}. "
            f"Use given tools to search products, check sizes/stock, view or modify the customer's cart, "
            f"place orders, and check past order history. Never invent product IDs, prices or stock levels, "
            f"always look them up via tools first. Ask for confirmation before calling checkout_cart."
        )

    tools = _tools_for_role(role=role)
    llm_with_tools = get_llm().bind_tools(tools=tools)
    messages = [SystemMessage(content=system_prompt)] + state["messages"]
    response = await llm_with_tools.ainvoke(messages, config=config)
    return {"messages": [response]}


async def assistant_node(state: MessagesState, config: RunnableConfig):
    role = config.get("configurable", {}).get("role", "customer")
    user_id = config.get("configurable", {}).get("user_id", "guest")

    system_prompt = (
        f"You are an intelligent AI assistant(name=eAgent) for NPD's Agentic e-commerce store. "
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
