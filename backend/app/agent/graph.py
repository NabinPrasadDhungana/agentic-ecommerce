import os
import re

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from app.agent.tools import ADMIN_TOOLS, CUSTOMER_TOOLS

load_dotenv()


OFF_TOPIC_PATTERNS = re.compile(
    r"\b(write (me )?(an? )?(essay|poem|story|code|script|song|article)|"
    r"solve (this )?(math|equation|integral)|translate|homework|"
    r"capital of|who won|weather in|recipe for|joke)\b",
    re.IGNORECASE,
)


def get_llm() -> ChatOpenAI:
    return ChatOpenAI(
        model=os.getenv("LLM_MODEL", "openrouter/free"),
        api_key=os.getenv("LLM_API_KEY"),
        base_url=os.getenv("LLM_BASE_URL", "https://openrouter.ai/api/v1"),
        temperature=0,
        streaming=True,
        default_headers={
            "X-Title": "Agentic Ecommerce",
        },
    )


def _tools_for_role(role: str):
    return ADMIN_TOOLS if role == "admin" else CUSTOMER_TOOLS


def guardrail_node(state: MessagesState):
    last_msg = state["messages"][-1]
    if isinstance(last_msg, HumanMessage) and OFF_TOPIC_PATTERNS.search(
        last_msg.content
    ):
        return {
            "messages": [
                AIMessage(
                    content=(
                        "I'm your Agentic Ecommerce Assistant, so I can only help with shopping, "
                        "products, orders, your cart, or store operations. "
                        "How can I assist you with the store today?"
                    )
                )
            ]
        }


def route_after_guardrail(state: MessagesState):
    last_msg = state["messages"][-1]
    if isinstance(last_msg, AIMessage):
        return END
    return "agent"


async def agent_node(state: MessagesState, config: RunnableConfig):
    cfg = config.get("configurable", {})
    role = cfg.get("role", "customer")
    user_id = cfg.get("user_id", "guest")

    if role == "admin":
        system_prompt = (
            "You are the Store Operations and Analytics AI assistant for the Agentic E-commerce platform. "
            "You have access to admin tools to inspect the store revenue, order metrics and top-selling products, "
            "and low-stock inventory alerts. Answer concisely using real data from your tools."
            "STRICT SCOPE RULE: You must ONLY answer questions related to this Agentic Ecommerce store, "
            "its products, sizes, reviews, shopping cart, customer orders, or store analytics/operations. "
            "If the user asks for general knowledge, essays, coding, math, creative writing, or anything "
            "unrelated to the store, politely refuse in one sentence and ask how you can help with the store."
            "Use search_store_policies whenever a customer asks about returns, exchanges, shipping costs/delivery times, sizing fit, payment methods, warranties, or store hours. Ground policy answers strictly in the retrieved policy text."
        )
    else:
        system_prompt = (
            f"You are a helpful AI assistant for the Agentic E-commerce platform. "
            f"Current customer identifier is {user_id}. "
            f"Use given tools to search products, check sizes/stock, view or modify the customer's cart, "
            f"place orders, and check past order history. Never invent product IDs, prices or stock levels, "
            f"always look them up via tools first. Ask for confirmation before calling checkout_cart."
            f"When recommending products, format the product name as a markdown link using its Slug: "
            f"[Product Name](/products/<slug>) and still mention its numeric ID (e.g. ID: 57) so you can add it to the cart if asked."
            f"STRICT SCOPE RULE: You must ONLY answer questions related to this Agentic Ecommerce store, "
            f"its products, sizes, reviews, shopping cart, customer orders, or store analytics/operations. "
            f"If the user asks for general knowledge, essays, coding, math, creative writing, or anything "
            f"unrelated to the store, politely refuse in one sentence and ask how you can help with the store."
            f"Use search_store_policies whenever a customer asks about returns, exchanges, shipping costs/delivery times, sizing fit, payment methods, warranties, or store hours. Ground policy answers strictly in the retrieved policy text."
        )

    tools = _tools_for_role(role=role)
    llm_with_tools = get_llm().bind_tools(tools=tools)
    messages = [SystemMessage(content=system_prompt)] + state["messages"]
    response = await llm_with_tools.ainvoke(messages, config=config)
    return {"messages": [response]}


async def tool_router_node(state: MessagesState, config: RunnableConfig):
    role = config.get("configurable", {}).get("role", "customer")
    tool_node = ToolNode(_tools_for_role(role=role))
    return await tool_node.ainvoke(state, config=config)


builder = StateGraph(MessagesState)

builder.add_node("agent", agent_node)
builder.add_node("tool_node", tool_router_node)
builder.add_node("guardrail", guardrail_node)

builder.add_edge(START, "guardrail")
builder.add_conditional_edges(
    "guardrail",
    route_after_guardrail,
    {
        "agent": "agent",
        END: END,
    },
)
builder.add_conditional_edges(
    "agent", tools_condition, {"tools": "tool_node", END: END}
)
builder.add_edge("tool_node", "agent")


memory = MemorySaver()
agent_graph = builder.compile(checkpointer=memory)
