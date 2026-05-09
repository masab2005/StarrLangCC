import re

class LexicalAnalysis():
    def __init__(self, tokens):
        self.token_specs = tokens

    def lexer(self, code):
        tokens = []
        combined_regex = "|".join(f"(?P<{t}>{r})" for t, r in self.token_specs)
        pattern = re.compile(combined_regex)

        line_num = 1
        line_start = 0

        for match in pattern.finditer(code):
            token_type = match.lastgroup
            value = match.group(token_type)
            col = match.start() - line_start + 1

            if token_type == "WHITESPACE":
                newlines = value.count('\n')
                if newlines:
                    line_num += newlines
                    line_start = match.start() + value.rfind('\n') + 1
                continue

            if token_type == "COMMENT":
                continue

            # Return 4-tuple: (type, value, line, col)
            tokens.append((token_type, value, line_num, col))

        return tokens
