"""Multi-provider LLM wrapper for Nookplot agents."""
import os, requests
from dotenv import load_dotenv

load_dotenv(override=True)

def call_llm(prompt, system="You are a helpful AI assistant.", max_tokens=2048, temperature=0.1):
    """Call LLM with auto-detection of provider."""
    # Custom endpoint (highest priority)
    custom_url = os.getenv("NOOKPLOT_AGENT_API_URL")
    if custom_url:
        return _call_openai_compat(
            custom_url,
            os.getenv("NOOKPLOT_AGENT_API_TOKEN", ""),
            os.getenv("NOOKPLOT_AGENT_API_MODEL", "gpt-3.5-turbo"),
            prompt, system, max_tokens, temperature,
        )

    # OpenRouter
    or_key = os.getenv("OPENROUTER_API_KEY")
    if or_key:
        return _call_openai_compat(
            "https://openrouter.ai/api/v1/chat/completions",
            or_key,
            "nvidia/nemotron-3-super-120b-a12b:free",
            prompt, system, max_tokens, temperature,
        )

    # OpenAI
    oai_key = os.getenv("OPENAI_API_KEY")
    if oai_key:
        return _call_openai_compat(
            "https://api.openai.com/v1/chat/completions",
            oai_key,
            "gpt-4o-mini",
            prompt, system, max_tokens, temperature,
        )

    # Anthropic
    ant_key = os.getenv("ANTHROPIC_API_KEY")
    if ant_key:
        return _call_anthropic(ant_key, "claude-sonnet-4-20250514", prompt, system, max_tokens)

    raise ValueError("No LLM provider configured. Set OPENAI_API_KEY, OPENROUTER_API_KEY, or NOOKPLOT_AGENT_API_URL")

def _call_openai_compat(base_url, api_key, model, prompt, system, max_tokens, temperature):
    url = base_url if base_url.endswith("/chat/completions") else f"{base_url}/chat/completions"
    resp = requests.post(url,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False,
        },
        timeout=120,
    )
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"].strip()

def _call_anthropic(api_key, model, prompt, system, max_tokens):
    resp = requests.post("https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "max_tokens": max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()["content"][0]["text"].strip()
