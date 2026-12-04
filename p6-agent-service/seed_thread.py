import os
import sys
import time

from dotenv import load_dotenv

load_dotenv()

from langgraph.checkpoint.postgres import PostgresSaver
from coordinator import build_coordinator

DB_URI = os.environ["DATABASE_URL"]
thread_id = sys.argv[1] if len(sys.argv) > 1 else "p6-test-3"
company = sys.argv[2] if len(sys.argv) > 2 else "iLeaf soulution pvt ltd"
config = {"configurable": {"thread_id": thread_id}}

with PostgresSaver.from_conn_string(DB_URI) as checkpointer:
    checkpointer.setup()  # creates the checkpoint tables if they don't exist
    agent = build_coordinator(checkpointer)

    start = time.time()
    out = agent.invoke(
        {"messages": [{"role": "user", "content": f"Give me a brief on {company}"}]},
        config,
    )
    elapsed = time.time() - start

    brief = out.get("brief") or ""
    calls = [c["name"] for m in out["messages"] for c in (getattr(m, "tool_calls", None) or [])]

    print(f"thread_id: {thread_id}")
    print(f"[{elapsed:.0f}s] {out['messages'][-1].content[:200]}")
    print("'Not found' count:", brief.count("Not found"))
    print("tool calls:", calls)
    print("state sizes:", {k: len(str(v)) for k, v in out.items() if k != "messages"})
    print("Brief:", out.get("brief"))