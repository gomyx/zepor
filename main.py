#!/usr/bin/env python3
"""zepor: Builds the import graph of the folder a Python file sits in and reports each import in that file that leads back to it.

Usage: python3 main.py [--json] [--quiet] [--max N] FILE [FILE ...]
Exit status: 0 nothing found, 1 findings, 2 a file could not be read.
MIT License. See LICENSE.
"""
import argparse
import json
import os
import sys

import ast
from collections import deque

SKIP_DIRS = {"__pycache__", "node_modules", "venv", ".venv", "build", "dist"}


def _imports(tree, mod, is_pkg):
    """Yield (line, [candidate module names]) for imports that run at import time."""
    def walk(node):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                continue
            if isinstance(child, ast.If) and "TYPE_CHECKING" in ast.unparse(child.test):
                for x in child.orelse:
                    yield from walk(ast.Module(body=[x], type_ignores=[]))
                continue
            if isinstance(child, ast.Import):
                for a in child.names:
                    parts = a.name.split(".")
                    yield child.lineno, [".".join(parts[:i]) for i in range(len(parts), 0, -1)]
            elif isinstance(child, ast.ImportFrom):
                if child.level:
                    pkg = mod.split(".") if is_pkg else mod.split(".")[:-1]
                    pkg = pkg[:len(pkg) - (child.level - 1)]
                    src = ".".join(pkg + ([child.module] if child.module else []))
                else:
                    src = child.module or ""
                for a in child.names:
                    yield child.lineno, [f"{src}.{a.name}".lstrip("."), src]
            else:
                yield from walk(child)
    yield from walk(tree)


def check(text, base="."):
    """Return (line, message) for imports in this file that lead back to it."""
    try:
        tree = ast.parse(text)
    except SyntaxError as e:
        return [(e.lineno or 1, f"cannot parse: {e.msg}")]
    mods, me = {}, None
    for root, dirs, files in os.walk(base):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        for f in sorted(files):
            if not f.endswith(".py"):
                continue
            path = os.path.join(root, f)
            rel = os.path.relpath(path, base)[:-3].replace(os.sep, ".")
            is_pkg = rel.endswith("__init__")
            name = rel[:-9].rstrip(".") if is_pkg else rel
            try:
                src = open(path, "rb").read().decode("utf-8")
                mods[name] = (ast.parse(src), is_pkg)
            except (OSError, UnicodeDecodeError, SyntaxError):
                continue
            if me is None and src == text:
                me = name
    if me is None:
        return []
    graph = {}
    for name, (t, is_pkg) in mods.items():
        graph[name] = []
        for line, cands in _imports(t, name, is_pkg):
            hit = next((c for c in cands if c in mods and c != name), None)
            if hit:
                graph[name].append((line, hit))
    out, done = [], set()
    for line, first in graph[me]:
        if first in done:
            continue
        done.add(first)
        prev, todo = {first: None}, deque([first])
        while todo and me not in prev:
            cur = todo.popleft()
            for _, nxt in graph.get(cur, []):
                if nxt not in prev:
                    prev[nxt] = cur
                    todo.append(nxt)
        if me in prev or first == me:
            path, cur = [me], prev.get(me)
            while cur is not None:
                path.append(cur)
                cur = prev[cur]
            out.append((line, "circular import: " + " -> ".join([me] + path[::-1][:-1] + [me])))
    return out



def main(argv=None):
    ap = argparse.ArgumentParser(prog="zepor", description="Builds the import graph of the folder a Python file sits in and reports each import in that file that leads back to it.")
    ap.add_argument("files", nargs="+", help="files to check ('-' reads standard input)")
    ap.add_argument("--json", action="store_true", help="print one JSON object per finding")
    ap.add_argument("--quiet", action="store_true", help="print nothing; only set the exit status")
    ap.add_argument("--max", type=int, default=0, metavar="N", help="stop after N findings (0 = no limit)")
    args = ap.parse_args(argv)
    total = 0
    for path in args.files:
        try:
            raw = sys.stdin.buffer.read() if path == "-" else open(path, "rb").read()
            text = raw.decode("utf-8")
        except (OSError, UnicodeDecodeError) as e:
            print(f"zepor: {path}: {e}", file=sys.stderr)
            return 2
        base = "." if path == "-" else os.path.dirname(path) or "."
        for line, message in sorted(check(text, base)):
            total += 1
            if not args.quiet:
                if args.json:
                    print(json.dumps({"file": path, "line": line, "message": message}))
                else:
                    print(f"{path}:{line}: {message}")
            if args.max and total >= args.max:
                return 1
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
