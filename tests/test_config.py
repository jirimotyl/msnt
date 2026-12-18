import pytest

from msnt import config

REQUIRED_KEYS = (
    "instructions",
    "hint",
    "consent",
    "consent_hint",
    "practice_intro",
    "practice_instruction",
    "farewell",
    "cancel",
)


def test_texts_cs_and_en_complete():
    for language in ("cs", "en"):
        texts = config.get_texts(language)
        for key in REQUIRED_KEYS:
            assert texts[key].strip(), f"{language}.{key} chybí"


def test_instructions_are_translated():
    assert config.get_texts("cs")["instructions"] != config.get_texts("en")["instructions"]
    assert "SPACEBAR" in config.get_texts("en")["instructions"]


def test_unknown_language_raises():
    with pytest.raises(KeyError):
        config.get_texts("de")
