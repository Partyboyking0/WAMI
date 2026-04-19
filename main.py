"""
main.py — Top-level compiler driver.

Usage:
    python main.py                    # compiles program.txt → output.wat
    python main.py myfile.txt         # compiles a custom source file
    python main.py --show-tokens      # also dumps the token stream
    python main.py --show-ast         # also dumps the AST
    python main.py --show-ir          # also dumps the IR
    python main.py --all              # dumps everything

After running, convert to WASM with:
    wat2wasm output.wat -o output.wasm
Then run with Node:
    node run.js
"""

import sys
import os

from lexer   import tokenize
from parser  import parse
from ir      import generate_ir
from codegen import generate_wat


# ── Flags ─────────────────────────────────────────────────────────────────────

args        = sys.argv[1:]
show_tokens = "--show-tokens" in args or "--all" in args
show_ast    = "--show-ast"    in args or "--all" in args
show_ir     = "--show-ir"     in args or "--all" in args

# Source file: first positional argument not starting with --
source_file = next((a for a in args if not a.startswith("--")), "program.txt")
output_wat  = "output.wat"


# ── Read source ───────────────────────────────────────────────────────────────

if not os.path.exists(source_file):
    print(f"[error] Source file not found: {source_file}")
    sys.exit(1)

code = open(source_file).read()
print(f"[1/4] Reading source: {source_file}")
print("      " + "\n      ".join(code.strip().splitlines()))


# ── Stage 1: Lexing ───────────────────────────────────────────────────────────

print("\n[2/4] Lexing …")
tokens = tokenize(code)

if show_tokens:
    print("      Tokens:")
    for tok in tokens:
        print(f"        {tok}")


# ── Stage 2: Parsing ──────────────────────────────────────────────────────────

print("\n[3/4] Parsing …")
ast = parse(tokens)

if show_ast:
    print("      AST nodes:")
    for node in ast:
        print(f"        {node!r}")


# ── Stage 3: IR generation ────────────────────────────────────────────────────

print("\n[4/4] Generating IR & WAT …")
ir = generate_ir(ast)

if show_ir:
    print("      IR instructions:")
    for line in ir:
        print(f"        {line}")


# ── Stage 4: WAT code generation ─────────────────────────────────────────────

wat = generate_wat(ir)

with open(output_wat, "w") as f:
    f.write(wat)

print(f"\n✅  WAT written to: {output_wat}")
print(f"\nNext steps:")
print(f"  wat2wasm {output_wat} -o output.wasm   # requires WABT")
print(f"  node run.js                             # run with Node.js / WASI")
