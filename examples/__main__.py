"""Run each chapter with its own interpreter and report failed assertions."""

from pathlib import Path
import subprocess
import sys


def main() -> int:
    if sys.version_info < (3, 13):
        print("These examples require Python 3.13 or later.", file=sys.stderr)
        return 2
    if not __debug__:
        print("Run without -O or PYTHONOPTIMIZE to enable assertions.", file=sys.stderr)
        return 2

    directory = Path(__file__).resolve().parent
    chapters = sorted(directory.glob("ch[0-9][0-9]_*.py"))
    failures = []
    for chapter in chapters:
        module = f"examples.{chapter.stem}"
        print(f"\n>>> {module}", flush=True)
        result = subprocess.run([sys.executable, "-m", module], cwd=directory.parent)
        if result.returncode:
            failures.append(module)

    if failures:
        print(f"Failed: {', '.join(failures)}", file=sys.stderr)
        return 1
    print(f"\n{len(chapters)} chapters passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
