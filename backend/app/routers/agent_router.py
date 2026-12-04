import uuid
from typing import Literal

from fastapi import APIRouter, HTTPException
from langchain_core.messages import HumanMessage
from pydantic import BaseModel

from app.agent.graph import agent_graph

agent_router = APIRouter(prefix="/agent", tags=["AI Agent"])


class ChatRequest(BaseModel):
    message: str
    user_id: str | None = "guest"
    role: Literal["customer", "admin"] = "customer"
    thread_id: str | None = None


class ChatResponse(BaseModel):
    reply: str
    role: str
    thread_id: str


@agent_router.post("/chat", response_model=ChatResponse)
async def chat_with_agent(request: ChatRequest):
    try:
        thread_id = request.thread_id or str(uuid.uuid4())
        config = {
            "configurable": {
                "user_id": request.user_id,
                "role": request.role,
                "thread_id": thread_id,
            }
        }
        result = await agent_graph.ainvoke(
            {"messages": [HumanMessage(content=request.message)]},
            config=config,
        )
        reply_text = result["messages"][-1].content
        return ChatResponse(reply=reply_text, role=request.role, thread_id=thread_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {e!s}")
