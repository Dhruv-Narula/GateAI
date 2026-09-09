from typing import Any

from history.store import HistoryStore


class HistoryService:
    def __init__(
        self,
        store: HistoryStore,
    ):
        self.store = store

    def record_detection(
        self,
        detection: dict[str, Any],
    ) -> dict[str, Any]:
        return self.store.add_detection(
            detection
        )

    def get_recent(
        self,
        limit: int = 100,
        authorization: str | None = None,
        plate_query: str | None = None,
    ) -> list[dict[str, Any]]:
        return self.store.get_recent(
            limit=limit,
            authorization=authorization,
            plate_query=plate_query,
        )

    def delete_selected(
        self,
        record_ids: list[int],
    ) -> int:
        return self.store.delete_selected(
            record_ids
        )

    def clear(self) -> int:
        return self.store.delete_all()
