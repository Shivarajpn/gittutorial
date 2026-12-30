import asyncio
from types import SimpleNamespace

import anthropic
import pytest
from pydantic import ValidationError

from app.config import Settings
from app.schemas.speaking import Correction
from app.services import language
from app.services.language import LanguageResult, count_fillers, tidy
from app.services.speech import NoSpeechError, Segment, combine


def result(**changes) -> LanguageResult:
    values = {"grammar": 80, "vocabulary": 70, "summary": "Good.", "corrections": []}
    return LanguageResult(**{**values, **changes})


def fake_claude(monkeypatch, stop_reason="end_turn", parsed=None, error=None):
    calls = []

    async def parse(**kwargs):
        calls.append(kwargs)
        if error:
            raise error
        usage = SimpleNamespace(input_tokens=1, output_tokens=1)
        return SimpleNamespace(stop_reason=stop_reason, parsed_output=parsed, usage=usage)

    class Client:
        beta = SimpleNamespace(messages=SimpleNamespace(parse=parse))

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

    monkeypatch.setattr(anthropic, "AsyncAnthropic", lambda **_: Client())
    return calls


def test_segments_are_weighted_by_word_count():
    word = {"word": "a", "score": 1}
    combined = combine(
        [Segment("One.", 100, 90, None, [word]), Segment("Two three four.", 60, 50, 40, [word] * 3)]
    )
    assert (combined.pronunciation, combined.fluency, combined.prosody) == (70, 60, 40)
    assert combined.transcript == "One. Two three four."


def test_no_words_means_no_speech():
    with pytest.raises(NoSpeechError):
        combine([Segment("", 0, 0, None, [])])


def test_fillers_match_whole_words_only():
    assert count_fillers("Um, the album, you know, um") == {"um": 2, "you know": 1}


def test_tidy_drops_invented_corrections_and_clamps_scores():
    real = Correction(original="i go", corrected="I went", explanation="x")
    invented = Correction(original="never said", corrected="y", explanation="x")
    cleaned = tidy(result(grammar=140, corrections=[invented, real]), "Yesterday I go home")
    assert cleaned.grammar == 100
    assert cleaned.corrections == [real]


def test_claude_is_asked_in_the_users_language(monkeypatch):
    calls = fake_claude(monkeypatch, parsed=result())
    assert asyncio.run(language.analyse("Topic", "I go home", "kn")).grammar == 80
    assert "Kannada" in calls[0]["messages"][0]["content"]


@pytest.mark.parametrize("stop", ["refusal", "max_tokens", "schema_enforcement_failed"])
def test_unusable_claude_replies_are_errors(monkeypatch, stop):
    fake_claude(monkeypatch, stop_reason=stop, parsed=result())
    with pytest.raises(language.LanguageServiceError):
        asyncio.run(language.analyse("Topic", "I go home", "en"))


def test_cut_off_json_is_an_error(monkeypatch):
    fake_claude(monkeypatch, error=ValueError("bad json"))
    with pytest.raises(language.LanguageServiceError):
        asyncio.run(language.analyse("Topic", "I go home", "en"))


def test_production_refuses_demo_mode():
    with pytest.raises(ValidationError, match="required in production"):
        Settings(_env_file=None, DATABASE_URL="x", SECRET_KEY="x", ENVIRONMENT="production")
