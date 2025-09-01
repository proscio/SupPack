# backend/logic.py
from typing import Any, Dict, List, Union

JSON = Union[Dict[str, Any], List[Any], str, int, float, bool, None]

def get_val(path: str, ctx: Dict[str, Any]):
    # simple dotted path not needed; we use flat keys like "goal"
    return ctx.get(path)

def _op_eq(args, ctx):  return (resolve(args[0], ctx) == resolve(args[1], ctx))
def _op_neq(args, ctx): return (resolve(args[0], ctx) != resolve(args[1], ctx))
def _op_gt(args, ctx):  return (resolve(args[0], ctx) >  resolve(args[1], ctx))
def _op_gte(args, ctx): return (resolve(args[0], ctx) >= resolve(args[1], ctx))
def _op_lt(args, ctx):  return (resolve(args[0], ctx) <  resolve(args[1], ctx))
def _op_lte(args, ctx): return (resolve(args[0], ctx) <= resolve(args[1], ctx))
def _op_in(args, ctx):
    needle = resolve(args[0], ctx)
    hay = resolve(args[1], ctx)
    if hay is None: return False
    return needle in hay
def _op_contains(args, ctx):
    hay = resolve(args[0], ctx)
    needle = resolve(args[1], ctx)
    if hay is None: return False
    return needle in hay

def _op_and(args, ctx): return all(resolve(a, ctx) for a in args)
def _op_or(args, ctx):  return any(resolve(a, ctx) for a in args)
def _op_not(args, ctx): return not resolve(args[0], ctx)

OPS = {
    "==": _op_eq, "!=": _op_neq,
    ">": _op_gt, ">=": _op_gte, "<": _op_lt, "<=": _op_lte,
    "and": _op_and, "or": _op_or, "not": _op_not,
    "in": _op_in, "contains": _op_contains
}

def resolve(node: JSON, ctx: Dict[str, Any]):
    if isinstance(node, dict):
        if len(node) != 1:
            raise ValueError("Invalid logic node")
        op, args = next(iter(node.items()))
        if op == "var":
            return get_val(args, ctx)
        func = OPS.get(op)
        if func is None:
            raise ValueError(f"Unsupported op: {op}")
        if not isinstance(args, list):
            args = [args]
        return func(args, ctx)
    elif isinstance(node, list):
        # literal list
        return [resolve(x, ctx) for x in node]
    else:
        # literal
        return node

def evaluate(logic: JSON, ctx: Dict[str, Any]) -> bool:
    try:
        val = resolve(logic, ctx)
        return bool(val)
    except Exception:
        return False
