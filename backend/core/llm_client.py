"""
LLM Client - Supports Ollama and OpenAI compatible APIs
Copied from novelcomic project and adapted for article-ai
"""
import aiohttp
import asyncio
from typing import Optional, List, Dict, Any, AsyncGenerator
from dataclasses import dataclass
from enum import Enum
import json

from config import get_settings, get_runtime_config


class LLMProvider(str, Enum):
    OLLAMA = "ollama"
    OPENAI = "openai"


@dataclass
class Message:
    role: str
    content: str


@dataclass
class LLMConfig:
    provider: LLMProvider
    base_url: str
    api_key: str
    model: str
    proxy: Optional[str] = None


def get_llm_config() -> LLMConfig:
    settings = get_settings()
    runtime_config = get_runtime_config()

    # Get from runtime config if available, otherwise use env/defaults
    llm_config = runtime_config.get("llm", {})
    return LLMConfig(
        provider=LLMProvider(llm_config.get("provider", settings.llm_provider)),
        base_url=llm_config.get("base_url", settings.llm_base_url),
        api_key=llm_config.get("api_key", settings.llm_api_key),
        model=llm_config.get("model", settings.llm_model),
        proxy=llm_config.get("proxy", settings.llm_proxy),
    )


class LLMClient:
    def __init__(self, config: Optional[LLMConfig] = None):
        self.config = config or get_llm_config()

    def _get_headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.config.api_key:
            headers["Authorization"] = f"Bearer {self.config.api_key}"
        return headers

    def _get_base_url(self) -> str:
        if self.config.provider == LLMProvider.OLLAMA:
            return f"{self.config.base_url}/api"
        else:
            return f"{self.config.base_url}/v1"

    async def test_connection(self) -> tuple[bool, str]:
        """Test if LLM connection is working"""
        try:
            timeout = aiohttp.ClientTimeout(total=30)
            connector = None
            if self.config.proxy:
                connector = aiohttp.TCPConnector(ssl=False)

            async with aiohttp.ClientSession(
                timeout=timeout, connector=connector
            ) as session:
                if self.config.provider == LLMProvider.OLLAMA:
                    # Test Ollama by listing tags
                    url = f"{self.config.base_url}/api/tags"
                    proxy = self.config.proxy if self.config.proxy else None
                    async with session.get(url, proxy=proxy) as response:
                        if response.status == 200:
                            return True, "Ollama connection successful"
                        else:
                            return False, f"Ollama returned status {response.status}"
                else:
                    # Test OpenAI by listing models
                    url = f"{self.config.base_url}/v1/models"
                    headers = self._get_headers()
                    proxy = self.config.proxy if self.config.proxy else None
                    async with session.get(url, headers=headers, proxy=proxy) as response:
                        if response.status == 200:
                            return True, "OpenAI API connection successful"
                        else:
                            text = await response.text()
                            return False, f"OpenAI API returned status {response.status}: {text}"
        except Exception as e:
            return False, f"Connection failed: {str(e)}"

    async def chat(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
    ) -> str:
        """Send a chat request and get the full response"""
        if stream:
            full_response = ""
            async for chunk in self.chat_stream(messages, temperature, max_tokens):
                full_response += chunk
            return full_response

        timeout = aiohttp.ClientTimeout(total=300)
        connector = None
        if self.config.proxy:
            connector = aiohttp.TCPConnector(ssl=False)

        async with aiohttp.ClientSession(
            timeout=timeout, connector=connector
        ) as session:
            if self.config.provider == LLMProvider.OLLAMA:
                url = f"{self.config.base_url}/api/chat"
                payload = {
                    "model": self.config.model,
                    "messages": [{"role": m.role, "content": m.content} for m in messages],
                    "stream": False,
                    "options": {
                        "temperature": temperature,
                    },
                }
                if max_tokens:
                    payload["options"]["num_predict"] = max_tokens
            else:
                url = f"{self.config.base_url}/v1/chat/completions"
                payload = {
                    "model": self.config.model,
                    "messages": [{"role": m.role, "content": m.content} for m in messages],
                    "temperature": temperature,
                    "stream": False,
                }
                if max_tokens:
                    payload["max_tokens"] = max_tokens

            headers = self._get_headers()
            proxy = self.config.proxy if self.config.proxy else None

            async with session.post(
                url, json=payload, headers=headers, proxy=proxy
            ) as response:
                if response.status != 200:
                    text = await response.text()
                    raise Exception(f"LLM request failed: {response.status} - {text}")

                result = await response.json()

                if self.config.provider == LLMProvider.OLLAMA:
                    return result.get("message", {}).get("content", "")
                else:
                    return result.get("choices", [{}])[0].get("message", {}).get("content", "")

    async def chat_stream(
        self,
        messages: List[Message],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        """Send a chat request with streaming response"""
        timeout = aiohttp.ClientTimeout(total=300)
        connector = None
        if self.config.proxy:
            connector = aiohttp.TCPConnector(ssl=False)

        async with aiohttp.ClientSession(
            timeout=timeout, connector=connector
        ) as session:
            if self.config.provider == LLMProvider.OLLAMA:
                url = f"{self.config.base_url}/api/chat"
                payload = {
                    "model": self.config.model,
                    "messages": [{"role": m.role, "content": m.content} for m in messages],
                    "stream": True,
                    "options": {
                        "temperature": temperature,
                    },
                }
                if max_tokens:
                    payload["options"]["num_predict"] = max_tokens
            else:
                url = f"{self.config.base_url}/v1/chat/completions"
                payload = {
                    "model": self.config.model,
                    "messages": [{"role": m.role, "content": m.content} for m in messages],
                    "temperature": temperature,
                    "stream": True,
                }
                if max_tokens:
                    payload["max_tokens"] = max_tokens

            headers = self._get_headers()
            proxy = self.config.proxy if self.config.proxy else None

            async with session.post(
                url, json=payload, headers=headers, proxy=proxy
            ) as response:
                if response.status != 200:
                    text = await response.text()
                    raise Exception(f"LLM request failed: {response.status} - {text}")

                async for line in response.content:
                    if not line:
                        continue
                    line = line.decode("utf-8").strip()
                    if not line:
                        continue

                    if self.config.provider == LLMProvider.OLLAMA:
                        try:
                            data = json.loads(line)
                            content = data.get("message", {}).get("content", "")
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            pass
                    else:
                        if line.startswith("data: "):
                            line = line[6:]
                            if line == "[DONE]":
                                break
                            try:
                                data = json.loads(line)
                                delta = data.get("choices", [{}])[0].get("delta", {})
                                content = delta.get("content", "")
                                if content:
                                    yield content
                            except json.JSONDecodeError:
                                pass


# Singleton client instance
_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    global _client
    _client = LLMClient()
    return _client


def reset_llm_client() -> None:
    global _client
    _client = None
