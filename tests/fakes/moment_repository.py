from datetime import date
from uuid import UUID

from magnify_core.domain.models import Moment


def _sort_key(moment: Moment):
    return (moment.recorded_on or date.min, moment.created_at)


class InMemoryMomentRepository:
    def __init__(self) -> None:
        self.moments: dict[UUID, Moment] = {}

    async def save(self, moment: Moment) -> Moment:
        self.moments[moment.id] = moment
        return moment

    async def get_by_id(self, moment_id: UUID) -> Moment | None:
        return self.moments.get(moment_id)

    async def list_all(self) -> list[Moment]:
        return sorted(self.moments.values(), key=_sort_key, reverse=True)

    async def list_published(self) -> list[Moment]:
        return sorted(
            (m for m in self.moments.values() if m.is_published),
            key=_sort_key,
            reverse=True,
        )

    async def delete(self, moment_id: UUID) -> bool:
        return self.moments.pop(moment_id, None) is not None
