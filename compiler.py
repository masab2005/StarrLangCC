"""
StarrLang Compiler — CLI Entry Point
=====================================
Usage:
  python compiler.py input.starr              # compile and run
  python compiler.py input.starr -o out.py   # compile, run, save Python output
  python compiler.py input.starr --debug     # show all phase outputs
  python compiler.py --interactive           # REPL mode
"""

import argparse
import os
import sys
from io import StringIO

from phases.lexical import LexicalAnalysis
from phases.syntax import SyntaxAnalysis
from phases.semantic import SemanticAnalysis
from phases.intermediate import IntermediateCode
from phases.optimizer import Optimizer
from phases.codegen import CodeGenerator
from phases.interpreter import Interpreter

# ── Token definitions (mirrors main.py) ─────────────────────────────────────
TOKEN_SPECS = [
    ("KEYWORD",        r'\b(string|int|array|for|while|if|else|return|in)\b'),
    ("COUT",           r'\bcout\b'),
    ("COMMENT",        r'//[^\n]*'),       # must be before DIV
    ("SHL",            r'<<'),             # must be before LT
    ("EQ",             r'=='),             # must be before ASSIGN
    ("NEQ",            r'!='),
    ("LE",             r'<='),             # must be before LT
    ("GE",             r'>='),             # must be before GT
    ("ASSIGN",         r'='),
    ("LT",             r'<'),
    ("GT",             r'>'),
    ("PLUS",           r'\+'),
    ("MINUS",          r'-'),
    ("MUL",            r'\*'),
    ("DIV",            r'/'),
    ("LPAREN",         r'\('),
    ("RPAREN",         r'\)'),
    ("LBRACE",         r'\{'),
    ("RBRACE",         r'\}'),
    ("LBRACKET",       r'\['),
    ("RBRACKET",       r'\]'),
    ("COLON",          r':'),
    ("SEMICOLON",      r';'),
    ("COMMA",          r','),
    ("STRING_LITERAL", r'"[^"\n]*"'),
    ("NUMBER",         r'\b\d+\b'),
    ("IDENTIFIER",     r'\b[a-zA-Z_][a-zA-Z_0-9]*\b'),
    ("WHITESPACE",     r'[ \t\n]+'),
]

DIVIDER = "=" * 50


def compile_source(code, debug=False, output_file=None, source_name="<input>", 
                   sem_instance=None, shared_vars=None, optimize=True):
    """
    Run the full 7-phase pipeline on *code*.
    Returns True on success, False on error.
    """
    try:
        # ── Phase 1: Lexical Analysis ────────────────────────────────────────
        lex = LexicalAnalysis(TOKEN_SPECS)
        tokens = lex.lexer(code)

        if debug:
            print(f"\n{'[ Phase 1: Lexical Analysis ]':^{len(DIVIDER)}}")
            print(DIVIDER)
            for i, tok in enumerate(tokens, 1):
                loc = f"  [L{tok[2]}:C{tok[3]}]" if len(tok) > 2 else ""
                print(f"  {i:3}. {tok[0]:20} : {tok[1]}{loc}")
            print(f"\n  Total tokens: {len(tokens)}")

        # ── Phase 2: Syntax Analysis ─────────────────────────────────────────
        syn = SyntaxAnalysis(tokens)
        ast = syn.parse_program()

        if debug:
            print(f"\n{'[ Phase 2: Syntax Analysis  ]':^{len(DIVIDER)}}")
            print(DIVIDER)
            _print_ast(ast)
            print("  [OK] Syntax tree built successfully")

        # ── Phase 3: Semantic Analysis ───────────────────────────────────────
        sem = sem_instance if sem_instance else SemanticAnalysis()
        sem.analyze(ast)

        if debug:
            print(f"\n{'[ Phase 3: Semantic Analysis ]':^{len(DIVIDER)}}")
            print(DIVIDER)
            print("  [OK] No semantic errors\n")
            print("  Symbol Table:")
            for var, vtype in sem.symbol_table.items():
                print(f"    {var:20} : {vtype}")

        # ── Phase 4: Intermediate Code ───────────────────────────────────────
        ic = IntermediateCode()
        ic.generate(ast)

        if debug:
            print(f"\n{'[ Phase 4: Intermediate Code ]':^{len(DIVIDER)}}")
            print(DIVIDER)
            for i, instr in enumerate(ic.get_code(), 1):
                print(f"  {i:3}. {instr}")

        # ── Phase 5: Optimization ────────────────────────────────────────────
        if optimize:
            # Suppress the optimizer's own prints unless --debug
            if not debug:
                _suppress_start()

            optimizer = Optimizer(ic.get_code())
            optimized = optimizer.optimize()

            if not debug:
                _suppress_end()
        else:
            optimized = ic.get_code()

        if debug and optimize:
            print(f"\n{'[ Phase 5: Optimization     ]':^{len(DIVIDER)}}")
            print(DIVIDER)
            orig = len(ic.get_code())
            opt  = len(optimized)
            print(f"  Original:  {orig} instructions")
            print(f"  Optimized: {opt} instructions  (saved {orig - opt})")
            for i, instr in enumerate(optimized, 1):
                print(f"  {i:3}. {instr}")
        elif debug and not optimize:
            print(f"\n{'[ Phase 5: Optimization Skipped ]':^{len(DIVIDER)}}")
            print(DIVIDER)

        # ── Phase 6: Code Generation ─────────────────────────────────────────
        if not debug:
            _suppress_start()

        codegen = CodeGenerator(optimized)
        python_code = codegen.generate()

        if not debug:
            _suppress_end()

        if debug:
            print(f"\n{'[ Phase 6: Code Generation  ]':^{len(DIVIDER)}}")
            print(DIVIDER)
            print(python_code)

        # Save generated Python if -o was given
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(python_code)
            print(f"  [OK] Python output saved to: {output_file}")

        # ── Phase 7: Execution ───────────────────────────────────────────────
        interpreter = Interpreter(optimized)
        if shared_vars is not None:
            interpreter.variables = shared_vars

        if debug:
            print(f"\n{'[ Phase 7: Execution Output ]':^{len(DIVIDER)}}")
            print(DIVIDER)

        # Capture only when NOT in debug (interpreter prints its own banner)
        if not debug:
            _suppress_start()

        interpreter.execute()

        if not debug:
            # Re-run with a clean interpreter to capture & re-print cleanly
            _suppress_end()
            interp2 = Interpreter(optimized)
            if shared_vars is not None:
                interp2.variables = shared_vars
            
            old_stdout = sys.stdout
            sys.stdout = buf = StringIO()
            try:
                interp2.execute()
            finally:
                sys.stdout = old_stdout
            # Extract only the actual output lines (between the dashes)
            lines = buf.getvalue().splitlines()
            in_output = False
            for line in lines:
                if line.startswith('---'):
                    in_output = not in_output
                    continue
                if in_output:
                    print(line)

        return True

    except SyntaxError as e:
        print(f"\n Syntax Error: {e}", file=sys.stderr)
    except Exception as e:
        print(f"\n Error: {e}", file=sys.stderr)

    return False


