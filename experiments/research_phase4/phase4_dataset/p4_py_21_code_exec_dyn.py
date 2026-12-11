def apply_plugin(rule_source: str, ctx: dict) -> dict:
    exec(rule_source, {}, ctx)
    return ctx
