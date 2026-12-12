"""Read the explicitly selected local demo snapshot."""

import os
from pathlib import Path
from zipfile import BadZipFile, ZipFile


def snapshot_path():
    value = os.environ.get("SWITCHGEAR_OFFLINE_SNAPSHOT")
    return Path(value) if value else None


def read_snapshot_member(path, name):
    try:
        with ZipFile(path) as snapshot:
            return snapshot.read(name)
    except (OSError, KeyError, BadZipFile) as error:
        raise ValueError("The local snapshot is unavailable or incomplete. Refresh it before going offline.") from error
