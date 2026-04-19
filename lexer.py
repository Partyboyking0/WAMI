"""
lexer.py — Tokenizer for the mini compiler language.

Converts raw source code into a flat list of (TOKEN_TYPE, value) pairs.
Order of TOKEN_SPEC matters: 'print' must be matched before 'ID'.
"""

import re

# Order matters: PRINT before ID, to avoid treating 'print' as an identifier
TOKEN_SPEC = [
    ("PRINT",  r"print"),          # keyword
    ("NUMBER", r"\d+"),            # integer literals
    ("ID",     r"[a-zA-Z_]\w*"),   # variable names
    ("PLUS",   r"\+"),             # addition operator
    ("MUL",    r"\*"),             # multiplication operator
    ("EQ",     r"="),              # assignment operator
    ("SKIP",   r"[ \t\n]+"),       # whitespace (ignored)
    ("UNKNOWN",r"."),              # catch-all for bad chars
]

# Build one big regex pattern: (?P<PRINT>print)|(?P<NUMBER>\d+)|...
MASTER_PATTERN = re.compile(
    "|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKEN_SPEC)
)


def tokenize(code: str) -> list[tuple[str, str]]:
    """
    Tokenize source code string into a list of (type, value) tuples.

    Args:
        code: Raw source code as a string.

    Returns:
        List of (token_type, value) pairs, whitespace excluded.

    Raises:
        SyntaxError: If an unexpected character is encountered.

    Example:
        >>> tokenize("x = 5 + 3")
        [('ID', 'x'), ('EQ', '='), ('NUMBER', '5'), ('PLUS', '+'), ('NUMBER', '3')]
    """
    tokens = []
    for match in MASTER_PATTERN.finditer(code):
        kind  = match.lastgroup
        value = match.group()

        if kind == "SKIP":
            continue  # whitespace → skip
        elif kind == "UNKNOWN":
            raise SyntaxError(f"Unexpected character: {value!r}")
        else:
            tokens.append((kind, value))

    return tokens


# ── Quick self-test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    sample = "x = 5 + 3\ny = x * 2\nprint y"
    result = tokenize(sample)
    print("Tokens:")
    for tok in result:
        print(f"  {tok}")
