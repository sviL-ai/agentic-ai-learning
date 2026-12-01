import os
from camel.models import ModelFactory
from camel.types import ModelPlatformType
from dotenv import load_dotenv

load_dotenv()

def get_model():
    return ModelFactory.create(
        model_platform=ModelPlatformType.OPENAI_COMPATIBLE_MODEL,
        model_type="auto",
        api_key=os.environ["LLM_GATEWAY_API_KEY"],
        url=os.environ["LLM_GATEWAY_BASE_URL"],
    )