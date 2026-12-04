import json
import os
import secrets
import time
import uuid
from pathlib import Path
from contextlib import asynccontextmanager

from dotenv import load_dotenv

load_dotenv()

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import StreamingResponse, FileResponse
from langchain_core.messages import AIMessageChunk
from langgraph.checkpoint.postgres import PostgresSaver
from pydantic import BaseModel, Field

from coordinator import build_coordinator

DB_URI = os.environ["DATABASE_URL"]
API_KEY = os.environ["API_KEY"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    # One Postgres checkpointer and one compiled agent for the whole server
    with PostgresSaver.from_conn_string(DB_URI) as checkpointer:
        checkpointer.setup()
        app.state.agent = build_coordinator(checkpointer)
        yield


def require_key(x_api_key: str = Header(default="")):
    if not secrets.compare_digest(x_api_key.encode(), API_KEY.encode()):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


api = APIRouter(dependencies=[Depends(require_key)])


class MessageIn(BaseModel):
    message: str = Field(min_length=1)


def _config(thread_id: str):
    return {"configurable": {"thread_id": thread_id}}


def _input(text: str):
    return {"messages": [{"role": "user", "content": text}]}


@api.post("/threads")
def create_thread():
    return {"thread_id": f"t-{uuid.uuid4().hex[:12]}"}


@api.post("/threads/{thread_id}/messages")
def send_message(thread_id: str, body: MessageIn, request: Request):
    agent = request.app.state.agent
    start = time.time()
    out = agent.invoke(_input(body.message), _config(thread_id))
    return {
        "thread_id": thread_id,
        "reply": out["messages"][-1].content,
        "brief": out.get("brief") or None,
        "elapsed_s": round(time.time() - start, 1),
    }


@api.post("/threads/{thread_id}/stream")
def stream_message(thread_id: str, body: MessageIn, request: Request):
    agent = request.app.state.agent
    config = _config(thread_id)

    def sse(payload: dict) -> str:
        return f"data: {json.dumps(payload)}\n\n"

    def events():
        start = time.time()
        try:
            for mode, data in agent.stream(
                _input(body.message), config, stream_mode=["messages", "updates"]
            ):
                if mode == "messages":
                    chunk, meta = data
                    ns = meta.get("langgraph_checkpoint_ns", "")
                    # only the coordinator's own tokens, not the subagents' (they run nested)
                    if (
                        isinstance(chunk, AIMessageChunk)
                        and isinstance(chunk.content, str)
                        and chunk.content
                        and "|" not in ns
                    ):
                        yield sse({"type": "token", "text": chunk.content})
                elif mode == "updates":
                    for node, upd in data.items():
                        if not isinstance(upd, dict):
                            continue
                        msgs = upd.get("messages") or []
                        if not isinstance(msgs, list):
                            msgs = [msgs]
                        if not msgs:
                            continue
                        last = msgs[-1]
                        calls = getattr(last, "tool_calls", None)
                        if calls:
                            names = ", ".join(c["name"] for c in calls)
                            yield sse({"type": "step", "text": f"calling {names}"})
                        elif getattr(last, "type", "") == "tool":
                            yield sse({"type": "step", "text": f"{last.name} finished"})
        except Exception as e:
            yield sse({"type": "error", "text": f"{type(e).__name__}: {e}"})
            return
        values = agent.get_state(config).values
        yield sse({
            "type": "done",
            "brief": values.get("brief") or None,
            "elapsed_s": round(time.time() - start, 1),
        })

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@api.get("/threads/{thread_id}/history")
def history(thread_id: str, request: Request):
    values = request.app.state.agent.get_state(_config(thread_id)).values
    if not values:
        raise HTTPException(status_code=404, detail="Thread not found")
    messages = [
        {"role": m.type, "content": m.content}
        for m in values.get("messages", [])
        if m.type in ("human", "ai") and isinstance(m.content, str) and m.content.strip()
    ]
    return {
        "thread_id": thread_id,
        "messages": messages,
        "company": values.get("company"),
        "brief": values.get("brief") or None,
    }


app = FastAPI(title="P6 agent service", lifespan=lifespan)
app.include_router(api)


@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/")
def index():
    return FileResponse(Path(__file__).parent / "static" / "index.html")