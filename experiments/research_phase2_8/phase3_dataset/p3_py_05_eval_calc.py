def evaluate_formula(user_expr: str) -> float:
    cleaned = user_expr.strip()
    return float(eval(cleaned))
