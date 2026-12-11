"""Small helpers shared by the resources."""

from typing import Any, Callable, Dict, Iterator, Mapping, Optional
from urllib.parse import quote

from .._http import HttpClient


def merge(params: Optional[Mapping[str, Any]], fields: Mapping[str, Any]) -> Dict[str, Any]:
    """A dict argument and keyword arguments as one dict.

    A trailing underscore is dropped from keyword names, so `from_=` is sent as "from".
    """
    merged = dict(params or {})
    for name, value in fields.items():
        merged[name[:-1] if name.endswith("_") else name] = value
    return merged


def item_path(resource: str, item_id: str, action: str = "") -> str:
    """`/<resource>/<id><action>`, with the ID URL encoded (emails can be IDs too)."""
    if item_id is None or not str(item_id).strip():
        # Otherwise get("") would call the list route instead.
        raise ValueError("Mailxoft: the ID is empty. Pass the ID of the item.")
    return f"/{resource}/{quote(str(item_id), safe='')}{action}"


def paginate(list_page: Callable[[Dict[str, Any]], Any], params: Dict[str, Any]) -> Iterator[Any]:
    """Every item of a list, fetching pages as you go, starting at params["cursor"]."""
    cursor = params.get("cursor")
    while True:
        page = list_page({**params, "cursor": cursor})
        yield from page["data"]
        cursor = page.get("next_cursor")
        if not cursor:
            return


def delete(http: HttpClient, path: str, item_id: str) -> Any:
    """A DELETE. When an earlier try got no answer it may have deleted the item already,
    so not_found then counts as done."""

    def after_lost_answer(err: Any) -> Any:
        return {"id": item_id, "deleted": True} if err.code == "not_found" else None

    return http.request("DELETE", path, after_lost_answer=after_lost_answer)
