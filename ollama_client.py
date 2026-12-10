"""Small, persistent HTTP client for a local Ollama vision model."""

from __future__ import annotations

import base64
from io import BytesIO
from typing import Any

import httpx
from PIL import Image


DEFAULT_OLLAMA_URL = "http://localhost:11434"
DEFAULT_MODEL = "moondream"
DEFAULT_KEEP_ALIVE = "10m"
# Moondream tiene un presupuesto de contexto reducido. Qwen puede aprovechar
# una imagen mayor, a costa de más memoria.
DEFAULT_IMAGE_SIZE = (640, 360)
MODEL_IMAGE_SIZES = {"qwen2.5vl:3b": (960, 540)}
DEFAULT_NUM_CTX = 2048
DEFAULT_NUM_PREDICT = 192


class OllamaError(RuntimeError):
    """A local Ollama connection, model, or response error."""


class OllamaClient:
    def __init__(
        self,
        *,
        base_url: str = DEFAULT_OLLAMA_URL,
        model: str = DEFAULT_MODEL,
        timeout_seconds: float = 90.0,
        keep_alive: str = DEFAULT_KEEP_ALIVE,
        max_image_size: tuple[int, int] | None = None,
        num_ctx: int = DEFAULT_NUM_CTX,
    ) -> None:
        if not model.strip():
            raise ValueError("OLLAMA_MODEL no puede estar vacío.")
        if timeout_seconds <= 0:
            raise ValueError("OLLAMA_TIMEOUT_SECONDS debe ser mayor que cero.")
        self.base_url = base_url.rstrip("/")
        self.model = model.strip()
        if num_ctx < 512:
            raise ValueError("OLLAMA_NUM_CTX debe ser al menos 512.")
        self.keep_alive = keep_alive
        self.max_image_size = max_image_size or MODEL_IMAGE_SIZES.get(
            self.model, DEFAULT_IMAGE_SIZE
        )
        self.num_ctx = num_ctx
        self.http = httpx.Client(
            timeout=httpx.Timeout(timeout_seconds, connect=min(5.0, timeout_seconds)),
            headers={"Content-Type": "application/json"},
        )

    def check_ready(self) -> None:
        """Check that Ollama is reachable and the configured model is installed."""
        try:
            response = self.http.get(f"{self.base_url}/api/tags")
            response.raise_for_status()
            payload = response.json()
        except httpx.ConnectError as exc:
            raise OllamaError(
                "No se puede conectar con Ollama en "
                f"{self.base_url}. Inicia Ollama y vuelve a abrir BabyJarvis."
            ) from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise OllamaError(f"No se pudo consultar Ollama: {exc}") from exc

        models = payload.get("models", []) if isinstance(payload, dict) else []
        names = {
            item.get("name")
            for item in models
            if isinstance(item, dict) and isinstance(item.get("name"), str)
        }
        if self.model not in names and f"{self.model}:latest" not in names:
            raise OllamaError(
                f"El modelo local '{self.model}' no está instalado. "
                f"Ejecuta: ollama pull {self.model}"
            )

    def prepare_image(self, image_bytes: bytes) -> str:
        """Resize proportionally and JPEG-compress a screenshot before base64 encoding."""
        try:
            with Image.open(BytesIO(image_bytes)) as source:
                image = source.convert("RGB")
                image.thumbnail(self.max_image_size, Image.Resampling.LANCZOS)
                buffer = BytesIO()
                image.save(buffer, format="JPEG", quality=78, optimize=True)
        except Exception as exc:
            raise OllamaError(f"No se pudo preparar la captura para Ollama: {exc}") from exc
        return base64.b64encode(buffer.getvalue()).decode("ascii")

    def generate(
        self,
        prompt: str,
        image_bytes: bytes,
        *,
        max_tokens: int = DEFAULT_NUM_PREDICT,
        temperature: float = 0.1,
    ) -> str:
        if not prompt.strip():
            raise ValueError("El prompt para Ollama no puede estar vacío.")
        image_b64 = self.prepare_image(image_bytes)
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt,
                    "images": [image_b64],
                }
            ],
            "stream": False,
            "format": "json",
            "keep_alive": self.keep_alive,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
                "num_ctx": self.num_ctx,
            },
        }
        try:
            response = self.http.post(f"{self.base_url}/api/chat", json=payload)
            response.raise_for_status()
            result = response.json()
        except httpx.ConnectError as exc:
            raise OllamaError(
                "Ollama dejó de responder. Comprueba que siga ejecutándose "
                f"en {self.base_url}."
            ) from exc
        except httpx.TimeoutException as exc:
            raise OllamaError(
                f"Ollama superó el timeout configurado ({type(exc).__name__})."
            ) from exc
        except httpx.HTTPStatusError as exc:
            detail = exc.response.text[:500]
            raise OllamaError(
                f"Ollama respondió HTTP {exc.response.status_code}: {detail}"
            ) from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise OllamaError(f"Falló la solicitud local a Ollama: {exc}") from exc

        message = result.get("message") if isinstance(result, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise OllamaError("Ollama devolvió una respuesta vacía o inválida.")
        return content.strip()

    def close(self) -> None:
        self.http.close()
