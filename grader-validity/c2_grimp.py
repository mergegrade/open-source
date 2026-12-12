"""C2's other opinion for Python (C-PREREGISTRATION.md): grimp's import graph of each file's
top-level package, with TYPE_CHECKING imports excluded. A file is in a cycle when a module it
imports directly has an import chain back to it of at most 7 hops (8 files in all).

    <tools>/venv/bin/python -I c2_grimp.py <checkout> <file.py> ...   -> JSON {file: {cycle} | {error}}

grimp 3.21 in a venv outside the repository (`python3 -m venv venv && venv/bin/pip install grimp==3.21`).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import grimp

MAX_BACK = 7


def package_of(root: Path, rel: str) -> tuple[Path, str] | None:
    """(directory to put on sys.path, dotted module name), or None outside a package."""
    parts = Path(rel).with_suffix("").parts
    pkg_dir = (root / rel).parent
    if not (pkg_dir / "__init__.py").exists():
        return None
    top = pkg_dir
    while (top.parent / "__init__.py").exists():
        top = top.parent
    start = len(top.relative_to(root).parts) - 1
    names = list(parts[start:])
    if names[-1] == "__init__":
        names.pop()
    return top.parent, ".".join(names)


def verdict(graph: grimp.ImportGraph, module: str) -> dict[str, object]:
    """Whether `module` is on an import cycle of at most MAX_BACK + 1 modules."""
    if module not in graph.modules:
        return {"error": "module not in graph"}
    for other in graph.find_modules_directly_imported_by(module):
        chain = graph.find_shortest_chain(importer=other, imported=module)
        if chain is not None and len(chain) - 1 <= MAX_BACK:
            return {"cycle": True}
    return {"cycle": False}


def main() -> None:
    root = Path(sys.argv[1]).resolve()
    graphs: dict[str, grimp.ImportGraph | str] = {}
    out: dict[str, dict[str, object]] = {}
    for rel in sys.argv[2:]:
        found = package_of(root, rel)
        if found is None:
            out[rel] = {"error": "not in a package"}
            continue
        path_root, module = found
        top = module.split(".")[0]
        key = f"{path_root}:{top}"
        if key not in graphs:
            sys.path.insert(0, str(path_root))
            try:
                graphs[key] = grimp.build_graph(top, include_external_packages=False, exclude_type_checking_imports=True, cache_dir=None)
            except Exception as err:  # grimp raises many kinds; any failure is category (e)
                graphs[key] = f"build failed: {err}"[:200]
            finally:
                sys.path.remove(str(path_root))
        graph = graphs[key]
        out[rel] = {"error": graph} if isinstance(graph, str) else verdict(graph, module)
    json.dump(out, sys.stdout)


if __name__ == "__main__":
    main()
