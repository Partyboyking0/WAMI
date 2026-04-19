# Mini Compiler — Complete Guide

A full compiler pipeline: **Custom Language → Tokens → AST → IR → WAT → WASM → Execution**

---

## Project Structure

```
mini-compiler/
├── lexer.py          Stage 1 — Tokenizer
├── ast_nodes.py      Stage 2 — AST node definitions
├── parser.py         Stage 3 — Recursive-descent parser
├── ir.py             Stage 4 — IR (3-address code) generator
├── codegen.py        Stage 5 — WAT code generator
├── main.py           Driver — runs all stages end-to-end
├── program.txt       Sample source program
├── run.js            Node.js runner (after wat2wasm)
├── test_compiler.py  27 unit tests (no dependencies)
└── output.wat        Generated output (created by main.py)
```

---

## Language Syntax

The compiler understands a tiny but real language with three constructs:

```
x = 5 + 3       ← assignment with expression
y = x * 2       ← assignment referencing a variable
print y         ← print statement
```

Supported operators: `+` (addition), `*` (multiplication)  
Supported values: integer literals, variable names

---

## How the Stages Connect

```
program.txt
    │
    ▼
[lexer.py]         tokenize(code)
    │              Returns: [('ID','x'), ('EQ','='), ('NUMBER','5'), ...]
    ▼
[parser.py]        parse(tokens)
    │              Returns: [Assign('x', BinOp(Number(5), '+', Number(3))), ...]
    │              Uses:    ast_nodes.py  (Number, VarRef, BinOp, Assign, PrintStmt)
    ▼
[ir.py]            generate_ir(ast_stmts)
    │              Returns: ['t1 = 5', 't2 = 3', 't3 = t1 + t2', 'x = t3', ...]
    ▼
[codegen.py]       generate_wat(ir_instructions)
    │              Returns: WAT source string
    ▼
output.wat
    │
    ▼ (wat2wasm — external tool, WABT)
output.wasm
    │
    ▼ (node run.js)
Printed output: 16
```

Each stage is independent — you can call any module directly for debugging.

---

## Setup (No external Python packages needed)

Python 3.10+ required (uses `match` patterns and `|` for type unions).

```bash
# Clone / copy the project, then:
cd mini-compiler
python --version    # should be 3.10+
```

That's it. No pip install. No venv required.

---

## Running the Compiler

### Basic run
```bash
python main.py
```
Compiles `program.txt` and writes `output.wat`.

### With debug output
```bash
python main.py --show-tokens    # print the token stream
python main.py --show-ast       # print the AST nodes
python main.py --show-ir        # print IR instructions
python main.py --all            # print everything
```

### Custom source file
```bash
python main.py myprogram.txt --all
```

### Example output of `python main.py --all`
```
[1/4] Reading source: program.txt
      x = 5 + 3
      y = x * 2
      print y

[2/4] Lexing …
      Tokens:
        ('ID', 'x')  ('EQ', '=')  ('NUMBER', '5')  ...

[3/4] Parsing …
      AST nodes:
        Assign('x', BinOp(Number(5), '+', Number(3)))
        Assign('y', BinOp(VarRef('x'), '*', Number(2)))
        PrintStmt(VarRef('y'))

[4/4] Generating IR & WAT …
      IR instructions:
        t1 = 5
        t2 = 3
        t3 = t1 + t2
        x = t3
        t4 = 2
        t5 = x * t4
        y = t5
        print y

✅  WAT written to: output.wat
```

---

## Running the Tests

```bash
python test_compiler.py
```

Expected output:
```
test_i32_add_present ... ok
test_i32_const_present ... ok
...
Ran 27 tests in 0.003s
OK
```

Tests cover every stage individually plus end-to-end:

| Test class     | What it tests                                    |
|----------------|--------------------------------------------------|
| TestLexer      | tokenize(), keyword vs ID, unknown chars, spaces |
| TestParser     | assignments, expressions, precedence, print      |
| TestIR         | 3-address instructions, + / * ops, print emit    |
| TestCodegen    | module wrapper, locals, i32.add/mul, call        |
| TestEndToEnd   | full pipeline doesn't crash, correct IR values   |

Run a single test class:
```bash
python -m pytest test_compiler.py::TestLexer -v
```

---

## Compiling to WASM and Running (Optional)

This step requires two external tools:

### 1. Install WABT (WebAssembly Binary Toolkit)

**macOS:**
```bash
brew install wabt
```

**Ubuntu / WSL:**
```bash
sudo apt install wabt
```

**Windows:**
Download from https://github.com/WebAssembly/wabt/releases

### 2. Convert WAT → WASM

```bash
wat2wasm output.wat -o output.wasm
```

### 3. Run with Node.js (v14+)

```bash
node run.js
```

Expected output:
```
Running output.wasm …
16
```

`16` is correct: `x = 5+3 = 8`, `y = 8*2 = 16`, `print y` → `16`.

---

## Testing Each Stage in Isolation

Each Python file has a `__main__` block. You can run any stage solo:

```bash
# Test just the lexer
python lexer.py

# Test just the parser (runs lexer internally)
python parser.py

# Test just IR generation
python ir.py

# Test just code generation (prints WAT to stdout)
python codegen.py
```

---

## Editing the Sample Program

Open `program.txt` and write any valid program:

```
a = 10
b = a * 3 + 5
print b
```

Then re-run:
```bash
python main.py --show-ir
```

---

## Common Errors and Fixes

| Error | Cause | Fix |
|-------|-------|-----|
| `SyntaxError: Unexpected character '@'` | Invalid char in source | Remove it from program.txt |
| `ParseError: Expected 'EQ' but got ...` | Missing `=` in assignment | Check source syntax |
| `ModuleNotFoundError: lexer` | Wrong working directory | `cd mini-compiler` first |
| `wat2wasm: command not found` | WABT not installed | See install instructions above |
| `Error: WASM file not found` | Forgot to run wat2wasm | Run `wat2wasm output.wat -o output.wasm` |

---

## Module API Reference

### `lexer.tokenize(code: str) → list[tuple[str, str]]`
Converts source string to token list. Raises `SyntaxError` on bad characters.

### `parser.parse(tokens) → list[Assign | PrintStmt]`
Converts token list to AST statement list. Raises `ParseError` on bad syntax.

### `ir.generate_ir(stmts) → list[str]`
Walks AST and emits flat 3-address IR strings.

### `codegen.generate_wat(ir) → str`
Converts IR to a complete WAT module string. Ready to write to `.wat` file.

---

## What to Show in a Viva

1. **Draw the pipeline on the board:** `Code → Lexer → Parser → AST → IR → WAT → WASM → Run`
2. **Open `program.txt`** and run `python main.py --all` live — every stage is visible
3. **Point to `ast_nodes.py`** — explain why ASTs separate concerns from parsing
4. **Show the IR** — explain temporaries (t1, t2, …) and how they map to WAT locals
5. **Open `output.wat`** — show the `local.get`/`local.set` pattern, and the `call $print_i32`
6. **Run `node run.js`** — live execution showing `16`

---

## Resume / Report Line

> Implemented a full compiler pipeline (lexer, recursive-descent parser, AST, 3-address IR,
> WAT code generation) for a custom language targeting WebAssembly; executed output via
> Node.js WASI runtime.
