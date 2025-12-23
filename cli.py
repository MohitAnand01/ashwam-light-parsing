# cli.py
import argparse
import json
from typing import Any, Dict

from food_parser import FoodParser
from symptom_parser import SymptomParser
from pipeline import LightParsePipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Light food + symptom parsing pipeline.")
    parser.add_argument(
        "--in",
        dest="input_path",
        required=True,
        help="Path to input entries.jsonl",
    )
    parser.add_argument(
        "--out",
        dest="output_path",
        required=True,
        help="Path to output parsed.jsonl",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    food_parser = FoodParser()
    symptom_parser = SymptomParser()
    pipeline = LightParsePipeline(food_parser, symptom_parser)

    with open(args.input_path, "r", encoding="utf-8") as fin, open(
        args.output_path, "w", encoding="utf-8"
    ) as fout:
        for line in fin:
            line = line.strip()
            if not line:
                continue
            entry: Dict[str, Any] = json.loads(line)
            result = pipeline.run(entry)
            fout.write(json.dumps(result, ensure_ascii=False) + "\n")

    print(f"✅ Parsing complete! Output written to: {args.output_path}")


if __name__ == "__main__":
    main()