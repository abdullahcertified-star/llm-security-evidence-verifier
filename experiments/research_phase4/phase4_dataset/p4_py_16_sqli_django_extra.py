def filter_accounts(AccountModel, role_filter: str):
    clause = ["role = '%s'" % role_filter]
    return AccountModel.objects.all().extra(where=clause)