# ── REPL ─────────────────────────────────────────────────────────────────────
def repl():
    print("StarrLang Interactive REPL  (type 'exit' or Ctrl-C to quit)")
    print("─" * 50)
    buffer = []
    depth  = 0   # brace depth for multi-line blocks
    
    # Persistent state for REPL
    persistent_sem = SemanticAnalysis()
    persistent_vars = {}

    while True:
        try:
            prompt = "starr> " if depth == 0 else "  ...> "
            line   = input(prompt)
        except (KeyboardInterrupt, EOFError):
            print("\nBye!")
            break

        if line.strip().lower() == "exit":
            break

        buffer.append(line)
        depth += line.count('{') - line.count('}')

        if depth <= 0:
            code = "\n".join(buffer)
            buffer = []
            depth  = 0
            if code.strip():
                compile_source(code, debug=False, 
                               sem_instance=persistent_sem, 
                               shared_vars=persistent_vars,
                               optimize=False)
            print()


# ── Helpers ───────────────────────────────────────────────────────────────────
_saved_stdout = None

def _suppress_start():
    global _saved_stdout
    _saved_stdout = sys.stdout
    sys.stdout = StringIO()

def _suppress_end():
    global _saved_stdout
    sys.stdout = _saved_stdout
    _saved_stdout = None


def _print_ast(node, indent=0):
    pad = "  " * indent
    name = type(node).__name__
    print(f"{pad}+- {name}")
    if hasattr(node, 'statements'):
        for s in node.statements:
            _print_ast(s, indent + 1)
    elif hasattr(node, 'then_body'):
        print(f"{pad}  condition:")
        _print_ast(node.condition, indent + 2)
        print(f"{pad}  then:")
        for s in node.then_body:
            _print_ast(s, indent + 2)
        if node.else_body:
            print(f"{pad}  else:")
            for s in node.else_body:
                _print_ast(s, indent + 2)
    elif hasattr(node, 'name'):
        print(f"{pad}  name: {node.name}")
    elif hasattr(node, 'value'):
        print(f"{pad}  value: {node.value}")
    elif hasattr(node, 'elements'):
        for e in node.elements:
            _print_ast(e, indent + 2)


# ── Entry Point ───────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        prog='compiler',
        description='StarrLang Compiler — Retro Calculator Language'
    )
    parser.add_argument(
        'input', nargs='?',
        help='Path to a .starr source file'
    )
    parser.add_argument(
        '-o', '--output', metavar='FILE',
        help='Save generated Python code to FILE'
    )
    parser.add_argument(
        '--debug', action='store_true',
        help='Show intermediate representations for all phases'
    )
    parser.add_argument(
        '--interactive', action='store_true',
        help='Start an interactive REPL session'
    )

    args = parser.parse_args()

    if args.interactive:
        repl()
        return

    if not args.input:
        parser.print_help()
        sys.exit(1)

    if not os.path.exists(args.input):
        print(f"❌ Error: File '{args.input}' not found.", file=sys.stderr)
        sys.exit(1)

    if not args.input.endswith('.starr'):
        print(f"⚠  Warning: '{args.input}' does not have a .starr extension.", file=sys.stderr)

    with open(args.input, 'r', encoding='utf-8') as f:
        code = f.read()

    print(f"Compiling: {args.input}")
    success = compile_source(code, debug=args.debug, output_file=args.output,
                              source_name=args.input)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
