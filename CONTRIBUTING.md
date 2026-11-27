# 🤝 Contributing to Code Archaeologist

Thank you for wanting to contribute to **Code Archaeologist**.

---

## 📜 The Golden Rules

- **Standard Library Only:** No external third-party dependencies. `scanner.py` must remain a single, self-contained `.py` file running on a standard Python installation.
- **Human-in-the-Loop:** Features should help developers review potential dead code and make informed decisions, not automate code deletion.
- **Zero Footprint:** Keep analysis read-only on target codebases using `ast.parse()` without modifying scanned source files.
- **No Feature Creep:** Stay focused on the single-script workflow and realistic roadmap scope.

---

## ⚙️ How to Contribute

- **Bug Fixes:** Fix AST parsing edge cases, path/traversal issues, or scoring bugs while keeping the single-file design intact.
- **Patterns & Configuration:** Improve naming or decorator heuristics, or refine how `EMBEDDED_CONFIG_JSON` handles ignores cleanly.
- **Roadmap Items:** Check the **Roadmap Features** section in `README.md` for planned, scoped improvements (CLI path/output options, `ignore_files` patterns, and `--min-confidence` filtering).

---

## 🚀 Submission Process

1. Fork the repository and create a feature branch (`git checkout -b feature/your-change`).
2. Keep changes formatted and lint-clean (e.g., `ruff check` and `ruff format`) and run your tests (`pytest`) if applicable.
3. Open a Pull Request explaining the change and how it fits the human-controlled, single-script workflow.

---

- **Built by Roy Peters** 😊
- Keeping code human-controlled, one artifact at a time.