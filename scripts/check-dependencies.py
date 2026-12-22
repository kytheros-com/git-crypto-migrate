"""Inspect project source without importing it. See docs/development.md."""

import argparse
import ast
import sys
from collections import deque
from collections.abc import Iterator
from importlib.util import resolve_name
from pathlib import Path

ROOT = "git_crypto_migrate"
EXTERNAL = {"external_read", "external_write", "external_sign"}
PACKAGES = EXTERNAL | {
    "types", "primitives", "construction", "assurance", "authorization",
    "attestation", "remediation", "composition", "cli",
}
FOUNDATIONS = {"types", "primitives"}
FORBIDDEN = {
    "types": PACKAGES - {"types"},
    "primitives": PACKAGES - FOUNDATIONS,
    **{name: PACKAGES - FOUNDATIONS - {name} for name in EXTERNAL},
    "construction": {"assurance"},
    "assurance": {"construction", "external_sign", "external_write"},
}
REVIEW = {
    "__import__", "import_module", "exec", "eval", "getattr", "setattr",
    "globals", "locals", "vars", "register", "entry_points", "load_module",
    "exec_module", "spec_from_file_location", "run_module", "run_path",
}


def discover(src: Path) -> dict[str, Path]:
    if src.is_symlink():
        raise ValueError(f"unsupported symlink {src}")
    modules = {}
    for directory, folders, files in src.walk(on_error=raise_walk_error):
        for name in folders + files:
            file = directory / name
            if file.is_symlink():
                raise ValueError(f"unsupported symlink {file}")
        for name in files:
            file = directory / name
            if file.suffix != ".py":
                continue
            if not file.is_file():
                raise ValueError(f"unsupported non-regular source {file}")
            parts = file.relative_to(src).with_suffix("").parts
            if parts[-1] == "__init__":
                parts = parts[:-1]
            if (not parts or parts[0] != ROOT or
                    any(not part.isidentifier() for part in parts) or
                    (len(parts) > 1 and parts[1] not in PACKAGES)):
                raise ValueError(f"unclassified source {file}")
            module = ".".join(parts)
            if module in modules:
                raise ValueError(f"duplicate module {module}")
            modules[module] = file
    required = {ROOT} | {f"{ROOT}.{name}" for name in PACKAGES}
    required.update(name.rpartition(".")[0] for name in modules if name != ROOT)
    for name in sorted(required):
        if name not in modules or modules[name].name != "__init__.py":
            raise ValueError(f"missing package {name}")
    return modules


def raise_walk_error(error: OSError) -> None:
    raise error


def dependencies(module: str, modules: dict[str, Path]) -> set[str]:
    file = modules[module]
    parent = module.rpartition(".")[0]
    package = module if file.name == "__init__.py" else parent
    edges = {parent} if parent else set()
    source = file.read_bytes()
    tree = ast.parse(source, filename=str(file))
    compile(source, str(file), "exec")
    for node in ast.walk(tree):
        where = f"{file}:{getattr(node, 'lineno', 0)}"
        if (
            (isinstance(node, ast.Name) and node.id in REVIEW)
            or (isinstance(node, ast.Attribute) and node.attr in REVIEW)
            or (isinstance(node, ast.alias) and node.name in REVIEW)
        ):
            raise ValueError(f"{where} unsupported loading/reflection/registration")
        if isinstance(node, ast.Import):
            targets = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = resolve_name("." * node.level + (node.module or ""), package)
            targets = [base]
            for alias in node.names:
                if alias.name == "*":
                    raise ValueError(f"{where} unsupported wildcard")
                child = f"{base}.{alias.name}"
                if child in modules:
                    targets.append(child)
        else:
            continue
        for target in targets:
            if target.split(".")[0] == ROOT:
                if target not in modules:
                    raise ValueError(f"{where} unknown module {target}")
                edges.add(target)
    return edges


def family(module: str) -> str:
    return module.partition(".")[2].partition(".")[0]


def violations(graph: dict[str, set[str]]) -> Iterator[str]:
    """Report a shortest witness for every forbidden reachable module."""
    for start in sorted(graph):
        forbidden = FORBIDDEN.get(family(start), set())
        if start == f"{ROOT}.composition.verify":
            forbidden = {"external_sign", "external_write"}
        if not forbidden:
            continue
        seen = {start}
        queue = deque([[start]])
        while queue:
            path = queue.popleft()
            for target in sorted(graph[path[-1]] - seen):
                seen.add(target)
                route = path + [target]
                if family(target) in forbidden:
                    yield " -> ".join(route)
                queue.append(route)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src", type=Path, default=Path(__file__).resolve().parents[1] / "src")
    args = parser.parse_args()
    try:
        modules = discover(args.src)
        graph = {name: dependencies(name, modules) for name in sorted(modules)}
    except (OSError, ValueError, SyntaxError, ImportError, TypeError) as error:
        print(f"incomplete: {type(error).__name__}: {error}", file=sys.stderr)
        return 2
    for name in graph:
        print(f"checked {name}")
    failures = list(violations(graph))
    for route in failures:
        print(f"forbidden: {route}", file=sys.stderr)
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
