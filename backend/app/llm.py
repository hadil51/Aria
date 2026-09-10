from langchain_mistralai import ChatMistralAI

from app.config import settings


def get_llm(temperature: float = 0.0, streaming: bool = True) -> ChatMistralAI:
    return ChatMistralAI(
        model=settings.mistral_model,
        api_key=settings.mistral_api_key,
        temperature=temperature,
        streaming=streaming,
    )
