from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware, ModelFallbackMiddleware

from model import model, fallback_models
from prompts import COORDINATOR_PROMPT
from state import TeamState
from subagent_tools import research_company, analyze_company, write_brief


def build_coordinator(checkpointer):
    return create_agent(
        model,
        tools=[research_company, analyze_company, write_brief],
        system_prompt=COORDINATOR_PROMPT,
        state_schema=TeamState,
        checkpointer=checkpointer,
        middleware=[ModelCallLimitMiddleware(run_limit=8, exit_behavior="end"),
                    ModelFallbackMiddleware(*fallback_models)],
        name="coordinator",
    )