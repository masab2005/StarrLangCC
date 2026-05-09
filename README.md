# StarrLang

A complete compiler for a retro-style mini programming language. It is designed to be simple, featuring a C++-like syntax, and supports strings, integers, arrays, loops, and type checking.

## Overview

This project implements a full compiler pipeline, from reading the code to running it. It translates your custom `.starr` source files into working Python code or runs them directly using its own built-in interpreter.

## Language Features

- **Data Types:** Integers (`int`), Strings (`string`), and Arrays (`array`).
- **Control Flow:** `if`/`else` conditional statements, `while` loops, and `for` (foreach) loops.
- **Operations:** Basic integer math (`+`, `-`, `*`, `/`) and string/array slicing (e.g., `[0:2]`).
- **Built-in Functions:** `length()` for strings and `size()` for arrays.
- **Type Checking:** Ensures variables match their declared types.
- **Scope Management:** Variables declared inside loops and `if` blocks stay safely in their own scope.

### Syntax Examples

```cpp
// Integer arithmetic and if/else
int x = 10;
int y = 3;
if (x > y) {
    cout << x + y;
} else {
    cout << x - y;
}

// Array declaration and slicing
array names = {"Alice", "Bob", "Charlie"};
cout << names[0:2];

// Foreach loop
for (item in names) {
    cout << item;
}

// While loop
int counter = 0;
while (counter < 3) {
    cout << counter;
    counter = counter + 1;
}
```

## Architecture

The compiler consists of seven distinct phases:

1. **Lexical Analysis:** Reads the source code and turns it into tokens. It tracks the exact line and column numbers for accurate error reporting.
2. **Syntax Analysis:** Builds an Abstract Syntax Tree (AST) to check if the grammar is correct.
3. **Semantic Analysis:** Checks types and rules using a symbol table and a scope stack.
4. **Intermediate Code Generation:** Converts the AST into simple Three-Address Code (IR).
5. **Code Optimization:** Makes the code run faster. It includes Dead Code Elimination, Constant Folding (e.g., turning `2 + 3` into `5` at compile time), Copy Propagation, and Peephole Optimization.
6. **Code Generation:** Converts the optimized IR into clean, runnable Python code.
7. **Interpretation:** Runs the IR directly to show the final output.

## Project Structure

```
StarrLang/
├── compiler.py                 # Command-line interface (CLI)
├── main.py                     # Graphical user interface (GUI)
├── phases/                     # Compiler phase logic
│   ├── lexical.py
│   ├── syntax.py
│   ├── semantic.py
│   ├── intermediate.py
│   ├── optimizer.py
│   ├── codegen.py
│   └── interpreter.py
├── tests/                      # Automated test suite
│   ├── run_all.py              # Test runner script
│   └── *.starr                 # Example StarrLang files
└── README.md
```

## Installation

You only need Python 3.7 or higher. No external libraries are required!

```bash
git clone https://github.com/masab2005/StarrLangCC.git
cd StarrLangCC
```

## Usage

### Command Line Interface (CLI)

The `compiler.py` script is the main way to use StarrLang. It supports `.starr` files and several useful flags:

- **Run a file:**
  ```bash
  python compiler.py tests/01_array_slicing.starr
  ```
- **Show Debug Info (See the internal output of all 7 phases):**
  ```bash
  python compiler.py tests/05_if_else.starr --debug
  ```
- **Save Python Output to a file:**
  ```bash
  python compiler.py tests/02_string_slicing.starr -o my_output.py
  ```
- **Interactive REPL (Type and test code line-by-line):**
  ```bash
  python compiler.py --interactive
  ```

### Graphical Interface (GUI)

You can also use the graphical version:

```bash
python main.py
```

This opens an app with a code editor and tabs to let you easily visualize the output of each compiler phase.

## Testing

The project includes an automated test suite with 7 test cases covering different language features and optimizations.

To run all tests at once:
```bash
python tests/run_all.py
```

## Error Handling

The compiler provides clear, helpful error messages that point exactly to the **line and column** where the mistake happened. It catches:
- Syntax errors (e.g., missing semicolons)
- Undeclared variables
- Type mismatches

## Limitations

- Arrays can currently only contain strings.
- Custom user-defined functions are not yet supported (only built-ins).
- Slicing is limited to arrays and strings.

## License

This project is available under the MIT License.
