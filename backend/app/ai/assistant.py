from app.ai.ollama import OllamaClient


class VoiceAssistant:

    def __init__(self):
        self.llm = OllamaClient()

    def answer(
        self,
        user_text,
        company_context,
    ):
        prompt = f"""
You are a secure company voice assistant.

The user's request is:

{user_text}

The company information you are allowed to use is:

{company_context}

Rules:

1. Answer only using the company information provided above.
2. Do not invent company information.
3. Do not reveal information outside the provided context.
4. Keep the answer clear and concise.
5. If the provided context does not contain the answer, say that the information is not available.

Answer the user's request.
"""

        return self.llm.generate(prompt)