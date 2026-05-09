"""
Run all StarrLang test files through the CLI and report results.
Usage: python tests/run_all.py
"""
import subprocess
import sys
import os

TESTS = [
    ("01_array_slicing.starr",   "Array slice + foreach"),
    ("02_string_slicing.starr",  "String slice"),
    ("03_integer_arithmetic.starr", "Integer arithmetic"),
    ("04_dead_code.starr",       "Dead code elimination"),
    ("05_if_else.starr",         "If/else statement"),
    ("06_while_loop.starr",      "While loop"),
    ("07_constant_folding.starr","Constant folding"),
]

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
passed = 0

print("=" * 50)
print("  StarrLang Test Suite")
print("=" * 50)

for filename, description in TESTS:
    path = os.path.join(root, "tests", filename)
    result = subprocess.run(
        [sys.executable, os.path.join(root, "compiler.py"), path],
        capture_output=True, text=True
    )
    status = "PASS" if result.returncode == 0 else "FAIL"
    if status == "PASS":
        passed += 1
    print(f"  [{status}]  {description}")
    if result.returncode != 0:
        print(f"         {result.stderr.strip()[:120]}")

print("=" * 50)
print(f"  Results: {passed}/{len(TESTS)} passed")
print("=" * 50)
sys.exit(0 if passed == len(TESTS) else 1)
