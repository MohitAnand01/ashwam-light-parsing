# tests/test_symptom_parser.py
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from symptom_parser import SymptomParser


def test_positive_symptom_with_time():
    parser = SymptomParser()
    text = "Severe cramps at night"
    symptoms = parser.parse(text)

    names = {s.name for s in symptoms}
    assert "cramps" in names

    cramps = [s for s in symptoms if s.name == "cramps"][0]
    assert cramps.negated is False
    assert cramps.time_hint == "night"


def test_negated_symptom():
    parser = SymptomParser()
    text = "No headache today"
    symptoms = parser.parse(text)

    # headache is present but negated=True
    names = {s.name for s in symptoms}
    assert "headache" in names
    headache = [s for s in symptoms if s.name == "headache"][0]
    assert headache.negated is True


def test_after_meal_time_hint():
    parser = SymptomParser()
    text = "Feeling bloated after lunch."
    symptoms = parser.parse(text)

    bloating = [s for s in symptoms if s.name == "bloating"][0]
    assert bloating.negated is False
    assert bloating.time_hint == "after_meal"


def test_numeric_severity():
    parser = SymptomParser()
    text = "Back pain 6/10 at night."
    symptoms = parser.parse(text)

    back_pain = [s for s in symptoms if s.name == "back pain"][0]
    assert back_pain.severity == 6.0
    assert back_pain.time_hint == "night"


def test_negation_mixed_sentence():
    parser = SymptomParser()
    text = "Had cramps but no headache."
    symptoms = parser.parse(text)

    cramps = [s for s in symptoms if s.name == "cramps"][0]
    headache = [s for s in symptoms if s.name == "headache"][0]

    assert cramps.negated is False
    assert headache.negated is True


def test_ignore_vitals_and_steps():
    parser = SymptomParser()
    text = "Felt dizzy, low energy. BP 120/80."
    symptoms = parser.parse(text)

    names = {s.name for s in symptoms}
    assert "dizziness" in names or "fatigue" in names
    # No symptom is created specifically from "BP 120/80"


def test_multiple_negations():
    parser = SymptomParser()
    text = "No bloating, no gas today!"
    symptoms = parser.parse(text)

    # Both should be negated
    for s in symptoms:
        assert s.negated is True


def test_hinglish_symptom():
    parser = SymptomParser()
    text = "Raat ko cramps bahut zyada."
    symptoms = parser.parse(text)

    names = {s.name for s in symptoms}
    assert "cramps" in names

    cramps = [s for s in symptoms if s.name == "cramps"][0]
    assert cramps.time_hint == "night"


def test_not_now_negation():
    parser = SymptomParser()
    text = "Slept late; headache next day (not now)."
    symptoms = parser.parse(text)

    headache = [s for s in symptoms if s.name == "headache"][0]
    assert headache.negated is True


def test_severity_low_numeric():
    parser = SymptomParser()
    text = "Back pain improved; still mild pain 2/10."
    symptoms = parser.parse(text)

    # Should detect back pain or pain with severity 2/10
    pain_symptoms = [s for s in symptoms if "pain" in s.name]
    assert len(pain_symptoms) > 0
    
    # At least one should have severity
    severities = [s.severity for s in pain_symptoms if s.severity is not None]
    assert 2.0 in severities


def test_time_hint_morning():
    parser = SymptomParser()
    text = "No cramps this morning."
    symptoms = parser.parse(text)

    cramps = [s for s in symptoms if s.name == "cramps"][0]
    assert cramps.time_hint == "morning"
    assert cramps.negated is True