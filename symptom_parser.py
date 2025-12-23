# symptom_parser.py
from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from typing import List, Optional


@dataclass
class Symptom:
    name: str
    severity: Optional[float]  # numeric if present, e.g. 6.0 for "6/10"
    time_hint: Optional[str]
    negated: bool
    confidence: float


# Simple, hand-crafted lexicon for synthetic data
SYMPTOM_LEXICON = {
    "cramps": ["cramps", "cramps bahut zyada"],
    "bloating": ["bloating", "bloated"],
    "gas": ["gas", "gassy"],
    "headache": ["headache"],
    "migraine": ["migraine"],
    "back pain": ["back pain"],
    "stomach pain": ["stomach pain"],
    "jittery": ["jittery"],
    "heart racing": ["heart racing"],
    "anxiety": ["anxiety"],
    "dizziness": ["dizziness", "dizzy"],
    "fatigue": ["fatigue", "tired", "low energy"],
    "fever": ["fever"],
    "sleepy": ["sleepy"],
    "skin breakout": ["skin breakout"],
    "sore throat": ["sore throat"],
    "nausea": ["nausea"],
    "pain": ["pain"],
}


NEGATION_WORDS = ["no", "not", "without", "never"]


TIME_HINT_PHRASES = {
    # canonical -> list of surface phrases
    "morning": ["morning", "this morning", "mid-morning"],
    "afternoon": ["afternoon", "since afternoon"],
    "noon": ["noon", "by noon"],
    "evening": ["evening", "in evening"],
    "night": ["night", "at night", "raat", "raat ko"],
    "after_meal": ["after lunch", "after dinner", "after eating", "post meal", "after 30 mins"],
    "by_5pm": ["by 5pm"],
    "later": ["later"],
}


class SymptomParser:
    def __init__(self) -> None:
        surface_to_canonical = {}
        for canonical, forms in SYMPTOM_LEXICON.items():
            for f in forms:
                surface_to_canonical[f.lower()] = canonical
        self.surface_to_canonical = surface_to_canonical

    def _detect_time_hint(self, text: str) -> Optional[str]:
        text_lower = text.lower()
        for canonical, phrases in TIME_HINT_PHRASES.items():
            for phrase in phrases:
                if phrase in text_lower:
                    # Map "by_5pm" back to something predictable (e.g. "afternoon")
                    if canonical == "by_5pm":
                        return "afternoon"
                    return canonical
        return None

    def _detect_severity_numeric(self, text: str) -> Optional[float]:
        """
        Look for patterns like '6/10', '8/10', '2/10'.
        """
        m = re.search(r"(\d+(\.\d+)?)\s*/\s*10", text)
        if m:
            return float(m.group(1))
        return None

    def _is_negated(self, text: str, start_index: int) -> bool:
        """
        Check a small window before the symptom for negation words.
        Also check for phrases like "not now" or "next day (not now)"
        """
        # Check window before symptom
        window_start = max(0, start_index - 30)
        window = text[window_start:start_index].lower()
        
        for neg in NEGATION_WORDS:
            if neg in window.split():
                return True
        
        # Check for "not now" pattern anywhere in text
        if "not now" in text.lower() or "(not now)" in text.lower():
            return True
            
        return False

    def parse(self, text: str) -> List[Symptom]:
        text_lower = text.lower()
        symptoms: List[Symptom] = []

        # Ignore vitals / metrics (we just don't create symptoms for them)
        # e.g. "bp 120/80", "steps 6234" are simply not in the lexicon.

        # Sort by length (longest first) to match compound terms before individual words
        sorted_surfaces = sorted(self.surface_to_canonical.items(), key=lambda x: len(x[0]), reverse=True)
        
        matched_positions = set()
        
        for surface, canonical in sorted_surfaces:
            for match in re.finditer(re.escape(surface), text_lower):
                start = match.start()
                end = match.end()
                
                # Skip if this position overlaps with already matched symptom
                if any(start <= pos < end or pos <= start < pos + 20 for pos in matched_positions):
                    continue

                negated = self._is_negated(text_lower, start)
                severity = self._detect_severity_numeric(text_lower)
                time_hint = self._detect_time_hint(text_lower)

                # Confidence heuristic:
                # Lower confidence when negated present (absence of symptom).
                if negated:
                    confidence = 0.7
                else:
                    confidence = 0.9 if severity is not None or time_hint is not None else 0.8

                symptoms.append(
                    Symptom(
                        name=canonical,
                        severity=severity,
                        time_hint=time_hint,
                        negated=negated,
                        confidence=confidence,
                    )
                )
                matched_positions.add(start)

        # Deduplicate by (name, severity, time_hint, negated)
        unique = {}
        for s in symptoms:
            key = (s.name, s.severity, s.time_hint, s.negated)
            if key not in unique:
                unique[key] = s

        return list(unique.values())


def serialize_symptoms(symptoms: List[Symptom]) -> List[dict]:
    return [asdict(s) for s in symptoms]