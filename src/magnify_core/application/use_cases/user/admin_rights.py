"""Règles sur les droits d'administrateur.

Le propriétaire (un seul compte) est le seul à pouvoir retirer les droits
d'un administrateur. Son propre compte reste administrateur et actif, et
lui seul peut le modifier.
"""

from magnify_core.application.exceptions import AdminRightsError
from magnify_core.domain.models import User, UserRole

OWNER_ONLY = "Seul le propriétaire peut retirer les droits d'un administrateur."
OWNER_ACCOUNT_LOCKED = "Le compte propriétaire doit rester administrateur et actif."
OWNER_ACCOUNT_PRIVATE = "Seul le propriétaire peut modifier son propre compte."
OWNER_NOT_DELETABLE = "Le compte propriétaire ne peut pas être supprimé."


def ensure_can_update(
    actor: User,
    target: User,
    new_role: UserRole,
    new_is_active: bool,
) -> None:
    if target.is_owner:
        if actor.id != target.id:
            raise AdminRightsError(OWNER_ACCOUNT_PRIVATE)
        if new_role != UserRole.ADMIN or not new_is_active:
            raise AdminRightsError(OWNER_ACCOUNT_LOCKED)
        return

    loses_rights = (
        target.role == UserRole.ADMIN
        and target.is_active
        and (new_role != UserRole.ADMIN or not new_is_active)
    )
    if loses_rights and not actor.is_owner:
        raise AdminRightsError(OWNER_ONLY)


def ensure_can_delete(actor: User, target: User) -> None:
    if target.is_owner:
        raise AdminRightsError(OWNER_NOT_DELETABLE)
    if target.role == UserRole.ADMIN and not actor.is_owner:
        raise AdminRightsError(OWNER_ONLY)
