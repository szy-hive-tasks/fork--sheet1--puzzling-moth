# sheet -- a mini spreadsheet engine

Build `sheet.py` exposing a `Sheet` class. Pure Python, standard library only
(no `eval`, no third-party deps).

```python
s = Sheet()
s.set("A1", 5)              # numeric literal (int or float)
s.set("A2", 3)
s.set("B1", "=A1+A2*2")    # formula (string starting with '=')
s.get("B1")  # -> 11.0     # evaluated, always up to date
```

## API
- `Sheet()` -- empty sheet.
- `set(cell, value)` -- `cell` like "A1" (column A-Z, row >= 1). `value` is a
  number (stored as a literal) or a string starting with "=" (a formula).
- `get(cell) -> float` -- the current computed value. An unset/empty cell
  referenced anywhere (or get() directly) is **0.0**.

## Formula language
- Operators `+ - * /` with correct precedence and left associativity; parentheses;
  unary minus. `/` is true division.
- Cell references like `A1`.
- Ranges like `A1:A3` (a vertical/horizontal block), only as function arguments.
- Functions `SUM`, `AVG`, `MIN`, `MAX`, each taking a single range, e.g.
  `=SUM(A1:A3)`. Functions may be combined in larger expressions, e.g.
  `=SUM(A1:A3)*2+1`.
- Numbers may be integer or decimal.

## Correctness requirements (enforced by `eval/ci.sh`)
- `get` always reflects the latest `set` of any cell it depends on (recalculation).
- **Circular references raise** (e.g. A1=B1 and B1=A1 -> get raises).
- Division by zero and malformed formulas raise an exception (on `get`).

Do NOT use Python's `eval`/`exec`. Implement real tokenizing + parsing
(recursive descent is natural). Keep `sheet.py` clean and readable; judged on
correctness and code quality, and every merge must keep `eval/ci.sh` green.

## Suggested decomposition (planner decides)
cell store + set/get with unset=0; tokenizer; reference+arithmetic evaluator;
ranges + SUM/AVG/MIN/MAX; dependency recalculation; circular-reference detection.
Each builds on the prior piece merged into the mainline.
