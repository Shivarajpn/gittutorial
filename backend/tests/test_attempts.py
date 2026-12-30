import io
import math
import struct
import subprocess
import uuid
import wave

import imageio_ffmpeg
import psycopg
import pytest

from app.config import settings
from app.services import attempts, demo, language, speech

URL = "/api/v1/attempts"


def make_wav(seconds: float = 2) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(8000)
        audio.writeframes(
            b"".join(
                struct.pack("<h", int(9000 * math.sin(i / 5))) for i in range(int(8000 * seconds))
            )
        )
    return buffer.getvalue()


@pytest.fixture
def upload(client):
    prompts: list[int] = []

    def send(user, audio=None, client_id=None):
        if not prompts:
            listed = client.get("/api/v1/prompts", headers=user["headers"]).json()
            prompts.append(listed[0]["id"])
        return client.post(
            URL,
            headers=user["headers"],
            data={"prompt_id": prompts[0], "client_id": client_id or str(uuid.uuid4())},
            files={"audio": ("a.m4a", audio or make_wav(), "audio/mp4")},
        )

    return send


def fetch(client, user, response):
    assert response.status_code == 202, response.text
    return client.get(f"{URL}/{response.json()['id']}", headers=user["headers"]).json()


def test_prompts_are_seeded_for_each_level(client, new_user):
    headers = new_user()["headers"]
    for level in ("beginner", "intermediate", "advanced"):
        rows = client.get("/api/v1/prompts", headers=headers, params={"level": level}).json()
        assert rows and all(row["level"] == level for row in rows)


def test_recording_gets_marked_demo_feedback(client, new_user, upload):
    user = new_user()
    attempt = fetch(client, user, upload(user))
    assert attempt["status"] == "completed"
    assert attempt["duration_seconds"] == pytest.approx(2, abs=0.1)
    assert attempt["feedback"]["is_demo"] is True
    assert attempt["feedback"]["filler_words"] == {"um": 1}
    assert len(client.get(URL, headers=user["headers"]).json()) == 1


def test_phone_format_m4a(client, new_user, upload, tmp_path):
    source, target = tmp_path / "a.wav", tmp_path / "a.m4a"
    source.write_bytes(make_wav())
    subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(source), str(target)], check=True
    )
    user = new_user()
    assert fetch(client, user, upload(user, target.read_bytes()))["status"] == "completed"


def test_bad_recordings_fail_clearly(client, new_user, upload):
    user = new_user()
    playlist = b"#EXTM3U\n#EXTINF:1,\nfile:///etc/passwd\n#EXT-X-ENDLIST\n"
    for audio, code in (
        (b"not audio", "invalid_audio"), (playlist, "invalid_audio"), (make_wav(0.3), "no_speech")
    ):
        attempt = fetch(client, user, upload(user, audio))
        assert (attempt["status"], attempt["error_code"]) == ("failed", code)


def test_retry_reuses_the_same_attempt(client, new_user, upload):
    user, client_id = new_user(), str(uuid.uuid4())
    failed = fetch(client, user, upload(user, b"broken", client_id))
    fixed = fetch(client, user, upload(user, None, client_id))
    repeated = upload(user, None, client_id).json()
    assert failed["id"] == fixed["id"] == repeated["id"]
    assert fixed["status"] == "completed"
    assert fixed["error_code"] is None


def test_users_cannot_see_each_others_attempts(client, new_user, upload):
    owner, other = new_user(), new_user()
    attempt_id = upload(owner).json()["id"]
    assert client.get(f"{URL}/{attempt_id}", headers=other["headers"]).status_code == 404
    assert client.get(URL, headers=other["headers"]).json() == []
    assert client.get(URL).status_code == 401


def test_daily_limit_ignores_failures(client, new_user, upload, monkeypatch):
    monkeypatch.setattr(settings, "DAILY_ATTEMPT_LIMIT", 1)
    user = new_user()
    upload(user, b"broken")
    assert upload(user).status_code == 202
    blocked = upload(user)
    assert (blocked.status_code, blocked.json()["detail"]) == (429, "daily_limit_reached")


def test_upload_size_limit(client, new_user, upload, monkeypatch):
    monkeypatch.setattr(settings, "MAX_AUDIO_BYTES", 100)
    assert upload(new_user()).status_code == 413


def test_real_services_are_used_when_configured(client, new_user, upload, monkeypatch):
    for name in ("AZURE_SPEECH_KEY", "AZURE_SPEECH_REGION", "ANTHROPIC_API_KEY"):
        monkeypatch.setattr(settings, name, "test")
    seen = {}

    async def analyse(prompt, transcript, native_language):
        seen.update(transcript=transcript, language=native_language)
        return demo.LANGUAGE

    monkeypatch.setattr(speech, "assess", lambda wav: demo.SPEECH)
    monkeypatch.setattr(language, "analyse", analyse)
    user = new_user()
    assert fetch(client, user, upload(user))["feedback"]["is_demo"] is False
    assert seen == {"transcript": demo.SPEECH.transcript, "language": "en"}

    def unavailable(wav):
        raise speech.SpeechServiceError("quota")

    monkeypatch.setattr(speech, "assess", unavailable)
    failed = fetch(client, user, upload(user))
    assert (failed["status"], failed["error_code"]) == ("failed", "service_unavailable")


def test_audio_is_always_deleted(client, new_user, upload, monkeypatch):
    folders = []
    original = attempts.process

    async def spy(attempt_id, folder, source):
        folders.append(folder)
        assert source.exists()
        await original(attempt_id, folder, source)

    monkeypatch.setattr("app.routers.speaking.process", spy)
    user = new_user()
    upload(user)
    upload(user, b"broken")
    assert len(folders) == 2
    assert not any(folder.exists() for folder in folders)


def test_interrupted_processing_can_be_retried(client, new_user, upload):
    user = new_user()
    attempt_id = upload(user).json()["id"]
    with psycopg.connect(settings.DATABASE_URL) as connection:
        connection.execute(
            "UPDATE attempts SET status='processing', updated_at=now() - interval '1 hour' "
            "WHERE id=%s", (attempt_id,)
        )
    attempt = client.get(f"{URL}/{attempt_id}", headers=user["headers"]).json()
    assert (attempt["status"], attempt["error_code"]) == ("failed", "processing_failed")


def test_deleting_account_removes_recordings(client, new_user, upload):
    user = new_user()
    attempt_id = upload(user).json()["id"]
    client.post(
        "/api/v1/auth/me/delete", headers=user["headers"], json={"password": "correct horse"}
    )
    with psycopg.connect(settings.DATABASE_URL) as connection:
        for table, column in (("attempts", "id"), ("feedback", "attempt_id")):
            row = connection.execute(
                f"SELECT count(*) FROM {table} WHERE {column}=%s", (attempt_id,)
            ).fetchone()
            assert row == (0,)
