"""
setup_check.py
──────────────
Run this script to verify your installation is correct before launching the app.

Usage: py -3 setup_check.py
"""
import sys
import os

print("=" * 60)
print("Persona-Aware Customer Support Agent -- Setup Check")
print("=" * 60)

errors: list[str] = []
warnings: list[str] = []

# Python version
py_major, py_minor = sys.version_info[:2]
if py_major < 3 or (py_major == 3 and py_minor < 11):
    errors.append(f"Python 3.11+ required. You have {py_major}.{py_minor}")
else:
    print(f"[OK] Python {py_major}.{py_minor}")

# Check .env
from pathlib import Path
if Path(".env").exists():
    from dotenv import load_dotenv
    load_dotenv()
    print("[OK] .env file found")
else:
    warnings.append(".env file not found. Copy .env.example to .env and add your API key.")
    print("[WARN] .env not found")

# Check GOOGLE_API_KEY
api_key = os.getenv("GOOGLE_API_KEY", "")
if api_key and not api_key.startswith("your_"):
    print("[OK] GOOGLE_API_KEY set")
else:
    errors.append("GOOGLE_API_KEY not set or still placeholder. Edit your .env file.")
    print("[ERR] GOOGLE_API_KEY missing or placeholder")

# Check required packages
packages = {
    "streamlit":             "streamlit",
    "google.generativeai":   "google-generativeai",
    "langchain":             "langchain",
    "chromadb":              "chromadb",
    "sentence_transformers": "sentence-transformers",
    "pypdf":                 "pypdf",
    "docx":                  "python-docx",
    "dotenv":                "python-dotenv",
    "textblob":              "textblob",
    "plotly":                "plotly",
    "loguru":                "loguru",
}

for module, pkg in packages.items():
    try:
        __import__(module)
        print(f"[OK] {pkg}")
    except ImportError:
        errors.append(f"Missing package: {pkg}. Run: pip install {pkg}")
        print(f"[ERR] Missing: {pkg}")

# Check docs directory
docs_dir = Path("docs")
if docs_dir.exists():
    doc_files = list(docs_dir.rglob("*.*"))
    if doc_files:
        print(f"[OK] docs/ directory with {len(doc_files)} file(s)")
    else:
        warnings.append("docs/ directory is empty. Run: py -3 generate_docs.py")
        print("[WARN] docs/ is empty")
else:
    warnings.append("docs/ directory not found. Run: py -3 generate_docs.py")
    print("[WARN] docs/ not found")

# Check ChromaDB data dir
data_dir = Path("data/chroma_db")
data_dir.mkdir(parents=True, exist_ok=True)
print("[OK] data/chroma_db/ directory ready")

# Summary
print("\n" + "=" * 60)
if warnings:
    print(f"[!] {len(warnings)} Warning(s):")
    for w in warnings:
        print(f"   * {w}")

if errors:
    print(f"\n[FAIL] {len(errors)} Error(s) -- fix these before running:")
    for e in errors:
        print(f"   * {e}")
    sys.exit(1)
else:
    if not warnings:
        print("[PASS] All checks passed! Run: streamlit run app.py")
    else:
        print("\n[OK] Resolve warnings then run: streamlit run app.py")
