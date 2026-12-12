import litellm

from app.config import settings


def call_llm(
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.1,
    timeout: int = 30,
    num_retries: int = 2,
    max_tokens: int = 600,
) -> str:
    """Call the configured LLM provider via LiteLLM and return the response text."""
    if not settings.llm_api_key:
        raise RuntimeError("LLM_API_KEY is not configured in .env")

    response = litellm.completion(
        model=settings.llm_model,
        messages=messages,
        api_key=settings.llm_api_key,
        temperature=temperature,
        timeout=timeout,
        num_retries=num_retries,
        max_tokens=max_tokens,
        drop_params=True,
    )
    content = response.choices[0].message.content
    return (content or "").strip()
