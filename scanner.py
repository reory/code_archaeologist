import ast
import json
import logging
from pathlib import Path
from typing import Any

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("Archaeologist")

DEFAULT_SKIP_DIRS = frozenset({"venv", ".git", "__pycache__", "tests"})

EMBEDDED_CONFIG_JSON = """
{
    "ignore_functions": [
        "__init__",
        "__repr__",
        "__str__",
        "__enter__",
        "__exit__",
    ],
    "ignore_dirs": [
        ".venv",
        "venv",
        "env",
        "ENV",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
        "build",
        "dist",
        "eggs",
        ".eggs",
        ".git",
        ".vscode",
        ".idea"
    ]
}
"""


class ArchaeologistScanner:
    """Analyse Python projects for potentially unused functions."""

    def __init__(
        self,
        ignore_functions: set[str] | None = None,
        ignore_dirs: set[str] | None = None,
    ) -> None:

        self.definitions: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {}
        self.calls: set[str] = set()
        self.file_map: dict[str, str] = {}
        self._defn_counter: int = 0
        self.ignore_functions: set[str] = set(ignore_functions or ())
        self.skip_dirs: frozenset[str] = DEFAULT_SKIP_DIRS | frozenset(
            ignore_dirs or ()
        )
        self.load_embedded_config()


    def load_embedded_config(self) -> None:
        """Load ignore rules from the JSON string embedded inside scanner.py."""

        try:
            data = json.loads(EMBEDDED_CONFIG_JSON)
        except json.JSONDecodeError as exc:
            logger.warning("Could not read parse embedded JSON config: %s", exc)
            return

        if not isinstance(data, dict):
            logger.warning("Ignoring invalid embedded JSON config format.")
            return

        raw_funcs = data.get("ignore_functions", [])
        if isinstance(raw_funcs, list):
            self.ignore_functions.update(
                item for item in raw_funcs if isinstance(item, str)
            )

        raw_dirs = data.get("ignore_dirs", [])
        if isinstance(raw_dirs, list):
            extra_dirs = {item for item in raw_dirs if isinstance(item, str)}
            self.skip_dirs = self.skip_dirs | extra_dirs


    def scan_file(self, filepath: Path) -> None:
        """Parse a Python file and record function definitions and call names."""

        file_str = str(filepath)
        try:
            source = filepath.read_text(encoding="utf-8")
            # Convert source code into tree for structural inspection
            tree = ast.parse(source, filename=file_str)
        except (SyntaxError, UnicodeDecodeError, OSError, ValueError) as exc:
            logger.error("Excavation failed %s: %s", file_str, exc)
            return

        for node in ast.walk(tree):
            # Capture function definitions
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self._defn_counter += 1
                # Create a unique key using file path, line number, counter, and name
                unique_id = (
                    f"{file_str}:{node.lineno}:{self._defn_counter}:{node.name}"
                )
                self.definitions[unique_id] = node
                self.file_map[unique_id] = file_str
            # Capture function calls (local and method chaining)
            elif isinstance(node, ast.Call):
                # Standard calls: func()
                if isinstance(node.func, ast.Name):
                    self.calls.add(node.func.id)
                # Chained calls: obj.method()
                elif isinstance(node.func, ast.Attribute):
                    self.calls.add(node.func.attr)

        # Detailed trace
        logger.debug("Successfully excavated %s", file_str)


    def calculate_confidence(
        self, name: str, node: ast.FunctionDef | ast.AsyncFunctionDef
    ) -> int:
        """Assign a confidence score (0-100) that the code is 'Dead'.

        Lower scores indicate lower likelihood of being dead code; 0 means protected.
        """

        if name in self.ignore_functions:
            return 0

        # The Decorator Rule (Framework entry points)
        # Covers Flask, Django, FastAPI, Celery, etc.
        if node.decorator_list:
            return 0  # 0% chance it's dead; decorators mean it's an entry point

        # Usage Check
        if name in self.calls:
            return 0  # Definitely in use

        score = 100

        # Interface Inference (React-like or standard Dunders)
        # Component-style names (Capitalised) or Python internals
        if name.startswith("__") or (bool(name) and name[0].isupper()):
            score -= 60
        elif name.startswith("_"):
            score += 10

        # Return the final result between 0 and 100 for consistent scoring
        return min(max(score, 0), 100)


    def run(self, directory: str | Path) -> list[dict[str, Any]]:
        """Scan a directory tree and return a sorted dead-code report."""

        root_path = Path(directory)

        # Log the start of the process
        logger.info("Surveying Site: %s", root_path.resolve())

        # Look through the directory tree to locate all source files
        for current_root, dirnames, filenames in root_path.walk():
            # Prune skipped directory segments in-place for cleaner traversal
            dirnames[:] = [d for d in dirnames if d not in self.skip_dirs]
            if any(part in self.skip_dirs for part in current_root.parts):
                continue

            for filename in sorted(filenames):
                if filename.endswith(".py"):
                    self.scan_file(current_root / filename)

        # Initialise an empty list to store the findings for the final summary
        report: list[dict[str, Any]] = []

        # Use unique_id to iterate through definitions
        for unique_id, node in self.definitions.items():
            name = node.name

            # Assign a probability score based on naming patterns and framework usage
            dead_confidence = self.calculate_confidence(name, node)

            if dead_confidence > 0:
                report.append(
                    {
                        "function": name,
                        "line": node.lineno,
                        "file": self.file_map[unique_id],
                        "dead_confidence": f"{dead_confidence}%",
                    }
                )

        # Sort by most likely to be 'dead'
        return sorted(
            report,
            key=lambda item: (
                int(item["dead_confidence"].rstrip("%")),
                item["file"],
                item["line"],
            ),
            reverse=True,
        )


    def save_report(
        self,
        report: list[dict[str, Any]],
        filename: str | Path = "archaeology_report.json",
    ) -> None:
        """Write the analysis report to a JSON file."""

        out_path = Path(filename)
        with out_path.open("w", encoding="utf-8") as handle:
            json.dump(report, handle, indent=4)
        # Confirm the report has been stored.
        logger.info(" ✅ Site Report saved to: %s", out_path.resolve())


if __name__ == "__main__":
    scanner = ArchaeologistScanner()

    # Start the Action of scanner.py
    logger.info("🕵🏽 Starting site excavation..")

    # Execute the scan from the current root to map the entire project geography
    results = scanner.run(".")

    # Format and display the findings in a structured table
    print(f"🕵🏽SITE REPORT: {len(results)} potential artifacts found.\n")
    print(f"{'CONFIDENCE':<12} | {'FUNCTION':<25} | {'LOCATION'}")
    print("-" * 85)

    # Display each discovered artifact to the console for real-time review
    for finding in results:
        loc_with_line = f"{finding['file']}:{finding['line']}"
        # Truncate for a clean UI
        location = (
            (loc_with_line[:48] + "..")
            if len(loc_with_line) > 50
            else loc_with_line
        )
        print(
            f"{finding['dead_confidence']:<12} | {finding['function']:<25} | {location}"
        )

    print("_" * 85)  # Closing line for the table

    # Log the end of the transition
    logger.info("Excavation complete. Archiving results..")

    # Save the report to a JSON file.
    scanner.save_report(results)