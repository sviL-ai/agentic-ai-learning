import os
import sys
import time

from dotenv import load_dotenv

load_dotenv()

from langgraph.checkpoint.postgres import PostgresSaver
from coordinator import build_coordinator

DB_URI = os.environ["DATABASE_URL"]
thread_id = sys.argv[1] if len(sys.argv) > 1 else "p6-restart-test"
config = {"configurable": {"thread_id": thread_id}}

with PostgresSaver.from_conn_string(DB_URI) as checkpointer:
    agent = build_coordinator(checkpointer)

    print("checkpoints stored for this thread:", len(list(checkpointer.list(config))))
    brief = agent.get_state(config).values.get("brief")
    print("brief in stored state:", (brief or "")[:150], "...")

    start = time.time()
    out = agent.invoke(
        {"messages": [{"role": "user", "content":
            "Which company did we just brief, and what was the outreach hook?"}]},
        config,
    )
    print(f"[{time.time() - start:.0f}s]", out["messages"][-1].content)