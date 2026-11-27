"""Create a ZIP backup of a selected Windows folder in the user's OneDrive."""

import argparse
import os
import shutil
import stat
import sys
import tempfile
import uuid
import zipfile
from datetime import datetime
from pathlib import Path


def onedrive_folders():
    folders = []
    for key in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        value = os.environ.get(key)
        if value and Path(value).is_dir():
            path = Path(value).resolve()
            if path not in folders:
                folders.append(path)
    if not folders:
        raise ValueError("Sign in to the OneDrive desktop app, then open a new terminal.")
    return folders


def omitted(path, info):
    flags = stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_SYSTEM | stat.FILE_ATTRIBUTE_REPARSE_POINT
    return path.name.startswith(".") or bool(info.st_file_attributes & flags)


def select_source(value, clouds):
    raw = Path(value.strip().strip('"')).expanduser()
    if not value.strip().strip('"'):
        raise ValueError("Enter the path of a folder to back up.")
    source = raw.resolve(strict=True)
    home = Path.home().resolve()
    if not source.is_dir() or source.parent == source or home.is_relative_to(source):
        raise ValueError("Choose a data folder such as a project, Documents, or Pictures.")
    if omitted(raw, raw.lstat()):
        raise ValueError("Choose a visible local folder. Links and cloud placeholders are skipped.")
    reserved = ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramData", "LOCALAPPDATA", "APPDATA")
    blocked = [Path(os.environ[key]).resolve() for key in reserved if os.environ.get(key)]
    blocked.extend([home / "AppData", *clouds])
    if any(source.is_relative_to(path) or path.is_relative_to(source) for path in blocked):
        raise ValueError("Choose a local data folder outside Windows, application data, and OneDrive.")
    return source


def snapshot(source):
    files, empty_dirs = [], []
    skipped = 0
    pending = [source]
    while pending:
        folder = pending.pop()
        if folder.resolve(strict=True) != folder or omitted(folder, folder.lstat()):
            raise ValueError(f"Folder changed while scanning: {folder}. Run again.")
        empty = True
        for child in folder.iterdir():
            info = child.lstat()
            if omitted(child, info):
                skipped += 1
                continue
            if stat.S_ISDIR(info.st_mode):
                pending.append(child)
            elif stat.S_ISREG(info.st_mode):
                files.append((child, info))
            else:
                skipped += 1
                continue
            empty = False
        if empty:
            empty_dirs.append(folder)
    return files, empty_dirs, skipped


def check_file(path, previous, current):
    if (omitted(path, current) or not os.path.samestat(previous, current)
            or (previous.st_size, previous.st_mtime_ns) != (current.st_size, current.st_mtime_ns)):
        raise ValueError(f"File changed during backup: {path}. Run again.")


def write_archive(target, source, files, empty_dirs):
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=3) as archive:
        for folder in empty_dirs:
            archive.mkdir(folder.relative_to(source.parent).as_posix())
        for path, previous in files:
            if path.resolve(strict=True) != path:
                raise ValueError(f"File path changed: {path}. Run again.")
            check_file(path, previous, path.lstat())
            with path.open("rb") as reader:
                check_file(path, previous, os.fstat(reader.fileno()))
                entry = zipfile.ZipInfo.from_file(path, path.relative_to(source.parent), strict_timestamps=False)
                entry.compress_type = zipfile.ZIP_DEFLATED
                with archive.open(entry, "w", force_zip64=True) as writer:
                    shutil.copyfileobj(reader, writer, 1024 * 1024)
                check_file(path, previous, os.fstat(reader.fileno()))


def start(folder):
    clouds = onedrive_folders()
    if len(clouds) == 1:
        cloud = clouds[0]
    else:
        for number, candidate in enumerate(clouds, 1):
            print(f"{number}. {candidate}")
        choice = input("OneDrive destination number: ").strip()
        if choice not in [str(n) for n in range(1, len(clouds) + 1)]:
            raise ValueError("Choose one of the listed OneDrive folders.")
        cloud = clouds[int(choice) - 1]
    source = select_source(folder or input("Folder to back up: "), clouds)
    files, empty_dirs, skipped = snapshot(source)
    destination = cloud / "FlipperWare Backups"
    name = f"{source.name}-{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:8]}.zip"
    print(f"Source: {source}\nOneDrive destination: {destination / name}")
    print(f"{len(files):,} files, {sum(s.st_size for _, s in files):,} bytes. "
          f"Skipped {skipped} hidden, system, linked, or special entries.")
    if input("Create this backup and queue it for upload? [y/N] ").strip().lower() not in ("y", "yes"):
        print("Cancelled.")
        return
    destination.mkdir(exist_ok=True)
    if destination.resolve(strict=True) != destination:
        raise ValueError("The backup destination resolves to another folder.")
    with tempfile.NamedTemporaryFile(dir=destination, prefix="fw-", suffix=".tmp", delete=False) as temp:
        temp_path = Path(temp.name)
    try:
        print("Creating archive...", flush=True)
        write_archive(temp_path, source, files, empty_dirs)
        temp_path.rename(destination / name)
    finally:
        temp_path.unlink(missing_ok=True)
    print(f"Queued for OneDrive sync: {destination / name}")
    print("Check OneDrive > View online > FlipperWare Backups to verify the upload.")


def main():
    parser = argparse.ArgumentParser(prog="flipperware", description=__doc__)
    parser.add_argument("--version", action="version", version="FlipperWare 0.1.0")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("start", help="back up a selected folder to OneDrive")
    command.add_argument("folder", nargs="?", help="local folder (prompted when omitted)")
    args = parser.parse_args()
    try:
        start(args.folder)
    except (OSError, ValueError, EOFError, KeyboardInterrupt, zipfile.LargeZipFile) as error:
        print(f"Backup stopped. {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
