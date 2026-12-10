from datetime import date
from uuid import UUID

from magnify_core.application.ports.moment_repository import MomentRepositoryPort
from magnify_core.domain.models import Moment


class _MomentUseCase:
    def __init__(self, repository: MomentRepositoryPort) -> None:
        self.repository = repository


class CreateMoment(_MomentUseCase):
    async def execute(
        self,
        guest_name: str,
        youtube_url: str,
        title: str | None = None,
        description: str | None = None,
        recorded_on: date | None = None,
    ) -> Moment:
        moment = Moment(
            guest_name=guest_name,
            youtube_url=youtube_url,
            title=title,
            description=description,
            recorded_on=recorded_on,
        )
        return await self.repository.save(moment)


class GetMoment(_MomentUseCase):
    async def execute(self, moment_id: UUID) -> Moment | None:
        return await self.repository.get_by_id(moment_id)


class ListMoments(_MomentUseCase):
    async def execute(self) -> list[Moment]:
        return await self.repository.list_all()

    async def execute_published(self) -> list[Moment]:
        return await self.repository.list_published()


class UpdateMoment(_MomentUseCase):
    async def execute(
        self,
        moment_id: UUID,
        guest_name: str | None = None,
        youtube_url: str | None = None,
        title: str | None = None,
        description: str | None = None,
        recorded_on: date | None = None,
        clear: set[str] | frozenset[str] = frozenset(),
    ) -> Moment | None:
        moment = await self.repository.get_by_id(moment_id)
        if moment is None:
            return None

        moment.update_details(
            guest_name=guest_name,
            youtube_url=youtube_url,
            title=title,
            description=description,
            recorded_on=recorded_on,
            clear=clear,
        )
        return await self.repository.save(moment)


class PublishMoment(_MomentUseCase):
    async def execute(self, moment_id: UUID) -> Moment | None:
        moment = await self.repository.get_by_id(moment_id)
        if moment is None:
            return None

        moment.publish()
        return await self.repository.save(moment)


class UnpublishMoment(_MomentUseCase):
    async def execute(self, moment_id: UUID) -> Moment | None:
        moment = await self.repository.get_by_id(moment_id)
        if moment is None:
            return None

        moment.unpublish()
        return await self.repository.save(moment)


class DeleteMoment(_MomentUseCase):
    async def execute(self, moment_id: UUID) -> bool:
        return await self.repository.delete(moment_id)
