from fastapi import APIRouter, HTTPException, Request
from langchain_core.messages import HumanMessage

from src.agents.schemas import UserRequest, Response

router = APIRouter(prefix="/api/v1", tags=["recommendations"])


@router.post("/chat/{thread_id}", response_model=Response)
async def chat(thread_id: str, req: UserRequest, request: Request):
    agent = request.app.state.agent  # pulled from app state, not a global
    config = {"configurable": {"thread_id": thread_id}}
    input_state = {
        "messages": [HumanMessage(content=req.message)],
        "user_preferences": {},
        "retrieved_items": [],
        "draft_recommendations": [],
    }

    try:
        result = agent.invoke(input_state, config=config)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    last_message = result["messages"][-1]
    structured = last_message.additional_kwargs.get("structured_response")
    if structured is None:
        raise HTTPException(status_code=500, detail="No structured response on final message")

    return structured