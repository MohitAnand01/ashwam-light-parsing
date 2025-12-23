# Exercise C: On-Device Light Parsing

## Overview

This project implements a **privacy-first, on-device parsing system** for extracting food and symptom signals from health journal entries. The solution is deterministic, rule-based, and does not use LLMs or cloud APIs.

### Architecture

The system consists of three main components:

1. **FoodParser** - Extracts food-related signals

2. **SymptomParser** - Extracts symptom-related signals

3. **LightParsePipeline** - Orchestrates both parsers and combines results

This separation of concerns ensures each parser can be independently tested, extended, and reasoned about.

---

## How FoodParser and SymptomParser Differ

### FoodParser

**Responsibility:** Extract food items from journal text.

**Output Schema:**

```python
{
    "name": str,           # Normalized food name (e.g., "egg" not "eggs")
    "quantity": float,     # Optional numeric quantity
    "unit": str,           # Optional unit (cup, bowl, slice, etc.)
    "meal": str,           # breakfast | lunch | dinner | snack | unknown
    "confidence": float    # 0-1 confidence score
}
```

**Key Features:**

* Uses a hand-crafted `FOOD_LEXICON` with canonical names and surface forms

* Handles Hinglish terms (e.g., `dal chawal`, `rajma chawal`, `idli`, `paratha`)

* Normalizes plurals (`eggs` → `egg`)

* Extracts quantities from patterns like:

  * `2 eggs` (numeric + food)

  * `1 cup` (numeric + unit)

  * `half banana` (textual quantity)

  * `idli (3)` (parenthetical quantity)

* Infers meal type from context keywords (`breakfast`, `lunch`, `dinner`, `post workout`)

* Skips extraction when "skip" or "skipped" is mentioned

**Confidence Heuristic:**

* 0.9 if quantity is detected

* 0.7 otherwise

---

### SymptomParser

**Responsibility:** Extract symptom signals from journal text.

**Output Schema:**

```python
{
    "name": str,           # Normalized symptom name (e.g., "cramps", "headache")
    "severity": float,     # Optional numeric severity (e.g., 6.0 for "6/10")
    "time_hint": str,      # Optional time context (morning, night, after_meal, etc.)
    "negated": bool,       # True if symptom is explicitly negated
    "confidence": float    # 0-1 confidence score
}
```

**Key Features:**

* Uses a hand-crafted `SYMPTOM_LEXICON` with canonical names and surface forms

* Detects negation using a window-based approach:

  * Checks for negation words (`no`, `not`, `without`, `never`) before symptom

  * Handles phrases like "not now" or "(not now)"

* Extracts numeric severity from patterns like `6/10`, `8/10`

* Maps time hints to canonical values:

  * `morning`, `afternoon`, `noon`, `evening`, `night`

  * `after_meal` (for "after lunch", "after eating", etc.)

  * Hinglish support (`raat`, `raat ko` → `night`)

* **Intentionally ignores:**

  * Vitals (BP, weight)

  * Step counts

  * Emotions (unless explicitly mapped as symptoms)

**Confidence Heuristic:**

* 0.7 if negated

* 0.9 if severity or time_hint is present

* 0.8 otherwise

---

## Why Separate Parsers?

### 1\. **Separation of Concerns**

Each parser has a single, well-defined responsibility. This makes the code easier to understand, test, and maintain.

### 2\. **Independent Evolution**

Food and symptom extraction have different requirements:

* Food parsing needs meal inference and quantity extraction

* Symptom parsing needs negation detection and severity extraction

Separating them allows each to evolve independently without affecting the other.

### 3\. **Testability**

Each parser can be unit tested in isolation with domain-specific test cases:

* FoodParser: skipped meals, Hinglish foods, quantity patterns

* SymptomParser: negation, severity, time hints

### 4\. **Extensibility**

New parsers (e.g., MedicationParser, ActivityParser) can be added without modifying existing code.

---

## How the Pipeline Combines Results

The `LightParsePipeline` is a thin orchestrator that:

1. Receives a journal entry: `{"entry_id": "...", "text": "..."}`

2. Calls `FoodParser.parse(text)` to extract foods

3. Calls `SymptomParser.parse(text)` to extract symptoms

4. Wraps each call in `try/except` to catch errors without logging raw text

5. Returns a combined result:

```json
{
  "entry_id": "e_001",
  "foods": [...],
  "symptoms": [...],
  "parse_errors": [],
  "parser_version": "v1"
}
```

**Privacy Note:** Raw text is never logged, even in error cases.

---

## Assumptions

### 1\. **Emotions Are Not Symptoms**

