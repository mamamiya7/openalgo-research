"""Read source structure with Graphify's own file parsers, never import the scanned files.

Executed in the isolated Graphify interpreter. Only bounded, explicitly selected
files enter this process. Do not use Graphify's bulk updater on the shared graph.
"""

import ast
import json
import re
import sys
from pathlib import Path

from graphify import extract as parser

JS = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
SENSITIVE = re.compile(
    r"(?i)password|secret|bearer |api[_ -]?key|access[_ -]?token|private key|"
    r"https?://|[A-Za-z0-9_+/=-]{45,}|[\w.-]+@[\w.-]+\."
)


def architecture(path):
    """Capture markdown headings and the adjacent decision text, without code blocks."""
    lines = path.read_text("utf-8-sig").splitlines()
    result = []
    fence = None
    current = None
    for number, line in enumerate(lines, 1):
        clean = line.strip()
        if clean.startswith(("```", "~~~")):
            fence = None if fence == clean[:3] else fence or clean[:3]
            continue
        if fence:
            continue
        match = re.match(r"^#{1,6}\s+(.+)", line)
        if match:
            current = None
            if not SENSITIVE.search(line):
                current = {"label": match[1][:180], "location": f"L{number}", "description": ""}
                result.append(current)
        elif current and not SENSITIVE.search(line) and not line.startswith(("    ", "\t")):
            current["description"] = (current["description"] + " " + clean).strip()[:600]
        if len(result) >= 150:
            break
    return result


def inspect(path):
    """Return identifiers and directed references only. Omit comments and front matter."""
    if path.suffix.lower() == ".md":
        return {"sections": architecture(path)}
    if path.suffix.lower() == ".py":
        # Tree-sitter tolerates partial writes. Reject unfinished Python generations.
        ast.parse(path.read_bytes())
        data = parser.extract_python(path)
    elif path.suffix.lower() in JS:
        data = parser.extract_js(path)
    else:
        return {}
    module = parser._file_node_id(path)
    nodes = [n for n in data["nodes"] if n.get("file_type") == "code"]
    file_id = next((n["id"] for n in nodes if n.get("label") == path.name), None)
    if not file_id and path.stat().st_size:
        raise ValueError("Missing Graphify file node")
    # JS resolvers may return an absolute module name. Only connect it to a
    # known source within this root, never to a similarly named external package.
    prefix = re.sub(r"[^a-z0-9]+", "_", str(Path.cwd()).lower()).strip("_") + "_"

    def target(key):
        if key == file_id:
            return module
        if key.startswith(prefix):
            return re.sub(r"_(js|ts|tsx|jsx|mjs|cjs)$", "", key[len(prefix) :])
        return key

    return {
        "module": module,
        "symbols": [
            (n["id"], n["label"][:180], n.get("source_location", "L1"))
            for n in nodes
            if n["id"] != file_id and not SENSITIVE.search(n["label"])
        ],
        "links": [
            (
                target(e["source"]),
                target(e["target"]),
                e["relation"],
                e.get("source_location", "L1"),
                e.get("confidence", "EXTRACTED"),
            )
            for e in data["edges"]
            if e["relation"] != "rationale_for"
        ],
    }


def main():
    result = {}
    for name in json.load(sys.stdin):
        path = Path(name)
        if (
            path.is_absolute()
            or ".." in path.parts
            or not path.resolve().is_relative_to(Path.cwd())
        ):
            raise ValueError("Invalid source path")
        try:
            result[name] = inspect(path)
        except (SyntaxError, UnicodeError, ValueError, OSError, RecursionError) as exc:
            result[name] = {"error": type(exc).__name__}
    print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    main()
