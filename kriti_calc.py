"""Exact sums for a model that can't do them in its head: numbers, percentages,
days between dates and hours between times. Nothing in here runs code."""

import ast
import datetime
import math
import operator
import re


def _loan(amount, rate, months):
    """What a loan costs each month."""
    return round(amount * rate / (1 - (1 + rate) ** -months) if rate else amount / months, 2)


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow,
        ast.USub: operator.neg, ast.UAdd: operator.pos}
_FUNCTIONS = {"sqrt": math.sqrt, "round": round, "abs": abs, "min": min, "max": max, "floor": math.floor,
              "ceil": math.ceil, "log": math.log, "log10": math.log10, "log2": math.log2, "exp": math.exp,
              "sin": math.sin, "cos": math.cos, "tan": math.tan, "asin": math.asin, "acos": math.acos,
              "atan": math.atan, "radians": math.radians, "degrees": math.degrees,
              "loan": lambda amount, percent, years: _loan(amount, percent / 1200, years * 12),
              "sum": lambda *a: sum(a), "average": lambda *a: sum(a) / len(a), "mean": lambda *a: sum(a) / len(a)}


def _clean(text):
    text = re.sub(r"(₹|\$|€|£|\bRs\.?(?=\s*\d)|\bdays?\b)", "", text.rstrip("=?. ")).strip()
    for sign, means in (("×", "*"), ("÷", "/"), ("−", "-"), ("–", "-"), ("^", "**")):
        text = text.replace(sign, means)
    # 2,350 and 1,50,000, but not the commas in max(1, 200)
    text = re.sub(r"(?<![\w.,(])\d{1,3}(?:,\d{2,3})*,\d{3}(?![\d,])", lambda m: m.group().replace(",", ""), text)
    if re.search(r"[+-]\s*\d+(\.\d+)?\s*%\s*$", text):
        raise ValueError("For 15% more write * 1.15, for 15% less * 0.85")
    text = re.sub(r"(\d+(?:\.\d+)?)\s*%\s*of\b", r"\1/100*", text)
    return re.sub(r"(\d+(?:\.\d+)?)\s*%(?=\s*(?:[)*/]|$))", r"(\1/100)", text)


def _value(node, names):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.Name) and node.id in names:
        return names[node.id]
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_value(node.operand, names))
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        a, b = _value(node.left, names), _value(node.right, names)
        if isinstance(node.op, ast.Pow) and (abs(b) > 1000 or abs(a) > 1e6 and abs(b) > 50):
            raise ValueError("That number is too large")
        if isinstance(a, datetime.date) and isinstance(b, (int, float)):
            b = datetime.timedelta(days=b)      # 2027-01-31 + 45
        return _OPS[type(node.op)](a, b)
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCTIONS
            and not node.keywords):
        return _FUNCTIONS[node.func.id](*(_value(a, names) for a in node.args))
    raise ValueError("Use only numbers, + - * / ( ), dates such as 2027-08-15, and today")


def _show(v):
    if isinstance(v, datetime.date):
        return f"{v.isoformat()}, a {v.strftime('%A')}"
    if isinstance(v, datetime.timedelta):
        if v % datetime.timedelta(days=1) == datetime.timedelta(0):
            return f"{v.days} day{'s' * (abs(v.days) != 1)}"
        minutes = round(v.total_seconds() / 60)
        return f"{'-' * (minutes < 0)}{abs(minutes) // 60} h {abs(minutes) % 60} min"
    if isinstance(v, float):
        if not math.isfinite(v):
            raise ValueError("That has no result")
        return str(int(v)) if v == int(v) and abs(v) < 1e15 else f"{v:.10g}"
    text = str(v)
    if len(text) > 200:
        raise ValueError("That number is too large")
    return text


def calc(text, today=None):
    """(5*12+8)*2.54 -> 172.72   15% of 2340 -> 351   2027-08-15 - today -> 225 days
    17:30 - 9:15 -> 8 h 15 min. Raises ValueError with what to do instead."""
    names = {"pi": math.pi, "e": math.e, "today": today or datetime.date.today()}

    def date(m):
        names[key := f"d{len(names)}"] = datetime.date(*map(int, m.groups()))
        return key

    def clock(m):
        names[key := f"d{len(names)}"] = datetime.timedelta(hours=int(m.group(1)), minutes=int(m.group(2)))
        return key

    if len(text) > 300:
        raise ValueError("That is too long for one sum")
    try:
        text = re.sub(r"\b(\d{4})-(\d\d?)-(\d\d?)\b", date, text)
        text = re.sub(r"\b(\d\d?):([0-5]\d)\b", clock, text)
        return _show(_value(ast.parse(_clean(text), mode="eval").body, names))
    except ValueError:
        raise
    except ZeroDivisionError:
        raise ValueError("That divides by zero") from None
    except (SyntaxError, TypeError, OverflowError, RecursionError, MemoryError):
        raise ValueError("Write one sum in numbers, such as (5*12+8)*2.54 or 2027-08-15 - today or, for what "
                         "500000 at 9% for 5 years cost each month, loan(500000, 9, 5)") from None
