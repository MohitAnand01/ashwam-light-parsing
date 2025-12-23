# pipeline.py
from __future__ import annotations

from typing import Any, Dict, List

from food_parser import FoodParser, serialize_food_items
from symptom_parser import SymptomParser, serialize_symptoms


PARSER_VERSION = "v1"


class LightParsePipeline:
    def __init__(self, food_parser: FoodParser, symptom_parser: SymptomParser) -> None:
        self.food_parser = food_parser
        self.symptom_parser = symptom_parser

    def run(self, entry: Dict[str, Any]) -> Dict[str, Any]:
        """
        entry: {"entry_id": "...", "text": "..."}
        """
        entry_id = entry.get("entry_id")
        text = entry.get("text", "")

        parse_errors: List[str] = []
        foods = []
        symptoms = []

        # We explicitly avoid logging raw text anywhere, per spec.
        try:
            foods = self.food_parser.parse(text)
        except Exception as e:
            parse_errors.append(f"food_parser_error: {type(e).__name__}")

        try:
            symptoms = self.symptom_parser.parse(text)
        except Exception as e:
            parse_errors.append(f"symptom_parser_error: {type(e).__name__}")

        return {
            "entry_id": entry_id,
            "foods": serialize_food_items(foods),
            "symptoms": serialize_symptoms(symptoms),
            "parse_errors": parse_errors,
            "parser_version": PARSER_VERSION,
        }