"""Collect the local countermodel search and its dependencies into one Python module."""

import argparse
import ast
from pathlib import Path

ENTRY_POINTS = {
    "false_model_search_detailed",
    "make_false_code",
    "make_false_formula_code",
    "parse_equation",
    "residue_ray_countermodel_attempt",
    "term_to_str",
}
TEMPLATE = Path(__file__).with_name("false_stage_template.py.txt")
DEFAULT_SOLVER = Path(__file__).resolve().parents[4] / "baby_solver.py"


def assigned_names(node):
    if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
        return [node.name]
    if isinstance(node, ast.Assign):
        return [target.id for target in node.targets if isinstance(target, ast.Name)]
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return [node.target.id]
    return []


def extract(source):
    tree = ast.parse(source)
    definitions = {name: node for node in tree.body for name in assigned_names(node)}
    missing = ENTRY_POINTS - definitions.keys()
    if missing:
        raise ValueError("solver is missing entry points: " + ", ".join(sorted(missing)))
    wanted = set()
    pending = list(ENTRY_POINTS)
    while pending:
        name = pending.pop()
        if name in wanted:
            continue
        wanted.add(name)
        for ref in ast.walk(definitions[name]):
            if isinstance(ref, ast.Name) and isinstance(ref.ctx, ast.Load) and ref.id in definitions:
                pending.append(ref.id)

    lines = source.splitlines(keepends=True)
    parts = ['"""Countermodel search extracted from the public SAIR solver."""\n']
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)) or wanted.intersection(assigned_names(node)):
            decorators = getattr(node, "decorator_list", [])
            first = min([node.lineno] + [item.lineno for item in decorators])
            parts.append("".join(lines[first - 1:node.end_lineno]))
    parts.append(TEMPLATE.read_text(encoding="utf-8"))
    result = "\n".join(parts)
    compile(result, "<extracted countermodel stage>", "exec")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new Python file to write")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOLVER, help="public packed solver source")
    args = parser.parse_args()
    result = extract(args.source.read_text(encoding="utf-8"))
    with args.output.open("x", encoding="utf-8") as output:
        output.write(result)


if __name__ == "__main__":
    main()
