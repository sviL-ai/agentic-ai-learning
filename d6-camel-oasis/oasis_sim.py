import asyncio
import os

import oasis
from oasis import ActionType, LLMAction, ManualAction, generate_reddit_agent_graph
from common import get_model

# REPLACE with the real iLeaf post you want to seed
ILEAF_POST = "We just built a small team of AI agents that researches a company and writes a one-page competitor brief. One agent searches, one analyses, one writes, and a planner splits up the work on its own. It works, but the first run produced a brief about the wrong company, and a search tool failed silently. Would you trust an AI team to brief your leadership, or does a human always need to check?"

N_LLM_STEPS = 3
DB = "./data/reddit_simulation.db"

AVAILABLE = [
    ActionType.LIKE_POST, ActionType.DISLIKE_POST, ActionType.CREATE_POST,
    ActionType.CREATE_COMMENT, ActionType.LIKE_COMMENT, ActionType.DISLIKE_COMMENT,
    ActionType.SEARCH_POSTS, ActionType.SEARCH_USER, ActionType.TREND,
    ActionType.REFRESH, ActionType.DO_NOTHING, ActionType.FOLLOW, ActionType.MUTE,
]

async def main():
    graph = await generate_reddit_agent_graph(
        profile_path="./data/reddit/user_data_20.json",
        model=get_model(),
        available_actions=AVAILABLE,
    )
    os.makedirs("data", exist_ok=True)
    if os.path.exists(DB):
        os.remove(DB)

    env = oasis.make(
        agent_graph=graph,
        platform=oasis.DefaultPlatformType.REDDIT,
        database_path=DB,
    )
    await env.reset()

    # Step 0: agent 0 posts the iLeaf post (the only scripted action)
    await env.step({
        env.agent_graph.get_agent(0): ManualAction(
            action_type=ActionType.CREATE_POST,
            action_args={"content": ILEAF_POST},
        )
    })

    # Then let every agent decide for itself
    for i in range(N_LLM_STEPS):
        print(f"LLM step {i + 1}/{N_LLM_STEPS}")
        await env.step({agent: LLMAction() for _, agent in env.agent_graph.get_agents()})

    await env.close()
    print("Done. Database at", DB)

asyncio.run(main())