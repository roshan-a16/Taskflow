import math

from app.db import db
from app.deps import PageParams


def paginate(collection: str, flt: dict, params: PageParams, sort: list):
    """Returns (documents_for_this_page, total)."""
    total = db[collection].count_documents(flt)
    docs = list(db[collection].find(flt).sort(sort).skip(params.offset).limit(params.page_size))
    return docs, total


def page_of(items: list, total: int, params: PageParams) -> dict:
    return {"items": items, "total": total, "page": params.page, "page_size": params.page_size,
            "pages": math.ceil(total / params.page_size) if total else 0}
