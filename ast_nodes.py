"""
ast_nodes.py — Abstract Syntax Tree node definitions.

Each class represents one kind of construct in our language.
The parser builds a tree of these nodes; later phases walk it.
"""


class Number:
    """A literal integer constant, e.g. 42."""

    def __init__(self, value: str | int):
        self.value = int(value)

    def __repr__(self):
        return f"Number({self.value})"


class VarRef:
    """A reference to a variable by name, e.g. x in `y = x * 2`."""

    def __init__(self, name: str):
        self.name = name

    def __repr__(self):
        return f"VarRef({self.name!r})"


class BinOp:
    """A binary operation: left OP right, where OP is '+' or '*'."""

    def __init__(self, left, op: str, right):
        self.left  = left
        self.op    = op
        self.right = right

    def __repr__(self):
        return f"BinOp({self.left!r}, {self.op!r}, {self.right!r})"


class Assign:
    """Variable assignment: name = expr."""

    def __init__(self, name: str, expr):
        self.name = name
        self.expr = expr

    def __repr__(self):
        return f"Assign({self.name!r}, {self.expr!r})"


class PrintStmt:
    """Print statement: print expr."""

    def __init__(self, expr):
        self.expr = expr

    def __repr__(self):
        return f"PrintStmt({self.expr!r})"
