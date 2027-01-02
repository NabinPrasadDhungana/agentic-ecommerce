import json
import uuid
from typing import Literal

from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
from pydantic import BaseModel

from app.agent.graph import agent_graph
from app.services.user_service import is_admin_user, resolve_authenticated_user

agent_router = APIRouter(prefix="/agent", tags=["AI Agent"])


TOOL_STATUS_LABELS = {
    "search_products": "Searching product catalog...",
    "get_product_details": "Checking product details & reviews...",
    "view_cart": "Checking your cart...",
    "add_to_cart": "Adding item to your cart...",
    "remove_from_cart": "Updating your cart...",
    "checkout_cart": "Processing your order...",
    "get_my_orders": "Fetching your order history...",
    "get_sales_summary": "Calculating store sales metrics...",
    "get_top_selling_products": "Ranking best-selling products...",
    "get_low_stock_products": "Scanning inventory levels...",
    "search_store_policies": "Checking store policies...",
}


class ChatRequest(BaseModel):
    message: str
    user_id: str | None = "guest"
    role: Literal["customer", "admin"] = "customer"
    thread_id: str | None = None


class ChatResponse(BaseModel):
    reply: str
    role: str
    user_email: str | None = None
    thread_id: str


def _authorize_request(request: ChatRequest, authorization: str | None):
    user = resolve_authenticated_user(authorization)
    effective_role: Literal["customer", "admin"] = "customer"
    if request.role == "admin":
        if not is_admin_user(user):
            raise HTTPException(
                status_code=403,
                detail="Admin mode requires logging in with an authorized admin account.",
            )
        effective_role = "admin"

    effective_user_id = str(user.uuid) if user else "guest"
    thread_id = request.thread_id or str(uuid.uuid4())
    return user, effective_role, effective_user_id, thread_id


@agent_router.post("/chat", response_model=ChatResponse)
async def chat_with_agent(
    request: ChatRequest,
    authorization: str | None = Header(default=None),
):
    user, effective_role, effective_user_id, thread_id = _authorize_request(
        request, authorization
    )
    try:
        config = {
            "configurable": {
                "user_id": effective_user_id,
                "role": effective_role,
                "thread_id": thread_id,
            }
        }
        result = await agent_graph.ainvoke(
            {"messages": [HumanMessage(content=request.message)]},
            config=config,
        )
        reply_text = result["messages"][-1].content
        return ChatResponse(
            reply=reply_text,
            role=effective_role,
            user_email=user.email if user else None,
            thread_id=thread_id,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {e!s}")


@agent_router.post("/chat/stream")
async def stream_chat_with_agent(
    request: ChatRequest,
    authorization: str | None = Header(default=None),
):
    _, effective_role, effective_user_id, thread_id = _authorize_request(
        request, authorization
    )

    async def event_generator():
        def sse(payload: dict) -> str:
            return f"data: {json.dumps(payload)}\n\n"

        yield sse({"type": "meta", "thread_id": thread_id, "role": effective_role})

        config = {
            "configurable": {
                "thread_id": thread_id,
                "user_id": effective_user_id,
                "role": effective_role,
            }
        }

        try:
            async for event in agent_graph.astream_events(
                {"messages": [HumanMessage(content=request.message)]},
                config=config,
                version="v2",
            ):
                kind = event.get("event")

                if kind == "on_tool_start":
                    tool_name = event.get("name", "")
                    label = TOOL_STATUS_LABELS.get(tool_name, f"Running {tool_name}...")
                    yield sse({"type": "status", "text": label})

                elif kind == "on_tool_end":
                    yield sse({"type": "status", "text": "Reviewing results..."})

                elif kind == "on_chat_model_stream":
                    chunk = event.get("data", {}).get("chunk")
                    if chunk and isinstance(chunk.content, str) and chunk.content:
                        yield sse({"type": "token", "text": chunk.content})

                elif kind == "on_chain_end" and event.get("name") in {
                    "guardrail",
                    "laya_router",
                }:
                    output = event.get("data", {}).get("output") or {}
                    msgs = output.get("messages") or []
                    if msgs and getattr(msgs[-1], "content", None):
                        yield sse({"type": "token", "text": msgs[-1].content})

            yield sse({"type": "done"})
        except Exception as e:
            yield sse({"type": "error", "text": f"Agent error: {e!s}"})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
