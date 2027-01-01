"""Lance les tests locaux et écrit le bilan dans le résumé GitHub Actions."""
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITES = (
    ("Catalogue, SQL et gouvernance", "tests", "test*.py", 9),
    ("Site et captures", "tests", "test_site.py", 6),
    ("Glue et lineage", "glue_vues", "tests_vues.py", 7),
    ("QuickSight SPICE", "quick_spice", "tests.py", 10),
    ("Sécurité de publication", "tests", "test_publication_rh.py", 5),
)


def cases(suite):
    for obj in suite:
        if isinstance(obj, unittest.TestSuite):
            yield from cases(obj)
        else:
            yield obj


def main():
    os.chdir(ROOT)
    os.environ["AWS_EC2_METADATA_DISABLED"] = "true"
    sys.path.insert(0, str(ROOT))
    report = ["## Tests RH", "", "| Suite | Minimum | Exécutés | État |",
              "|---|---:|---:|---|"]
    success, total, seen = True, 0, set()
    for title, directory, pattern, minimum in SUITES:
        print("\n" + title, flush=True)
        count, ok = 0, False
        try:
            suite = unittest.TestLoader().discover(str(ROOT / directory), pattern=pattern)
            items = list(cases(suite))
            if title == SUITES[0][0]:
                items = [t for t in items if type(t).__module__ not in ("test_publication_rh", "test_site")]
            ids = {t.id() for t in items}
            if ids & seen or len(ids) != len(items):
                raise ValueError("Test en double")
            seen.update(ids)
            result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(items))
            count = result.testsRun
            ok = result.wasSuccessful() and not result.skipped and not result.expectedFailures and count >= minimum
        except Exception as exc:
            print(type(exc).__name__, str(exc), file=sys.stderr)
        success &= ok
        total += count
        report.append(f"| {title} | {minimum} | {count} | {'OK' if ok else 'ÉCHEC'} |")
    report.append(f"| **Total** | **{sum(x[3] for x in SUITES)}** | **{total}** | **{'OK' if success else 'ÉCHEC'}** |")
    text = "\n".join(report) + "\n"
    print(text)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as file:
            file.write(text)
    return int(not success)


if __name__ == "__main__":
    sys.exit(main())