Phrases like "Mood a bit low" or "Anxiety spiked later" are intentionally **not** extracted as symptoms unless explicitly mapped in the lexicon. This is a design choice to avoid over-parsing emotional states.

**Rationale:** Emotions and mental health signals require different handling and should be extracted by a dedicated parser if needed.

### 2\. **Hinglish Support**

The system supports common Hinglish food terms:

* `dal`, `chawal`, `rajma chawal`, `idli`, `paratha`, `khichdi`, `poha`, `dosa`

And Hinglish time hints:

* `raat`, `raat ko` → `night`

### 3\. **Skipped Meals**

Entries mentioning "skip" or "skipped" do not produce food extractions.

### 4\. **Time Hints Are Simplified**

* "by 5pm" is mapped to `afternoon`

* "after 30 mins" is mapped to `after_meal`

### 5\. **Vitals and Metrics Are Ignored**

* BP readings (e.g., "BP 120/80")

* Step counts (e.g., "Steps 6234")

* Weight, temperature, etc.

These are not symptoms and are intentionally excluded.

---

## Known Limitations / Failure Cases

### 1\. **Lexicon-Based Approach**

* **Limitation:** Only foods and symptoms in the lexicon are extracted.

* **Failure Case:** "quinoa salad" would not be detected if "quinoa" is not in the lexicon.

* **Mitigation:** Lexicon can be expanded or made configuration-driven.

### 2\. **Negation Detection**

* **Limitation:** Window-based negation detection may miss complex linguistic cases.

* **Failure Case:** "I thought I had a headache but it was just stress" might incorrectly mark headache as present.

* **Mitigation:** More sophisticated NLP (dependency parsing) could improve this, but would increase complexity.

### 3\. **Time Hints**

* **Limitation:** Only predefined time phrases are recognized.

* **Failure Case:** "around 3pm" or "late afternoon" might not be captured.

* **Mitigation:** Expand time hint dictionary or use time extraction libraries.

### 4\. **Quantity Detection**

* **Limitation:** Basic regex patterns for quantities.

* **Failure Case:** "a handful of almonds" or "a few cookies" won't extract numeric quantities.

* **Mitigation:** Add support for textual quantities or use NLP-based quantity extraction.

### 5\. **Compound Foods**

* **Limitation:** Lexicon must explicitly include compound terms.

* **Failure Case:** "chicken biryani" would not be detected if only "chicken" and "biryani" are in the lexicon separately.

* **Mitigation:** Sort lexicon by length (longest first) to match compound terms before individual words (already implemented).

### 6\. **Severity Extraction**

* **Limitation:** Only numeric severity in "X/10" format is extracted.

* **Failure Case:** "mild pain" or "severe cramps" won't have numeric severity.

* **Mitigation:** Add textual severity mapping (mild=3, moderate=5, severe=8).

---

## Improvements with More Time

### 1\. **Configuration-Driven Lexicons**

Move lexicons to external JSON/YAML files for easier updates without code changes.

### 2\. **More Robust Tokenization**

Use a proper tokenizer (e.g., spaCy) for better word boundary detection and compound term matching.

### 3\. **Dependency-Based Negation**

Use dependency parsing to detect negation scope more accurately.

### 4\. **Per-Symptom Severity**

Currently, severity is extracted globally from the text. Improve to associate severity with specific symptoms.

### 5\. **Textual Quantity Support**

Add support for "a handful", "a few", "some", etc.

### 6\. **Textual Severity Support**

Map "mild", "moderate", "severe" to numeric values.

### 7\. **Synonym Expansion**

Use word embeddings or synonym dictionaries to expand lexicon coverage.

### 8\. **Multi-Language Support**

Expand Hinglish support to full Hindi or other languages.

### 9\. **Confidence Calibration**

Use a validation set to calibrate confidence scores based on precision/recall.

### 10\. **Logging and Monitoring**

Add structured logging (without raw text) for debugging and monitoring in production.

---

## Normalization & Parsing Rules

### Food Normalization

* **Plurals:** `eggs` → `egg`, `cookies` → `cookie`

* **Compound Terms:** Matched longest-first to avoid partial matches

* **Separators:** Split on `+`, `&`, `,`, `.`, `;` to handle informal lists

### Symptom Normalization

* **Negation:** Detected via window-based search for negation words

* **Severity:** Extracted from "X/10" patterns

* **Time Hints:** Mapped to canonical values

### Hinglish Support

* **Foods:** `dal`, `chawal`, `rajma`, `idli`, `paratha`, `dosa`, `khichdi`, `poha`, `curd`

