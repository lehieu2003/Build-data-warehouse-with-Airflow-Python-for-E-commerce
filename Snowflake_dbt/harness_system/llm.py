from __future__ import annotations

from dataclasses import dataclass

from .config import HarnessConfig


@dataclass
class OpenAIResponsesClient:
    config: HarnessConfig

    def answer(self, instructions: str, user_input: str, model: str | None = None) -> str:
        self.config.require_api_key()
        from openai import OpenAI

        client = OpenAI(api_key=self.config.api_key)
        return self.answer_with_client(client, instructions, user_input, model=model)

    def answer_with_client(self, client: object, instructions: str, user_input: str, model: str | None = None) -> str:
        selected_model = model or self.config.model_mini
        if hasattr(client, "responses"):
            response = client.responses.create(
                model=selected_model,
                instructions=instructions,
                input=user_input,
            )
            return response.output_text

        response = client.chat.completions.create(
            model=selected_model,
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": user_input},
            ],
        )
        content = response.choices[0].message.content
        return content or ""
