from typing import Any, Dict, List, Union
JSON = Union[Dict[str, Any], List[Any], str, int, float, bool, None]

def get_val(path: str, ctx: Dict[str, Any]):
    return ctx.get(path)

def _op_eq(a, c):  return resolve(a[0], c) == resolve(a[1], c)
def _op_neq(a, c): return resolve(a[0], c) != resolve(a[1], c)
def _op_gt(a, c):  return resolve(a[0], c) >  resolve(a[1], c)
def _op_gte(a, c): return resolve(a[0], c) >= resolve(a[1], c)
def _op_lt(a, c):  return resolve(a[0], c) <  resolve(a[1], c)
def _op_lte(a, c): return resolve(a[0], c) <= resolve(a[1], c)
def _op_in(a, c):
    n = resolve(a[0], c); h = resolve(a[1], c)
    return False if h is None else n in h
def _op_contains(a, c):
    h = resolve(a[0], c); n = resolve(a[1], c)
    return False if h is None else n in h
def _op_and(a, c): return all(resolve(x, c) for x in a)
def _op_or(a, c):  return any(resolve(x, c) for x in a)
def _op_not(a, c): return not resolve(a[0], c)

OPS = {"==":_op_eq,"!=":_op_neq,">":_op_gt,">=":_op_gte,"<":_op_lt,"<=":_op_lte,"and":_op_and,"or":_op_or,"not":_op_not,"in":_op_in,"contains":_op_contains}

def resolve(node: JSON, ctx: Dict[str, Any]):
    if isinstance(node, dict):
        op, args = next(iter(node.items()))
        if op == "var":
            return get_val(args, ctx)
        fn = OPS.get(op)
        if fn is None:
            raise ValueError(f"Unsupported op: {op}")
        if not isinstance(args, list):
            args = [args]
        return fn(args, ctx)
    if isinstance(node, list):
        return [resolve(x, ctx) for x in node]
    return node

def evaluate(logic: JSON, ctx: Dict[str, Any]) -> bool:
    try:
        return bool(resolve(logic, ctx))
    except Exception:
        return False
