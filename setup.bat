@echo off

echo 🚀 Setting up Ashwam Light Parsing Project...

REM Create virtual environment
echo 📦 Creating virtual environment...
python -m venv venv

REM Activate virtual environment
echo ✅ Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo 📥 Installing dependencies...
pip install -r requirements.txt

REM Run tests
echo 🧪 Running tests...
pytest

REM Run parser
echo 🔍 Running parser on sample data...
python cli.py --in data/entries.jsonl --out parsed.jsonl

echo.
echo ✅ Setup complete!
echo.
echo To activate the virtual environment in the future, run:
echo   venv\Scripts\activate.bat
echo.
echo To run the parser:
echo   python cli.py --in data/entries.jsonl --out parsed.jsonl
echo.
echo To run tests:
echo   pytest

pause