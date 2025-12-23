# tests/test_pipeline.py
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import json
from pathlib import Path

from food_parser import FoodParser
from symptom_parser import SymptomParser
from pipeline import LightParsePipeline, PARSER_VERSION


def test_pipeline_on_single_entry():
    food_parser = FoodParser()
    symptom_parser = SymptomParser()
    pipeline = LightParsePipeline(food_parser, symptom_parser)

    entry = {"entry_id": "e_test", "text": "2 eggs + 1 toast. Cramps started by noon."}
    result = pipeline.run(entry)

    assert result["entry_id"] == "e_test"
    assert result["parser_version"] == PARSER_VERSION
    assert isinstance(result["foods"], list)
    assert isinstance(result["symptoms"], list)
    assert isinstance(result["parse_errors"], list)

    food_names = {f["name"] for f in result["foods"]}
    assert "egg" in food_names

    symptom_names = {s["name"] for s in result["symptoms"]}
    assert "cramps" in symptom_names


def test_pipeline_skipped_meal():
    food_parser = FoodParser()
    symptom_parser = SymptomParser()
    pipeline = LightParsePipeline(food_parser, symptom_parser)

    entry = {"entry_id": "e_003", "text": "Skipped dinner. No headache today. Mood a bit low."}
    result = pipeline.run(entry)

    # No foods should be extracted
    assert len(result["foods"]) == 0

    # Headache should be extracted as negated
    symptom_names = {s["name"] for s in result["symptoms"]}
    assert "headache" in symptom_names

    headache = [s for s in result["symptoms"] if s["name"] == "headache"][0]
    assert headache["negated"] is True


def test_pipeline_jsonl_integration(tmp_path: Path):
    # Build a tiny JSONL file
    input_path = tmp_path / "entries.jsonl"
    output_path = tmp_path / "parsed.jsonl"

    entries = [
        {"entry_id": "e_001", "text": "2 eggs + 1 toast. Cramps started by noon."},
        {"entry_id": "e_002", "text": "Skipped dinner. No headache today."},
    ]

    with input_path.open("w", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e) + "\n")

    food_parser = FoodParser()
    symptom_parser = SymptomParser()
    pipeline = LightParsePipeline(food_parser, symptom_parser)

    with input_path.open("r", encoding="utf-8") as fin, output_path.open(
        "w", encoding="utf-8"
    ) as fout:
        for line in fin:
            entry = json.loads(line)
            result = pipeline.run(entry)
            fout.write(json.dumps(result) + "\n")

    assert output_path.exists()
    lines = output_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2


def test_pipeline_complex_entry():
    food_parser = FoodParser()
    symptom_parser = SymptomParser()
    pipeline = LightParsePipeline(food_parser, symptom_parser)

    entry = {
        "entry_id": "e_010",
        "text": "Aaj lunch mein rajma chawal, 1 plate. Gas + bloating in evening."
    }
    result = pipeline.run(entry)

    # Check foods
    food_names = {f["name"] for f in result["foods"]}
    assert "rajma chawal" in food_names

    # Check symptoms
    symptom_names = {s["name"] for s in result["symptoms"]}
    assert "gas" in symptom_names or "bloating" in symptom_names


def test_pipeline_error_handling():
    # Create a mock parser that raises an exception
    class BrokenFoodParser:
        def parse(self, text):
            raise ValueError("Intentional error")

    food_parser = BrokenFoodParser()
    symptom_parser = SymptomParser()
    pipeline = LightParsePipeline(food_parser, symptom_parser)

    entry = {"entry_id": "e_error", "text": "test"}
    result = pipeline.run(entry)

    # Should have error logged
    assert len(result["parse_errors"]) > 0
    assert "food_parser_error" in result["parse_errors"][0]