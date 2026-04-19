"""
parser.py — Recursive-descent parser.

Consumes a flat token list (from lexer.py) and produces a list of
AST statement nodes (from ast_nodes.py).

Grammar (simplified):
    program  → stmt*
    stmt     → PRINT expr
             | ID EQ expr
    expr     → term (PLUS term)*
    term     → term_base (MUL term_base)*
    term_base → NUMBER | ID
"""

from ast_nodes import Number, VarRef, BinOp, Assign, PrintStmt


class ParseError(Exception):
    pass


def parse(tokens: list[tuple[str, str]]) -> list:
    """
    Parse a token list into a list of AST statement nodes.

    Args:
        tokens: Output of lexer.tokenize().

    Returns:
        List of Assign / PrintStmt nodes.

    Raises:
        ParseError: On unexpected tokens or premature end of input.
    """
    pos = 0  # current cursor into tokens[]

    # ── Helpers ─────────────────────────────────────────────────────────────

    def peek() -> tuple[str, str] | None:
        """Return the current token without consuming it, or None if EOF."""
        return tokens[pos] if pos < len(tokens) else None

    def consume(expected_type: str | None = None) -> tuple[str, str]:
        """Consume and return the current token, optionally checking its type."""
        nonlocal pos
        if pos >= len(tokens):
            raise ParseError(f"Unexpected end of input (expected {expected_type})")
        tok = tokens[pos]
        if expected_type and tok[0] != expected_type:
            raise ParseError(
                f"Expected {expected_type!r} but got {tok[0]!r} ({tok[1]!r})"
            )
        pos += 1
        return tok

    # ── Grammar rules ────────────────────────────────────────────────────────

    def parse_term_base():
        """term_base → NUMBER | ID"""
        tok = consume()
        if tok[0] == "NUMBER":
            return Number(tok[1])
        elif tok[0] == "ID":
            return VarRef(tok[1])
        else:
            raise ParseError(f"Expected a number or identifier, got {tok!r}")

    def parse_term():
        """term → term_base (MUL term_base)*"""
        left = parse_term_base()
        while peek() and peek()[0] == "MUL":
            consume("MUL")
            right = parse_term_base()
            left  = BinOp(left, "*", right)
        return left

    def parse_expr():
        """expr → term (PLUS term)*"""
        left = parse_term()
        while peek() and peek()[0] == "PLUS":
            consume("PLUS")
            right = parse_term()
            left  = BinOp(left, "+", right)
        return left

    def parse_stmt():
        """stmt → PRINT expr | ID EQ expr"""
        tok = peek()
        if tok is None:
            raise ParseError("Expected a statement but reached end of input")

        if tok[0] == "PRINT":
            consume("PRINT")
            expr = parse_expr()
            return PrintStmt(expr)

        elif tok[0] == "ID":
            name_tok = consume("ID")
            consume("EQ")
            expr = parse_expr()
            return Assign(name_tok[1], expr)

        else:
            raise ParseError(f"Unexpected token at start of statement: {tok!r}")

    # ── Entry point ──────────────────────────────────────────────────────────

    stmts = []
    while pos < len(tokens):
        stmts.append(parse_stmt())
    return stmts


# ── Quick self-test ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    from lexer import tokenize

    src = "x = 5 + 3\ny = x * 2\nprint y"
    toks = tokenize(src)
    tree = parse(toks)

    print("AST:")
    for node in tree:
        print(f"  {node!r}")
