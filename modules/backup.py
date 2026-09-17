"""
modules/backup.py

Backup and restore for the database/ folder. Each backup is a
timestamped zip; restoring is destructive, so it's gated behind an
explicit confirm=True and takes a fresh safety backup of the
current state first -- so a restore can itself be undone.
"""

import os
import sys

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT_DIR = os.path.dirname(_THIS_DIR)
for _path in (_ROOT_DIR, _THIS_DIR):
    if _path not in sys.path:
        sys.path.append(_path)

import zipfile
from datetime import datetime

import config
import utilities


BACKUPS_DIR = os.path.join(_ROOT_DIR, "backups")


def _prepare_backups_dir():
    """Make sure the backups/ folder exists."""
    try:
        os.makedirs(BACKUPS_DIR, exist_ok=True)
        return True
    except OSError as error:
        print(config.COLOR_ERROR + f"Could not create backups folder: {error}" + config.COLOR_RESET)
        return False


def create_backup(label=None):
    """
    Zip every file in database/ into a timestamped archive inside
    backups/.

    Parameters:
        label (str | None): Optional short tag appended to the
            filename, e.g. "before_restore" or "end_of_semester".

    Returns:
        str | None: Path to the created zip file, or None if it failed.
    """
    if not _prepare_backups_dir():
        return None

    if not os.path.isdir(config.DATABASE_DIR):
        print(config.COLOR_ERROR + f"Database folder not found: {config.DATABASE_DIR}" + config.COLOR_RESET)
        return None

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    suffix = f"_{label}" if label else ""
    zip_name = f"backup_{timestamp}{suffix}.zip"
    zip_path = os.path.join(BACKUPS_DIR, zip_name)

    try:
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
            for filename in os.listdir(config.DATABASE_DIR):
                file_path = os.path.join(config.DATABASE_DIR, filename)
                if os.path.isfile(file_path):
                    archive.write(file_path, arcname=filename)
        print(config.COLOR_SUCCESS + f"Backup created: {zip_path}" + config.COLOR_RESET)
        return zip_path
    except Exception as error:
        print(config.COLOR_ERROR + f"Backup failed: {error}" + config.COLOR_RESET)
        return None


def list_backups():
    """
    List every backup currently in backups/, most recent first.

    Returns:
        list[str]: Filenames (not full paths), newest first.
    """
    if not os.path.isdir(BACKUPS_DIR):
        return []

    zip_files = [name for name in os.listdir(BACKUPS_DIR) if name.endswith(".zip")]
    return sorted(zip_files, reverse=True)


def restore_backup(backup_filename, confirm=False):
    """
    Restore database/ from a backup zip -- this OVERWRITES current
    CSV files. Destructive, so it requires confirm=True to actually
    run; without it, this just reports what would happen and makes
    no changes.

    A fresh safety backup of the CURRENT state is taken automatically
    before restoring, so the restore itself can be undone by
    restoring that safety backup afterward.

    Parameters:
        backup_filename (str): A name from list_backups(), e.g.
                                "backup_20260812_101500.zip".
        confirm (bool): Must be explicitly True to proceed.

    Returns:
        bool: True if restored successfully, False otherwise.
    """
    backup_path = os.path.join(BACKUPS_DIR, backup_filename)
    if not os.path.isfile(backup_path):
        print(config.COLOR_ERROR + f"No backup found: {backup_filename}" + config.COLOR_RESET)
        return False

    if not confirm:
        print(config.COLOR_WARNING + f"This will overwrite every file in database/ with the contents "
              f"of {backup_filename}. Call restore_backup(..., confirm=True) to proceed." + config.COLOR_RESET)
        return False

    safety_backup = create_backup(label="before_restore")
    if safety_backup is None:
        print(config.COLOR_ERROR + "Could not create a safety backup -- restore cancelled to avoid "
              "losing the current data with no way back." + config.COLOR_RESET)
        return False

    try:
        with zipfile.ZipFile(backup_path, "r") as archive:
            archive.extractall(config.DATABASE_DIR)
        print(config.COLOR_SUCCESS + f"Restored from {backup_filename}. "
              f"(Previous state was saved as {os.path.basename(safety_backup)}.)" + config.COLOR_RESET)
        return True
    except Exception as error:
        print(config.COLOR_ERROR + f"Restore failed: {error}" + config.COLOR_RESET)
        return False


# =============================================================================
# SELF-TEST (runs only when this file is executed directly, not on import)
# =============================================================================
if __name__ == "__main__":
    print(config.COLOR_INFO + "Creating a backup..." + config.COLOR_RESET)
    create_backup(label="self_test")

    print(config.COLOR_INFO + "\nAvailable backups:" + config.COLOR_RESET)
    for name in list_backups():
        print(f"  {name}")

    print(config.COLOR_INFO + "\nTrying restore_backup() without confirm=True (should be refused)..." + config.COLOR_RESET)
    backups = list_backups()
    if backups:
        restore_backup(backups[0])
