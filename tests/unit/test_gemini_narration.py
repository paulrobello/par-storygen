"""Verify the library's default Gemini route through an uncached Storygen node."""

import base64
import io
import wave
from pathlib import Path
from uuid import uuid4

import httpx
import pytest

from storygen.storage.app_state import TTSPrefs
from storygen.tts.cache import synthesize_to_cache, tts_cache_path
from storygen.tts.player import TTSPlayer


@pytest.mark.asyncio
async def test_uncached_gemini_narration_uses_interactions(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(24000)
        wav.writeframes(b"\0" * 96)
    waveform = buffer.getvalue()
    calls: list[tuple[str, dict[str, str], dict[str, object]]] = []

    def post(
        _client: httpx.Client, url: str, *, headers: dict[str, str], json: dict[str, object]
    ) -> httpx.Response:
        calls.append((url, headers, json))
        data = base64.b64encode(waveform).decode()
        return httpx.Response(
            200,
            json={
                "steps": [{"type": "model_output", "content": [{"type": "audio", "data": data}]}]
            },
        )

    monkeypatch.setattr(httpx.Client, "post", post)
    player = TTSPlayer()
    player.configure("gemini", api_key="fixture-key", voice="Kore")
    prefs = TTSPrefs(provider="gemini", voice="Kore")
    game_id = str(uuid4())
    node = "node-1"
    path = tts_cache_path(player, game_id, node, prefs)
    assert not path.exists()
    assert await synthesize_to_cache(player, game_id, node, "Narrate this.", prefs) == path
    assert len(calls) == 1
    url, headers, payload = calls[0]
    assert httpx.URL(url).path.endswith("/interactions")
    assert headers["x-goog-api-key"] == "fixture-key"
    assert payload["model"] == "gemini-3.8-flash-lite-tts"
    assert payload["store"] is False
    assert path.suffix == ".wav"
    assert path.read_bytes() == waveform
