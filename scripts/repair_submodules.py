import stat
import subprocess
import tempfile
import time
from pathlib import Path

STALE_AFTER = 24 * 60 * 60


def git(worktree, *args):
    return subprocess.check_output(["git", "-C", str(worktree), *args])


def repair(worktree, gitdir):
    manifest = worktree / ".gitmodules"
    if not manifest.is_file():
        return
    entries = git(worktree, "config", "--null", "--file", str(manifest), "--list")
    modules = gitdir / "modules"
    for entry in entries.decode(errors="surrogateescape").split("\0"):
        key, _, path = entry.partition("\n")
        if not (key.startswith("submodule.") and key.endswith(".path")):
            continue
        child = worktree / path
        metadata = modules / key[len("submodule.") : -len(".path")]
        if (
            not child.resolve().is_relative_to(worktree)
            or child.resolve() != child
            or not metadata.resolve().is_relative_to(modules)
            or metadata.resolve() != metadata
        ):
            continue
        pointer = child / ".git"
        lock = metadata / "config.lock"
        try:
            info = lock.lstat()
        except FileNotFoundError:
            info = None
        if (
            info is not None
            and stat.S_ISREG(info.st_mode)
            and info.st_size == 0
            and time.time() - info.st_mtime >= STALE_AFTER
            and not (metadata / "config").exists()
            and not (metadata / "config").is_symlink()
        ):
            if child.exists():
                if not child.is_dir() or set(child.iterdir()) - {pointer}:
                    continue
                if pointer.exists() or pointer.is_symlink():
                    if pointer.is_symlink() or not pointer.is_file():
                        continue
                    value = pointer.read_text().rstrip("\r\n")
                    if not value.startswith("gitdir: "):
                        continue
                    if (child / value.removeprefix("gitdir: ")).resolve() != metadata:
                        continue

            # Keep cached objects and refs; run only without concurrent Git operations.
            backup = Path(tempfile.mkdtemp(prefix="submodule-recovery-", dir=gitdir))
            metadata.rename(backup / "gitdir")
            if pointer.is_file():
                pointer.rename(backup / "gitfile")
            print(f"Moved incomplete submodule {child} to {backup}", flush=True)
        elif pointer.is_file() and (metadata / "config").is_file():
            repair(child, metadata)


if __name__ == "__main__":
    root = Path(git(".", "rev-parse", "--show-toplevel").decode().strip()).resolve()
    gitdir = Path(
        git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
        .decode()
        .strip()
    ).resolve()
    repair(root, gitdir)
