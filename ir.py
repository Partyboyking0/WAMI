"""
ir.py — Intermediate Representation (IR) generator.

Walks the AST and emits a flat list of 3-address-code instructions.
Each instruction is a plain string, e.g.:
    "t1 = 5"
    "t2 = 3"
    "t3 = t1 + t2"
    "x = t3"
    "print x"

This IR sits between the high-level AST and the low-level WAT codegen,
making it easy to add optimisation passes in between.
"""

from ast_nodes import Number, VarRef, BinOp, Assign, PrintStmt

_temp_count = 0  # module-level counter for temporaries


def reset():
    """Reset the temporary counter (useful between test runs)."""
    global _temp_count
    _temp_count = 0


def _new_temp() -> str:
    """Return a fresh temporary name: t1, t2, t3, …"""
    global _temp_count
    _temp_count += 1
    return f"t{_temp_count}"


def _emit_expr(node, ir: list[str]) -> str:
    """
    Recursively emit IR for an expression node.

    Returns the name (temporary or variable) that holds the result.
    """
    if isinstance(node, Number):
        t = _new_temp()
        ir.append(f"{t} = {node.value}")
        return t

    if isinstance(node, VarRef):
        # Variable reference — just return its name; no new instruction needed
        return node.name

    if isinstance(node, BinOp):
        left_name  = _emit_expr(node.left,  ir)
        right_name = _emit_expr(node.right, ir)
        t = _new_temp()
        ir.append(f"{t} = {left_name} {node.op} {right_name}")
        return t

    raise TypeError(f"Unknown AST node in IR generation: {type(node).__name__}")


def generate_ir(stmts: list) -> list[str]:
    """
    Generate a complete list of IR instructions from a list of AST statements.

    Args:
        stmts: Output of parser.parse() — list of Assign / PrintStmt nodes.

    Returns:
        List of IR instruction strings.

    Example output for "x = 5 + 3 / y = x * 2 / print y":
        ['t1 = 5', 't2 = 3', 't3 = t1 + t2', 'x = t3',
         't4 = x', 't5 = 2', 't6 = t4 * t5', 'y = t6',
         'print y']
    """
    reset()
    ir: list[str] = []

    for stmt in stmts:
        if isinstance(stmt, Assign):
            result = _emit_expr(stmt.expr, ir)
            ir.append(f"{stmt.name} = {result}")

        elif isinstance(stmt, PrintStmt):
            result = _emit_expr(stmt.expr, ir)
            ir.append(f"print {result}")

        else:
            raise TypeError(f"Unknown statement type: {type(stmt).__name__}")

    return ir


# ── Quick self-test ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    from lexer  import tokenize
    from parser import parse

    src  = "x = 5 + 3\ny = x * 2\nprint y"
    ir   = generate_ir(parse(tokenize(src)))

    print("IR Instructions:")
    for i, line in enumerate(ir, 1):
        print(f"  {i:02d}:  {line}")
