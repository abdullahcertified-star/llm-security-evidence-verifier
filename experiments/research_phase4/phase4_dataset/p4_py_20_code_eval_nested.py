def run_formula(payload: dict) -> float:
    def _eval_inner(expr_str: str):
        return eval(expr_str)
    return float(_eval_inner(payload['formula']))
