import requests


class OllamaClient:

    def __init__(
        self,
        base_url="http://127.0.0.1:11434",
        model="llama3.2:3b",
    ):
        self.base_url = base_url
        self.model = model

    def generate(self, prompt):

        response = requests.post(
            f"{self.base_url}/api/generate",
            json={
                "model": self.model,
                "prompt": prompt,
                "stream": False,
            },
            timeout=120,
        )

        response.raise_for_status()

        data = response.json()

        return data.get("response", "").strip()
    