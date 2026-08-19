import time
import requests


class OllamaClient:

    def __init__(
        self,
        base_url="http://127.0.0.1:11434",
        model="llama3.2:3b",
    ):
        self.base_url = base_url.rstrip("/")
        self.model = model

    def generate(self, prompt):

        # =====================================================
        # OLLAMA PERFORMANCE TIMER
        # =====================================================

        total_start = time.perf_counter()

        print("")
        print("=" * 60)
        print("OLLAMA REQUEST")
        print("=" * 60)

        # =====================================================
        # REQUEST
        # =====================================================

        request_start = time.perf_counter()

        try:

            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,

                    # Keep the model loaded in memory.
                    # This avoids loading llama3.2:3b
                    # again for every voice request.
                    "keep_alive": "30m",
                },
                timeout=120,
            )

        except requests.exceptions.Timeout:

            request_time = (
                time.perf_counter() - request_start
            )

            print(
                f"[PERF] Ollama request timeout after "
                f"{request_time:.2f}s"
            )

            raise RuntimeError(
                "Ollama request timed out"
            )

        except requests.exceptions.ConnectionError:

            request_time = (
                time.perf_counter() - request_start
            )

            print(
                f"[PERF] Ollama connection failed after "
                f"{request_time:.2f}s"
            )

            raise RuntimeError(
                "Could not connect to Ollama"
            )

        except requests.exceptions.RequestException as exc:

            request_time = (
                time.perf_counter() - request_start
            )

            print(
                f"[PERF] Ollama request failed after "
                f"{request_time:.2f}s"
            )

            raise RuntimeError(
                f"Ollama request failed: "
                f"{type(exc).__name__}"
            )

        request_time = (
            time.perf_counter() - request_start
        )

        print(
            f"[PERF] HTTP request total: "
            f"{request_time:.2f}s"
        )

        # =====================================================
        # HTTP STATUS
        # =====================================================

        response.raise_for_status()

        # =====================================================
        # PARSE RESPONSE
        # =====================================================

        parse_start = time.perf_counter()

        data = response.json()

        parse_time = (
            time.perf_counter() - parse_start
        )

        print(
            f"[PERF] JSON parsing: "
            f"{parse_time:.4f}s"
        )

        # =====================================================
        # OLLAMA INTERNAL PERFORMANCE METRICS
        # =====================================================

        print("")
        print("OLLAMA INTERNAL METRICS")
        print("-" * 60)

        load_duration = data.get(
            "load_duration"
        )

        prompt_eval_count = data.get(
            "prompt_eval_count"
        )

        prompt_eval_duration = data.get(
            "prompt_eval_duration"
        )

        eval_count = data.get(
            "eval_count"
        )

        eval_duration = data.get(
            "eval_duration"
        )

        total_duration = data.get(
            "total_duration"
        )

        # =====================================================
        # MODEL LOAD TIME
        # =====================================================

        if load_duration is not None:

            load_seconds = (
                load_duration / 1_000_000_000
            )

            print(
                f"Model load time       : "
                f"{load_seconds:.2f}s"
            )

        else:

            print(
                "Model load time       : unavailable"
            )

        # =====================================================
        # PROMPT EVALUATION
        # =====================================================

        if (
            prompt_eval_count is not None
            and prompt_eval_duration
        ):

            prompt_seconds = (
                prompt_eval_duration
                / 1_000_000_000
            )

            prompt_tokens_per_second = (
                prompt_eval_count
                / prompt_seconds
                if prompt_seconds > 0
                else 0
            )

            print(
                f"Prompt tokens         : "
                f"{prompt_eval_count}"
            )

            print(
                f"Prompt evaluation     : "
                f"{prompt_seconds:.2f}s"
            )

            print(
                f"Prompt speed          : "
                f"{prompt_tokens_per_second:.2f} "
                f"tokens/s"
            )

        else:

            print(
                "Prompt evaluation     : unavailable"
            )

        # =====================================================
        # RESPONSE GENERATION
        # =====================================================

        if (
            eval_count is not None
            and eval_duration
        ):

            eval_seconds = (
                eval_duration / 1_000_000_000
            )

            generation_tokens_per_second = (
                eval_count
                / eval_seconds
                if eval_seconds > 0
                else 0
            )

            print(
                f"Generated tokens      : "
                f"{eval_count}"
            )

            print(
                f"Generation time       : "
                f"{eval_seconds:.2f}s"
            )

            print(
                f"Generation speed      : "
                f"{generation_tokens_per_second:.2f} "
                f"tokens/s"
            )

        else:

            print(
                "Generation time       : unavailable"
            )

        # =====================================================
        # OLLAMA TOTAL
        # =====================================================

        if total_duration is not None:

            total_ollama_seconds = (
                total_duration / 1_000_000_000
            )

            print(
                f"Ollama total duration : "
                f"{total_ollama_seconds:.2f}s"
            )

        else:

            print(
                "Ollama total duration : unavailable"
            )

        print("-" * 60)

        # =====================================================
        # RESPONSE
        # =====================================================

        answer = data.get(
            "response",
            "",
        )

        if answer is None:
            answer = ""

        answer = str(answer).strip()

        # =====================================================
        # CLIENT TOTAL
        # =====================================================

        client_total = (
            time.perf_counter() - total_start
        )

        print(
            f"[PERF] Ollama client total: "
            f"{client_total:.2f}s"
        )

        print("=" * 60)

        return answer