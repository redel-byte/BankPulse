from abc import ABC, abstractmethod

import httpx


class AssistantService(ABC):
    @abstractmethod
    async def ask(self, question: str) -> str:
        pass


class LLMAssistantService(AssistantService):
    def __init__(self, api_url: str, api_key: str, model: str):
        self.api_url = api_url
        self.api_key = api_key
        self.model = model

    async def ask(self, question: str) -> str:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(
                self.api_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "You are a banking information assistant. "
                                "Do not claim to execute transactions or reveal "
                                "private account information."
                            ),
                        },
                        {"role": "user", "content": question},
                    ],
                },
            )
            response.raise_for_status()
            answer = response.json()["choices"][0]["message"]["content"]
            if not isinstance(answer, str) or not answer.strip():
                raise ValueError("Assistant returned an invalid answer")
            return answer
