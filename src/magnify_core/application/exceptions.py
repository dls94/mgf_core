class DuplicateUserEmailError(Exception):
    """Raised when a user email already exists."""


class ReferencedArtistDeletionError(Exception):
    """Raised when an artist cannot be deleted because it is referenced."""

    
class ArtistNotFoundError(Exception):
    pass


class AdminRightsError(Exception):
    """Raised when an account change is not allowed for the acting user."""


class InvalidPasswordError(Exception):
    """Raised when a password change is refused."""
