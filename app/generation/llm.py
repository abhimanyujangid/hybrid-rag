"""Call a local model through Ollama and get JSON back."""
import json
import urllib.error
import urllib.request

from app.core.config import settings


class LLMError(RuntimeError):
    pass


class OllamaLLM:
    def __init__(self, model: str = settings.llm_model, url: str = settings.ollama_url):
        self.model = model
        self.url = url

    def generate(self, system: str, prompt: str, schema: dict) -> tuple[dict, int, int]:
        """Return (reply, input tokens, output tokens). The reply follows `schema`."""
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            "format": schema,
            "stream": False,
            "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 800},
        }
        request = urllib.request.Request(
            f"{self.url}/api/chat", json.dumps(body).encode("utf-8"), {"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                data = json.load(response)
        except urllib.error.URLError as error:
            raise LLMError(f"cannot reach Ollama at {self.url} (is `ollama serve` running?): {error}") from error
        try:
            reply = json.loads(data["message"]["content"])
        except (KeyError, json.JSONDecodeError) as error:
            raise ValueError("the model did not return valid JSON") from error
        return reply, data.get("prompt_eval_count", 0), data.get("eval_count", 0)
