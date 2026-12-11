from __future__ import annotations

from datetime import datetime
from typing import Any, Iterator, Mapping, Optional, Union

from .._http import HttpClient
from ..types import (
    Broadcast,
    BroadcastPage,
    BroadcastSummary,
    CancelBroadcastResponse,
    Deleted,
    SendBroadcastResponse,
)
from ._base import delete, item_path, merge, paginate

Params = Optional[Mapping[str, Any]]


class Broadcasts:
    """/v1/broadcasts. Needs a full access key."""

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(self, params: Params = None, **fields: Any) -> BroadcastPage:
        return self._http.request("GET", "/broadcasts", query=merge(params, fields))

    def list_all(self, params: Params = None, **fields: Any) -> Iterator[BroadcastSummary]:
        return paginate(self.list, merge(params, fields))

    def create(self, params: Params = None, **fields: Any) -> Broadcast:
        """Saves a draft. Only the name is needed."""
        return self._http.request("POST", "/broadcasts", body=merge(params, fields))

    def get(self, broadcast_id: str) -> Broadcast:
        """With its content and stats."""
        return self._http.request("GET", item_path("broadcasts", broadcast_id))

    def update(self, broadcast_id: str, params: Params = None, **fields: Any) -> Broadcast:
        """Drafts, scheduled and paused broadcasts only. None clears a field."""
        return self._http.request("PATCH", item_path("broadcasts", broadcast_id), body=merge(params, fields))

    def delete(self, broadcast_id: str) -> Deleted:
        """Drafts only."""
        return delete(self._http, item_path("broadcasts", broadcast_id), broadcast_id)

    def send(self, broadcast_id: str, params: Params = None, **fields: Any) -> SendBroadcastResponse:
        """Sends now, or schedules with scheduled_at; resumes a paused broadcast.

        Not retried: a send whose answer was lost may have started. Check with get
        before sending again.
        """
        return self._http.request("POST", item_path("broadcasts", broadcast_id, "/send"), body=merge(params, fields))

    def schedule(self, broadcast_id: str, scheduled_at: Union[str, datetime]) -> SendBroadcastResponse:
        """Same as send(broadcast_id, scheduled_at=...). Takes a datetime with a time zone too."""
        return self.send(broadcast_id, scheduled_at=scheduled_at)

    def cancel(self, broadcast_id: str) -> CancelBroadcastResponse:
        """Stops a scheduled, sending or paused broadcast."""
        return self._http.request("POST", item_path("broadcasts", broadcast_id, "/cancel"))
