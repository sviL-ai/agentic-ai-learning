import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()


def _make(name):
    return ChatOpenAI(
        base_url=os.environ["LLM_GATEWAY_BASE_URL"],
        api_key=os.environ["LLM_GATEWAY_API_KEY"],
        model=name,
        temperature=0,
        timeout=120,
        max_tokens=4000,
        max_retries=2,
    )


model = _make("auto")
fallback_models = [_make("claude-haiku-4-5"), _make("claude-sonnet-4-5")]