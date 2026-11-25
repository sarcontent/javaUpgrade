import boto3
import json
import logging
from typing import Optional
from utils.config import get_settings

logger = logging.getLogger(__name__)


def get_bedrock_client():
    settings = get_settings()
    session = boto3.Session(
        aws_access_key_id=settings.aws_access_key_id or None,
        aws_secret_access_key=settings.aws_secret_access_key or None,
        region_name=settings.aws_region,
    )
    return session.client("bedrock-runtime")


def invoke_llm(prompt: str, system_prompt: Optional[str] = None, max_tokens: int = 4096) -> str:
    settings = get_settings()
    client = get_bedrock_client()

    messages = [{"role": "user", "content": prompt}]
    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": max_tokens,
        "messages": messages,
    }
    if system_prompt:
        body["system"] = system_prompt

    try:
        response = client.invoke_model(
            modelId=settings.bedrock_model_id,
            body=json.dumps(body),
            contentType="application/json",
            accept="application/json",
        )
        result = json.loads(response["body"].read())
        return result["content"][0]["text"]
    except Exception as e:
        logger.error(f"LLM invocation failed: {e}")
        raise


def get_embeddings_client():
    return get_bedrock_client()


def get_embedding(text: str) -> list:
    settings = get_settings()
    client = get_bedrock_client()
    body = json.dumps({"inputText": text[:8000]})
    try:
        response = client.invoke_model(
            modelId=settings.bedrock_embedding_model_id,
            body=body,
            contentType="application/json",
            accept="application/json",
        )
        result = json.loads(response["body"].read())
        return result["embedding"]
    except Exception as e:
        logger.error(f"Embedding failed: {e}")
        raise
