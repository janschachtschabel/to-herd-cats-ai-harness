"""The recovery key of a `backup_drive` row (plan backup nach Google Drive): `key_ref`
holds it `enc:` under HERD_SECRET_KEY. An installation that got another secret key (a
restore on a new server) cannot read it any more: `None`."""

from app.core import secrets
from app.modules.backup_drive.models import BackupDrive
from app.ops import sealing


def text_of(ref: str) -> str | None:
    """The key as it is written down."""
    try:
        return secrets.resolve(ref).get_secret_value()
    except secrets.SecretUnavailable:
        return None


def key_of(ref: str) -> bytes | None:
    text = text_of(ref)
    return None if text is None else sealing.parse_key(text)


def give_new(drive: BackupDrive) -> None:
    """A fresh key, not yet written down by anyone."""
    text = sealing.new_key()
    drive.key_ref = secrets.encrypt(text)
    drive.key_id = sealing.key_id(sealing.parse_key(text)).hex()
    drive.key_saved_at = None
