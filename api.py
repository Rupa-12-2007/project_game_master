import sqlite3
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, StrictInt, StrictStr

from ai import AIConnectionError
from backend import (
    MAX_PLAYER_MESSAGE_LENGTH,
    SessionNotFoundError,
    chat_for_api,
)


AI_UNAVAILABLE_DETAIL = "AI service is unavailable; retry shortly."


class ChatRequest(BaseModel):
    message: StrictStr = Field(
        min_length=1,
        max_length=MAX_PLAYER_MESSAGE_LENGTH,
    )
    session_id: StrictInt | None = Field(default=None, ge=1)


class ChatResponse(BaseModel):
    session_id: int
    answer: str
    tool_used: Literal["generate_adventure"] | None


app = FastAPI(title="Project Game Master API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def post_chat(request: ChatRequest) -> dict[str, int | str | None]:
    if not request.message.strip():
        raise HTTPException(
            status_code=422,
            detail="Message must not be blank.",
        )

    try:
        return chat_for_api(request.message, request.session_id)
    except SessionNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Session not found.",
        ) from None
    except AIConnectionError:
        raise HTTPException(
            status_code=503,
            detail=AI_UNAVAILABLE_DETAIL,
        ) from None
    except sqlite3.Error:
        raise HTTPException(
            status_code=500,
            detail="Internal server error.",
        ) from None
