from .syntax import (
    Program, Declaration, Assignment, Print, Identifier,
    StringLiteral, IntLiteral, ArrayLiteral, SliceExpr, ForEachLoop,
    WhileLoop, IfStatement, BinaryOp, ArrayAccess, FunctionCall
)


class SemanticAnalysis():

    def __init__(self):
        # Scope stack: list of dicts (innermost scope last)
        self._scope_stack = [{}]
        self.builtin_functions = {
            'length': 'function',
            'size': 'function'
        }

    # ------------------------------------------------------------------
    # Scope helpers
    # ------------------------------------------------------------------
    @property
    def symbol_table(self):
        """Flat merged view of all scopes — used by the GUI display."""
        merged = {}
        for scope in self._scope_stack:
            merged.update(scope)
        return merged

    def _declare(self, name, var_type):
        self._scope_stack[-1][name] = var_type

    def _lookup(self, name):
        for scope in reversed(self._scope_stack):
            if name in scope:
                return scope[name]
        return None

    def _in_current_scope(self, name):
        return name in self._scope_stack[-1]

    def _push_scope(self):
        self._scope_stack.append({})

    def _pop_scope(self):
        if len(self._scope_stack) > 1:
            self._scope_stack.pop()

    # ------------------------------------------------------------------
    # Dispatcher
    # ------------------------------------------------------------------
    def analyze(self, node):
        method_name = f"analyze_{type(node).__name__}"
        method = getattr(self, method_name, self.generic_analyze)
        return method(node)

    def generic_analyze(self, node):
        raise Exception(f"No analyze_{type(node).__name__} method defined")

    # ------------------------------------------------------------------
    # Statement handlers
    # ------------------------------------------------------------------
    def analyze_Program(self, node):
        for stmt in node.statements:
            self.analyze(stmt)

    def analyze_Declaration(self, node):
        if self._in_current_scope(node.name):
            raise Exception(f"Semantic Error: Variable '{node.name}' already declared")

        expr_type = self.analyze(node.expression)

        if node.typename not in ("string", "int", "array"):
            raise Exception(f"Semantic Error: Invalid type '{node.typename}'")

        if node.typename != expr_type:
            raise Exception(f"Type Error: Cannot assign {expr_type} to {node.typename}")

        self._declare(node.name, node.typename)

    def analyze_Assignment(self, node):
        var_type = self._lookup(node.name)
        if var_type is None:
            raise Exception(f"Semantic Error: Variable '{node.name}' not declared")

        expr_type = self.analyze(node.expression)

        if isinstance(node.expression, SliceExpr):
            raise Exception(f"Semantic Error: Cannot assign slice to variable '{node.name}'")

        if var_type != expr_type:
            raise Exception(f"Type Error: Cannot assign {expr_type} to {var_type}")

    def analyze_Print(self, node):
        return self.analyze(node.printable)

    def analyze_Identifier(self, node):
        var_type = self._lookup(node.name)
        if var_type is None:
            raise Exception(f"Semantic Error: Variable '{node.name}' not declared")
        return var_type

    def analyze_StringLiteral(self, node):
        return "string"

    def analyze_IntLiteral(self, node):
        return "int"

    def analyze_ArrayLiteral(self, node):
        if len(node.elements) == 0:
            return "array"
        for elem in node.elements:
            elem_type = self.analyze(elem)
            if elem_type != "string":
                raise Exception("Type Error: Arrays can only contain strings")
        return "array"

    def analyze_SliceExpr(self, node):
        var_type = self._lookup(node.name)
        if var_type is None:
            raise Exception(f"Semantic Error: Variable '{node.name}' not declared")
        if var_type not in ("string", "array"):
            raise Exception(f"Semantic Error: Cannot slice type '{var_type}'")

        start_type = self.analyze(node.start)
        end_type = self.analyze(node.end)

        if start_type != "int":
            raise Exception(f"Type Error: Slice start index must be int, got {start_type}")
        if end_type != "int":
            raise Exception(f"Type Error: Slice end index must be int, got {end_type}")

        if isinstance(node.start, IntLiteral) and isinstance(node.end, IntLiteral):
            if node.start.value < 0 or node.end.value < 0:
                raise Exception("Semantic Error: Slice indices must be non-negative")
            if node.start.value > node.end.value:
                raise Exception("Semantic Error: Slice start index > end index")

        return var_type

    def analyze_ForEachLoop(self, node):
        iter_type = self._lookup(node.iterable)
        if iter_type is None:
            raise Exception(f"Semantic Error: Variable '{node.iterable}' not declared")
        if iter_type not in ("string", "array"):
            raise Exception(f"Semantic Error: Cannot iterate over type '{iter_type}'")
        if self._lookup(node.var) is not None:
            raise Exception(f"Semantic Error: Loop variable '{node.var}' already declared")

        # Loop variable lives in its own scope
        self._push_scope()
        self._declare(node.var, "string")
        for stmt in node.body:
            self.analyze(stmt)
        self._pop_scope()

    def analyze_WhileLoop(self, node):
        condition_type = self.analyze(node.condition)
        if condition_type not in ("int", "boolean"):
            raise Exception(
                f"Type Error: While condition must be boolean or int, got {condition_type}"
            )
        self._push_scope()
        for stmt in node.body:
            self.analyze(stmt)
        self._pop_scope()

    def analyze_IfStatement(self, node):
        condition_type = self.analyze(node.condition)
        if condition_type not in ("int", "boolean"):
            raise Exception(
                f"Type Error: If condition must be boolean or int, got {condition_type}"
            )
        self._push_scope()
        for stmt in node.then_body:
            self.analyze(stmt)
        self._pop_scope()

        if node.else_body is not None:
            self._push_scope()
            for stmt in node.else_body:
                self.analyze(stmt)
            self._pop_scope()

    def analyze_BinaryOp(self, node):
        left_type = self.analyze(node.left)
        right_type = self.analyze(node.right)

        if node.operator == '+':
            if left_type == "string" and right_type == "string":
                return "string"
            elif left_type == "int" and right_type == "int":
                return "int"
            else:
                raise Exception(f"Type Error: Cannot add {left_type} and {right_type}")

        elif node.operator == '-':
            if left_type == "int" and right_type == "int":
                return "int"
            else:
                raise Exception(f"Type Error: Cannot subtract {left_type} and {right_type}")

        elif node.operator in ('*', '/'):
            if left_type == "int" and right_type == "int":
                return "int"
            else:
                raise Exception(
                    f"Type Error: Cannot perform {node.operator} on {left_type} and {right_type}"
                )

        elif node.operator in ('<', '>', '<=', '>='):
            if left_type == right_type and left_type in ("int", "string"):
                return "boolean"
            else:
                raise Exception(f"Type Error: Cannot compare {left_type} and {right_type}")

        elif node.operator in ('==', '!='):
            if left_type == right_type:
                return "boolean"
            else:
                raise Exception(f"Type Error: Cannot compare {left_type} and {right_type}")

        return left_type

    def analyze_ArrayAccess(self, node):
        var_type = self._lookup(node.name)
        if var_type is None:
            raise Exception(f"Semantic Error: Variable '{node.name}' not declared")

        index_type = self.analyze(node.index)
        if index_type != "int":
            raise Exception(f"Type Error: Array/string index must be int, got {index_type}")

        if var_type == "array":
            return "string"
        elif var_type == "string":
            return "string"
        else:
            raise Exception(f"Semantic Error: Cannot index type '{var_type}'")

    def analyze_FunctionCall(self, node):
        if node.name not in self.builtin_functions:
            raise Exception(f"Semantic Error: Unknown function '{node.name}'")

        if node.name == "length":
            if len(node.arguments) != 1:
                raise Exception("Semantic Error: length() takes exactly 1 argument")
            arg_type = self.analyze(node.arguments[0])
            if arg_type != "string":
                raise Exception(f"Type Error: length() requires string argument, got {arg_type}")
            return "int"

        elif node.name == "size":
            if len(node.arguments) != 1:
                raise Exception("Semantic Error: size() takes exactly 1 argument")
            arg_type = self.analyze(node.arguments[0])
            if arg_type != "array":
                raise Exception(f"Type Error: size() requires array argument, got {arg_type}")
            return "int"

        return "int"