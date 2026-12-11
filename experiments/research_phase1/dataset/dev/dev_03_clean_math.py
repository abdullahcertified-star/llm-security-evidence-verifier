"""Clean utility module for pagination math."""

def paginate_items(items: list[str], page: int, page_size: int = 20) -> list[str]:
    if page < 1 or page_size < 1:
        raise ValueError("Invalid pagination parameters")
    start = (page - 1) * page_size
    return items[start : start + page_size]
