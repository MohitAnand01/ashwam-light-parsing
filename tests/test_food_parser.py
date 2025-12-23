# tests/test_food_parser.py
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from food_parser import FoodParser


def test_simple_foods():
    parser = FoodParser()
    text = "2 eggs + 1 toast for breakfast"
    foods = parser.parse(text)

    names = {f.name for f in foods}
    assert "egg" in names
    assert "toast" in names

    egg = [f for f in foods if f.name == "egg"][0]
    assert egg.quantity == 2.0
    assert egg.meal == "breakfast"


def test_skipped_dinner_produces_no_foods():
    parser = FoodParser()
    text = "Skipped dinner. No headache today."
    foods = parser.parse(text)
    assert foods == []


def test_hinglish_food_and_meal_inference():
    parser = FoodParser()
    text = "Aaj lunch mein rajma chawal, 1 plate. Gas + bloating in evening."
    foods = parser.parse(text)

    names = {f.name for f in foods}
    assert "rajma chawal" in names

    rajma = [f for f in foods if f.name == "rajma chawal"][0]
    assert rajma.meal == "lunch"
    assert rajma.quantity == 1.0


def test_quantity_in_parentheses():
    parser = FoodParser()
    text = "idli (3) + sambar and chai"
    foods = parser.parse(text)

    names = {f.name for f in foods}
    assert "idli" in names

    idli = [f for f in foods if f.name == "idli"][0]
    assert idli.quantity == 3.0


def test_half_quantity():
    parser = FoodParser()
    text = "half banana + 5 almonds"
    foods = parser.parse(text)

    names = {f.name for f in foods}
    assert "banana" in names
    assert "almond" in names

    banana = [f for f in foods if f.name == "banana"][0]
    assert banana.quantity == 0.5


def test_compound_food_names():
    parser = FoodParser()
    text = "egg biryani. Felt heavy and bloated."
    foods = parser.parse(text)

    names = {f.name for f in foods}
    assert "egg biryani" in names


def test_meal_inference_snack():
    parser = FoodParser()
    text = "Had 1 protein shake post workout."
    foods = parser.parse(text)

    protein_shake = [f for f in foods if f.name == "protein shake"][0]
    assert protein_shake.meal == "snack"


def test_no_false_positive_numbers():
    parser = FoodParser()
    text = "Felt dizzy, low energy. BP 120/80."
    foods = parser.parse(text)
    
    # Should not extract "120" or "80" as food quantities
    # This test ensures we don't have false positives from vitals
    assert len(foods) == 0