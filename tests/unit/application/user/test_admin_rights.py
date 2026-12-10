"""Règles de gestion des droits d'administrateur.

- Tout administrateur peut créer un administrateur.
- Seul le propriétaire peut retirer les droits d'un administrateur
  (rôle ARTIST, désactivation ou suppression).
- Le compte propriétaire reste administrateur, actif, et n'est modifiable
  que par lui-même.
"""

from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from magnify_core.application.exceptions import AdminRightsError
from magnify_core.application.ports import ArtistRepositoryPort
from magnify_core.application.use_cases.user import CreateUser, DeleteUser, UpdateUser
from magnify_core.domain.models import Artist, User, UserRole
from tests.fakes.user_repository import InMemoryUserRepository


def admin(email: str = "admin@magnify.music", **kwargs) -> User:
    return User(email=email, password_hash="hash", **kwargs)


def artist_user(artist_id) -> User:
    return User(
        email="artist@magnify.music",
        password_hash="hash",
        role=UserRole.ARTIST,
        artist_id=artist_id,
    )


@pytest.fixture
def owner() -> User:
    return admin("owner@magnify.music", is_owner=True)


@pytest.fixture
def other_admin() -> User:
    return admin("other@magnify.music")


@pytest.fixture
def artist_repository():
    repository = AsyncMock(spec=ArtistRepositoryPort)
    repository.get_by_id.return_value = Artist(name="Paola Adams")
    return repository


async def setup(*users: User):
    repository = InMemoryUserRepository()
    for user in users:
        await repository.save(user)
    return repository


# --- Création ---------------------------------------------------------------


async def test_any_admin_can_create_an_admin(artist_repository):
    repository = await setup()

    created = await CreateUser(repository, artist_repository).execute(
        email="new@magnify.music",
        password_hash="hash",
        role=UserRole.ADMIN,
    )

    assert created.role == UserRole.ADMIN
    assert created.is_owner is False


async def test_create_user_can_create_the_owner(artist_repository):
    repository = await setup()

    created = await CreateUser(repository, artist_repository).execute(
        email="owner@magnify.music",
        password_hash="hash",
        is_owner=True,
    )

    assert created.is_owner is True


async def test_create_user_refuses_a_second_owner(owner, artist_repository):
    repository = await setup(owner)

    with pytest.raises(AdminRightsError, match="déjà un propriétaire"):
        await CreateUser(repository, artist_repository).execute(
            email="second@magnify.music",
            password_hash="hash",
            is_owner=True,
        )


# --- Retrait des droits par un admin non propriétaire ------------------------


async def test_non_owner_cannot_demote_an_admin(
    other_admin, artist_repository
):
    target = admin()
    repository = await setup(other_admin, target)

    with pytest.raises(AdminRightsError, match="Seul le propriétaire"):
        await UpdateUser(repository, artist_repository).execute(
            target.id,
            actor=other_admin,
            role=UserRole.ARTIST,
            artist_id=uuid4(),
            artist_id_provided=True,
        )

    assert target.role == UserRole.ADMIN


async def test_non_owner_cannot_deactivate_an_admin(
    other_admin, artist_repository
):
    target = admin()
    repository = await setup(other_admin, target)

    with pytest.raises(AdminRightsError, match="Seul le propriétaire"):
        await UpdateUser(repository, artist_repository).execute(
            target.id, actor=other_admin, is_active=False
        )

    assert target.is_active is True


async def test_non_owner_cannot_delete_an_admin(other_admin):
    target = admin()
    repository = await setup(other_admin, target)

    with pytest.raises(AdminRightsError, match="Seul le propriétaire"):
        await DeleteUser(repository).execute(target.id, actor=other_admin)

    assert await repository.get_by_id(target.id) is target


async def test_non_owner_can_still_edit_an_admin_email(
    other_admin, artist_repository
):
    target = admin()
    repository = await setup(other_admin, target)

    updated = await UpdateUser(repository, artist_repository).execute(
        target.id, actor=other_admin, email="renamed@magnify.music"
    )

    assert updated.email == "renamed@magnify.music"


async def test_non_owner_can_promote_an_artist_to_admin(
    other_admin, artist_repository
):
    target = artist_user(uuid4())
    repository = await setup(other_admin, target)

    updated = await UpdateUser(repository, artist_repository).execute(
        target.id, actor=other_admin, role=UserRole.ADMIN
    )

    assert updated.role == UserRole.ADMIN


async def test_non_owner_can_manage_artist_accounts(
    other_admin, artist_repository
):
    target = artist_user(uuid4())
    repository = await setup(other_admin, target)

    updated = await UpdateUser(repository, artist_repository).execute(
        target.id, actor=other_admin, is_active=False
    )
    assert updated.is_active is False

    assert await DeleteUser(repository).execute(target.id, actor=other_admin)


# --- Retrait des droits par le propriétaire ----------------------------------


async def test_owner_can_demote_and_deactivate_an_admin(owner, artist_repository):
    target = admin()
    repository = await setup(owner, target)

    updated = await UpdateUser(repository, artist_repository).execute(
        target.id,
        actor=owner,
        role=UserRole.ARTIST,
        artist_id=uuid4(),
        artist_id_provided=True,
        is_active=False,
    )

    assert updated.role == UserRole.ARTIST
    assert updated.is_active is False


async def test_owner_can_delete_an_admin(owner):
    target = admin()
    repository = await setup(owner, target)

    assert await DeleteUser(repository).execute(target.id, actor=owner)


# --- Protection du compte propriétaire --------------------------------------


async def test_owner_account_cannot_be_demoted(owner, artist_repository):
    repository = await setup(owner)

    with pytest.raises(AdminRightsError, match="propriétaire"):
        await UpdateUser(repository, artist_repository).execute(
            owner.id,
            actor=owner,
            role=UserRole.ARTIST,
            artist_id=uuid4(),
            artist_id_provided=True,
        )

    assert owner.role == UserRole.ADMIN


async def test_owner_account_cannot_be_deactivated(owner, artist_repository):
    repository = await setup(owner)

    with pytest.raises(AdminRightsError, match="propriétaire"):
        await UpdateUser(repository, artist_repository).execute(
            owner.id, actor=owner, is_active=False
        )

    assert owner.is_active is True


async def test_owner_account_cannot_be_deleted(owner):
    repository = await setup(owner)

    with pytest.raises(AdminRightsError, match="propriétaire"):
        await DeleteUser(repository).execute(owner.id, actor=owner)

    assert await repository.get_by_id(owner.id) is owner


async def test_only_the_owner_can_edit_the_owner_account(
    owner, other_admin, artist_repository
):
    repository = await setup(owner, other_admin)

    with pytest.raises(AdminRightsError, match="propriétaire"):
        await UpdateUser(repository, artist_repository).execute(
            owner.id, actor=other_admin, email="hacked@magnify.music"
        )

    assert owner.email == "owner@magnify.music"


async def test_owner_can_edit_own_email(owner, artist_repository):
    repository = await setup(owner)

    updated = await UpdateUser(repository, artist_repository).execute(
        owner.id, actor=owner, email="dls@magnifymusic.fr"
    )

    assert updated.email == "dls@magnifymusic.fr"
