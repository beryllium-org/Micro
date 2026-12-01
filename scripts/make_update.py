from os import system, environ, makedirs, walk
from os import path as ospath
from filecmp import cmp as fcmp
from shutil import copy2, rmtree
from sys import path as spath

spath.append("../scripts/CircuitMPY/")
spath.append("../source/cptoml/")
import circuitmpy
from cptoml import fetch, put

if "FSNAME" not in environ:
    environ["FSNAME"] = "BERYLLIUM"

# Update always targets a mounted board: force detection down the mount-scan path.
if "BOARD" in environ:
    del environ["BOARD"]

[boardpath, board, version] = circuitmpy.detect_board()

if boardpath is None:
    print(
        "Error: Board not found.\n"
        "Make sure it is attached and mounted before you run make update"
    )
    exit(1)

print(f"Detected board: {board} at {boardpath}")

srcdir = ospath.abspath("build_" + board)
environ["BOARD"] = board

if system("make install") != 0:
    print("Build failed, aborting update.")
    exit(1)

if not ospath.isdir(srcdir):
    print(f"Error: {srcdir} was not produced by the build.")
    exit(1)

updated = 0
kept = 0
skipped = 0

print("\nUpdating board from " + srcdir + " ..")


for dirpath, dirnames, filenames in walk(srcdir):
    rel = ospath.relpath(dirpath, srcdir)
    if rel == "Beryllium" and "home" in dirnames:
        # home/ is user data on the board: count it, never copy it
        h = ospath.join(dirpath, "home")
        skipped += sum(len(fs) for _, _, fs in walk(h))
        dirnames.remove("home")
    if rel == "Beryllium/etc" and "hostname" in filenames:
        # per-board data
        filenames = [f for f in filenames if f != "hostname"]
        skipped += 1
    if "__pycache__" in dirnames:
        dirnames.remove("__pycache__")
        rmtree(ospath.join(dirpath, "__pycache__"), ignore_errors=True)
    if rel == "." and "settings.toml" in filenames:
        # settings.toml is user data on the board; only the tag propagates (below)
        filenames = [f for f in filenames if f != "settings.toml"]
    for fn in filenames:
        s = ospath.join(dirpath, fn)
        d = ospath.join(boardpath, rel, fn)
        if ospath.exists(d) and fcmp(s, d, shallow=False):
            kept += 1
            continue
        try:
            makedirs(ospath.dirname(d), exist_ok=True)
            copy2(s, d)
        except BaseException:
            system("sync")
            raise
        updated += 1
        print("Updated: " + ospath.join(rel, fn))

try:
    tag = fetch("git_tag", "BERYLLIUM", toml=srcdir + "/settings.toml")
except Exception:
    tag = None
if tag is not None:
    put(
        "git_tag",
        tag,
        subtable="BERYLLIUM",
        toml=ospath.join(boardpath, "settings.toml"),
    )
    print("Tagged installation: " + tag)
else:
    print("Warning: no git_tag in the build settings.toml, board tag untouched.")

print(
    f"\nDone: {updated} updated, {kept} identical, "
    f"{skipped} home/data files skipped. Nothing was deleted on the board."
)
system("sync")
