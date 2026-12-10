"""Optional, lazy-loaded speech-to-text adapter using faster-whisper.

This module is deliberately not imported by the desktop agent's main loop.
Install requirements-voice.txt and call transcribe_file() from an explicit
voice-input workflow when needed.
"""

from __future__ import annotations

from pathlib import Path


class VoiceInputUnavailable(RuntimeError):
    pass


class FasterWhisperTranscriber:
    def __init__(
        self,
        model_name: str = "tiny",
        *,
        device: str = "cpu",
        compute_type: str = "int8",
    ) -> None:
        if model_name not in {"tiny", "base"}:
            raise ValueError("El modelo de voz permitido es 'tiny' o 'base'.")
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise VoiceInputUnavailable(
                "Instala las dependencias opcionales con: "
                "pip install -r requirements-voice.txt"
            ) from exc
        self._model = WhisperModel(
            model_name,
            device=device,
            compute_type=compute_type,
        )

    def transcribe_file(self, audio_path: str | Path, *, language: str | None = "es") -> str:
        path = Path(audio_path)
        if not path.is_file():
            raise FileNotFoundError(path)
        segments, _info = self._model.transcribe(
            str(path),
            language=language,
            beam_size=1,
            vad_filter=True,
        )
        return " ".join(segment.text.strip() for segment in segments).strip()


def transcribe_file(
    audio_path: str | Path,
    *,
    model_name: str = "tiny",
    language: str | None = "es",
) -> str:
    """Convenience function; model initialization occurs only when called."""
    return FasterWhisperTranscriber(model_name=model_name).transcribe_file(
        audio_path, language=language
    )
