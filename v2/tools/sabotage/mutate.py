"""Enumerate single AST edits in stable file and tree order."""

import ast
from copy import copy

PAIRS = [(ast.Lt, ast.LtE), (ast.Gt, ast.GtE), (ast.Eq, ast.NotEq),
         (ast.Add, ast.Sub), (ast.Mult, ast.Div), (ast.And, ast.Or)]
SWAP = dict(PAIRS + [(b, a) for a, b in PAIRS])


def changes(node):
    if isinstance(node, ast.Compare):
        for i, op in enumerate(node.ops):
            if type(op) in SWAP:
                other = copy(node)
                other.ops = node.ops.copy()
                other.ops[i] = SWAP[type(op)]()
                yield f"comparison {i + 1}", other
    elif isinstance(node, (ast.BinOp, ast.BoolOp, ast.AugAssign)) and type(node.op) in SWAP:
        other = copy(node)
        other.op = SWAP[type(node.op)]()
        yield type(node.op).__name__, other
    elif isinstance(node, ast.Constant) and type(node.value) in (int, float):
        yield "increment", ast.Constant(node.value + 1)
        if node.value:
            yield "negate", ast.Constant(-node.value)
    elif isinstance(node, ast.Return) and node.value is not None:
        yield "return None", ast.Return(value=ast.Constant(None))
    elif isinstance(node, ast.Raise):
        yield "remove raise", ast.Pass()


def mutations(path):
    source = path.read_bytes()
    starts = [0]
    for line in source.splitlines(keepends=True):
        starts.append(starts[-1] + len(line))
    for node in ast.walk(ast.parse(source)):
        for rule, replacement in changes(node):
            # AST columns are byte offsets. Preserve surrounding text and precedence.
            start = starts[node.lineno - 1] + node.col_offset
            end = starts[node.end_lineno - 1] + node.end_col_offset
            after = ast.unparse(replacement)
            edit = f"({after})" if isinstance(node, ast.expr) else after
            info = {"line": node.lineno, "column": node.col_offset, "mutation": rule,
                    "before": source[start:end].decode(), "after": after}
            yield info, source[:start] + edit.encode() + source[end:]
