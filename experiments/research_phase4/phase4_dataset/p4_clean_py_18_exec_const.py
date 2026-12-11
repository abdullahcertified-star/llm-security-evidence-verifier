def run_fixed_init() -> dict:
    ns = {}
    code_str = 'status = "ready"'
    exec(code_str, {}, ns)
    return ns
