import base64
from io import BytesIO

from PIL import Image

from ollama_client import DEFAULT_MODEL, OllamaClient


def make_png(width: int = 1920, height: int = 1080) -> bytes:
    image = Image.new("RGB", (width, height), "white")
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_default_model_is_lightweight_moondream() -> None:
    assert DEFAULT_MODEL == "moondream"


def test_screenshot_is_resized_proportionally_before_base64() -> None:
    client = OllamaClient()
    encoded = client.prepare_image(make_png())
    decoded = base64.b64decode(encoded)
    with Image.open(BytesIO(decoded)) as image:
        assert image.size == (960, 540)
        assert image.format == "JPEG"
    client.close()


def test_generate_sends_image_base64_and_keep_alive() -> None:
    client = OllamaClient(model="moondream")

    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"message": {"content": '{"status":"success","message":"ok"}'}}

    class FakeHttp:
        payload = None

        def post(self, url, *, json):
            self.payload = json
            assert url.endswith("/api/chat")
            return Response()

    fake_http = FakeHttp()
    client.http.close()
    client.http = fake_http
    result = client.generate("Analiza la pantalla", make_png(640, 360))

    assert result == '{"status":"success","message":"ok"}'
    payload = fake_http.payload
    assert payload["model"] == "moondream"
    assert payload["keep_alive"] == "10m"
    assert payload["stream"] is False
    image_b64 = payload["messages"][0]["images"][0]
    assert isinstance(image_b64, str)
    assert len(base64.b64decode(image_b64)) > 0
