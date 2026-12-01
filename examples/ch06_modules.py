"""在临时目录里观察导入、模块入口和独立的包目录。"""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import venv


def python_output(*arguments: str, cwd: Path, executable: Path | str = sys.executable) -> str:
    result = subprocess.run(
        [str(executable), "-E", "-s", *arguments],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return result.stdout.strip()


def module_cache() -> None:
    with TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "review_registry.py").write_text(
            'print("initializing")\nhandlers = []\n', encoding="utf-8"
        )
        script = (
            "import review_registry as first\n"
            "first.handlers.append('health')\n"
            "import review_registry as second\n"
            "print(first is second, second.handlers)\n"
        )
        first_process = python_output("-c", script, cwd=root)
        next_process = python_output("-c", "import review_registry", cwd=root)
    assert first_process.splitlines() == ["initializing", "True ['health']"]
    assert next_process == "initializing"
    print("import: one initialization per process, shared handlers=['health']")


def package_entry_point() -> None:
    with TemporaryDirectory() as directory:
        root = Path(directory)
        package = root / "review_billing"
        package.mkdir()
        (package / "__init__.py").write_text("", encoding="utf-8")
        (package / "totals.py").write_text(
            "def total(amounts):\n    return sum(amounts)\n", encoding="utf-8"
        )
        (package / "cli.py").write_text(
            "import sys\n"
            "from .totals import total\n"
            "def main():\n"
            "    print(total(int(value) for value in sys.argv[1:]))\n",
            encoding="utf-8",
        )
        (package / "__main__.py").write_text(
            "from .cli import main\nmain()\n", encoding="utf-8"
        )
        imported = python_output("-c", "import review_billing.cli", cwd=root)
        invoked = python_output("-m", "review_billing", "3", "5", cwd=root)
    assert imported == "" and invoked == "8"
    print(f"package: import silent, command total={invoked}")


def isolated_environment() -> None:
    with TemporaryDirectory() as directory:
        root = Path(directory)
        target = root / ".venv"
        venv.EnvBuilder(with_pip=False).create(target)
        python = target / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        probe = (
            "import json, sys, sysconfig\n"
            "from pathlib import Path\n"
            "prefix = Path(sys.prefix).resolve()\n"
            "packages = Path(sysconfig.get_path('purelib')).resolve()\n"
            "print(json.dumps([sys.prefix != sys.base_prefix, "
            "prefix == Path('.venv').resolve(), packages.is_relative_to(prefix)]))\n"
        )
        facts = json.loads(python_output("-c", probe, cwd=root, executable=python))
    assert facts == [True, True, True]
    print("venv: distinct prefix, packages inside .venv")


if __name__ == "__main__":
    module_cache()
    package_entry_point()
    isolated_environment()
