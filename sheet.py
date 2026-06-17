class CircularReference(Exception):
    pass


def _col_to_num(col):
    n = 0
    for ch in col:
        n = n * 26 + (ord(ch) - ord("A") + 1)
    return n


def _num_to_col(n):
    s = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        s = chr(ord("A") + r) + s
    return s


def _parse_ref(ref):
    i = 0
    while i < len(ref) and ref[i].isalpha():
        i += 1
    return ref[:i], int(ref[i:])


def _expand_range(start, end):
    c1, r1 = _parse_ref(start)
    c2, r2 = _parse_ref(end)
    n1, n2 = _col_to_num(c1), _col_to_num(c2)
    cmin, cmax = min(n1, n2), max(n1, n2)
    rmin, rmax = min(r1, r2), max(r1, r2)
    cells = []
    for col in range(cmin, cmax + 1):
        for row in range(rmin, rmax + 1):
            cells.append(f"{_num_to_col(col)}{row}")
    return cells


def _tokenize(s):
    tokens = []
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c.isspace():
            i += 1
        elif c in "+-*/(),:":
            tokens.append((c, c))
            i += 1
        elif c.isdigit() or c == ".":
            j = i
            while j < n and (s[j].isdigit() or s[j] == "."):
                j += 1
            num = s[i:j]
            if num.count(".") > 1 or num == ".":
                raise ValueError(f"bad number {num!r}")
            tokens.append(("NUM", float(num)))
            i = j
        elif c.isalpha():
            j = i
            while j < n and s[j].isalpha():
                j += 1
            k = j
            while k < n and s[k].isdigit():
                k += 1
            if k > j:
                tokens.append(("CELL", s[i:k].upper()))
                i = k
            else:
                tokens.append(("NAME", s[i:j].upper()))
                i = j
        else:
            raise ValueError(f"unexpected char {c!r}")
    return tokens


class _Parser:
    def __init__(self, tokens, evaluate_cell):
        self.tokens = tokens
        self.pos = 0
        self.evaluate_cell = evaluate_cell

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else (None, None)

    def advance(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def expect(self, ttype):
        if self.peek()[0] != ttype:
            raise ValueError(f"expected {ttype}")
        return self.advance()

    def parse(self):
        v = self.expr()
        if self.pos != len(self.tokens):
            raise ValueError("trailing tokens")
        return v

    def expr(self):
        v = self.term()
        while self.peek()[0] in ("+", "-"):
            op = self.advance()[0]
            r = self.term()
            v = v + r if op == "+" else v - r
        return v

    def term(self):
        v = self.factor()
        while self.peek()[0] in ("*", "/"):
            op = self.advance()[0]
            r = self.factor()
            v = v * r if op == "*" else v / r
        return v

    def factor(self):
        if self.peek()[0] == "-":
            self.advance()
            return -self.factor()
        if self.peek()[0] == "+":
            self.advance()
            return self.factor()
        return self.primary()

    def primary(self):
        ttype, val = self.peek()
        if ttype == "NUM":
            self.advance()
            return val
        if ttype == "CELL":
            self.advance()
            return self.evaluate_cell(val)
        if ttype == "NAME":
            self.advance()
            self.expect("(")
            start = self.expect("CELL")[1]
            self.expect(":")
            end = self.expect("CELL")[1]
            self.expect(")")
            vals = [self.evaluate_cell(c) for c in _expand_range(start, end)]
            return self._apply(val, vals)
        if ttype == "(":
            self.advance()
            v = self.expr()
            self.expect(")")
            return v
        raise ValueError("unexpected token")

    def _apply(self, name, vals):
        if not vals:
            raise ValueError("empty range")
        if name == "SUM":
            return sum(vals)
        if name == "AVG":
            return sum(vals) / len(vals)
        if name == "MIN":
            return min(vals)
        if name == "MAX":
            return max(vals)
        raise ValueError(f"unknown function {name}")


class Sheet:
    def __init__(self):
        self._cells = {}

    def set(self, cell, value):
        self._cells[cell.upper()] = value

    def get(self, cell):
        return self._eval(cell.upper(), set())

    def _eval(self, cell, stack):
        if cell in stack:
            raise CircularReference(f"circular reference at {cell}")
        value = self._cells.get(cell)
        if value is None:
            return 0.0
        if isinstance(value, str) and value.startswith("="):
            tokens = _tokenize(value[1:])
            if not tokens:
                raise ValueError("empty formula")
            inner = stack | {cell}
            parser = _Parser(tokens, lambda c: self._eval(c, inner))
            return float(parser.parse())
        return float(value)