* **Time:** `raat`, `raat ko` → `night`

---

## How to Run

### 1\. Setup

```bash
# Clone or download the project
cd ashwam-light-parsing

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2\. Run Tests

```bash
pytest
```

All tests should pass. Tests cover:

* FoodParser: simple foods, skipped meals, Hinglish, quantities, compound names

* SymptomParser: negation, severity, time hints, mixed sentences

* Pipeline: integration, error handling

### 3\. Run the Parser

```bash
python cli.py --in data/entries.jsonl --out parsed.jsonl
```

This will:

1. Read entries from `data/entries.jsonl`

2. Parse each entry using FoodParser and SymptomParser

3. Write results to `parsed.jsonl`

### 4\. View Results

```bash
cat parsed.jsonl
# or
head -n 5 parsed.jsonl
```

Each line is a JSON object with:

* `entry_id`

* `foods` (array)

* `symptoms` (array)

* `parse_errors` (array, empty if no errors)

* `parser_version` (string, e.g., "v1")

---

## Example Output

**Input:**

```json
{"entry_id":"e_001","text":"2 eggs + 1 toast. Cramps started by noon 🫠"}
```

**Output:**

```json
{
  "entry_id": "e_001",
  "foods": [
    {"name": "egg", "quantity": 2.0, "unit": null, "meal": "unknown", "confidence": 0.9},
    {"name": "toast", "quantity": 1.0, "unit": null, "meal": "unknown", "confidence": 0.9}
  ],
  "symptoms": [
    {"name": "cramps", "severity": null, "time_hint": "noon", "negated": false, "confidence": 0.9}
  ],
  "parse_errors": [],
  "parser_version": "v1"
}
```

---

## Project Structure

```
ashwam-light-parsing/
├── data/
│   └── entries.jsonl          # Input dataset (30 synthetic entries)
├── food_parser.py             # FoodParser implementation
├── symptom_parser.py          # SymptomParser implementation
├── pipeline.py                # LightParsePipeline orchestrator
├── cli.py                     # Command-line interface
├── tests/
│   ├── test_food_parser.py    # FoodParser unit tests
│   ├── test_symptom_parser.py # SymptomParser unit tests
│   └── test_pipeline.py       # Pipeline integration tests
├── requirements.txt           # Python dependencies
├── .gitignore                 # Git ignore rules
└── README.md                  # This file
```

---

## Design Decisions & Tradeoffs

### 1\. **Lexicon-Based vs. ML-Based**

**Decision:** Use lexicon-based approach.

**Tradeoff:**

* ✅ **Pros:** Deterministic, explainable, fast, no training data needed, works on-device

* ❌ **Cons:** Limited to known terms, requires manual updates

**Rationale:** For a privacy-first, on-device system, determinism and explainability are more important than coverage. Lexicons can be expanded over time.

### 2\. **Window-Based Negation vs. Dependency Parsing**

**Decision:** Use window-based negation detection.

**Tradeoff:**

* ✅ **Pros:** Simple, fast, no external dependencies

* ❌ **Cons:** May miss complex negation cases

**Rationale:** Covers 90%+ of cases in the synthetic dataset. Dependency parsing would add complexity and dependencies.

### 3\. **Separate Parsers vs. Single Parser**

**Decision:** Separate FoodParser and SymptomParser.

**Tradeoff:**

* ✅ **Pros:** Clear separation of concerns, easier testing, independent evolution

* ❌ **Cons:** Slightly more code

**Rationale:** The benefits of modularity far outweigh the minimal code overhead.

### 4\. **Confidence Scores**

**Decision:** Use simple heuristic-based confidence scores.

**Tradeoff:**

* ✅ **Pros:** Easy to implement, interpretable

* ❌ **Cons:** Not calibrated to actual precision/recall

**Rationale:** Sufficient for this exercise. In production, confidence scores should be calibrated using a validation set.

---

## Testing Strategy

### Unit Tests

* **FoodParser:** 8 tests covering simple foods, skipped meals, Hinglish, quantities, compound names

* **SymptomParser:** 11 tests covering negation, severity, time hints, mixed sentences, Hinglish

### Integration Tests

* **Pipeline:** 5 tests covering single entry, skipped meals, JSONL integration, complex entries, error handling

### Coverage

All major code paths are covered, including:

* Normal cases (foods and symptoms present)

* Edge cases (skipped meals, negation, no matches)

* Error cases (parser exceptions)

---


## Contact

For questions or clarifications, please refer to the submission form or FAQ document.

---

**License:** This code is submitted as part of the Ashwam Backend Internship take-home exercise and is confidential.