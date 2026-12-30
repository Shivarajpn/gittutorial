"""Fixed sample results for development without API keys. Always marked as demo."""
from app.schemas.speaking import Correction
from app.services.language import LanguageResult
from app.services.speech import SpeechResult

_WORDS = [
    ("Last", 95), ("weekend", 88), ("I", 99), ("go", 92), ("to", 97), ("the", 90),
    ("market", 74), ("with", 93), ("my", 98), ("friend", 58), ("and", 95), ("um", 90),
    ("we", 97), ("bought", 63), ("many", 91), ("vegetables", 52),
]

SPEECH = SpeechResult(
    transcript="Last weekend I go to the market with my friend and um we bought many vegetables.",
    pronunciation=79,
    fluency=72,
    prosody=68,
    words=[{"word": word, "score": score} for word, score in _WORDS],
)

LANGUAGE = LanguageResult(
    grammar=70,
    vocabulary=74,
    summary="Sample feedback: you described a clear event in order. "
    "Next, practise using the past tense all the way through.",
    corrections=[
        Correction(
            original="I go to the market",
            corrected="I went to the market",
            explanation="Use the past tense for something that happened last weekend.",
        )
    ],
)
