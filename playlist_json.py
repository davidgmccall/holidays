"""Write the established .hol JSON playlist envelope."""

def write_playlist_json(file, elements):
    """Serialize elements in order, preserving the existing array formatting."""
    file.write(b"[\n")
    for index, element in enumerate(elements):
        if index:
            file.write(b",\n")
        element.dumpJson(file)
    file.write(b"\n]\n")


def save_playlist_atomic(path, elements, backup=True):
    """Serialize before replacing a .hol file, retaining the previous backup."""
    import os
    import shutil
    import tempfile
    path = os.fspath(path)
    folder = os.path.dirname(os.path.abspath(path))
    fd, temporary = tempfile.mkstemp(prefix=".hol-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "wb") as output:
            write_playlist_json(output, elements)
            output.flush()
            os.fsync(output.fileno())
        if backup and os.path.isfile(path):
            backup_fd, backup_temp = tempfile.mkstemp(prefix=".hol-backup-", suffix=".tmp", dir=folder)
            os.close(backup_fd)
            try:
                shutil.copyfile(path, backup_temp)
                os.replace(backup_temp, path + ".bak")
            finally:
                if os.path.exists(backup_temp):
                    os.unlink(backup_temp)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
