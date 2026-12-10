from types import SimpleNamespace

from screen_vision import _build_cursor_prompt


def test_visual_prompt_is_compact_and_has_all_runtime_context() -> None:
    frame = SimpleNamespace(width=1366, height=768)
    prompt = _build_cursor_prompt(
        frame,
        "abre bloc de notas",
        ("clic en inicio",),
        "ETAPA 1: usa un control visible.",
    )

    assert len(prompt) < 3500
    assert "1366 × 768" in prompt
    assert '"abre bloc de notas"' in prompt
    assert "ETAPA 1" in prompt
    assert "normalized_1000" in prompt
    assert "{{" not in prompt
