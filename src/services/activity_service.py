"""Activity history logging and query service."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.database.repositories import ActivityRepository


class ActivityService:
    """Records and retrieves chronological audit events for LifeOS actions."""

    def __init__(self, activity_repo: ActivityRepository) -> None:
        self.repo = activity_repo

    def record(
        self,
        entity_type: str,
        entity_id: Optional[int],
        action: str,
        description: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> int:
        return self.repo.log(
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            description=description,
            metadata=metadata,
        )

    def get_recent(
        self,
        limit: int = 100,
        entity_type: Optional[str] = None,
        action: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 500))
        return self.repo.list_recent(limit=safe_limit, entity_type=entity_type, action=action)
