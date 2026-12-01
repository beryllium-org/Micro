import os

try:
    from errno import EEXIST, EINVAL, ENOENT
except ImportError:
    # CircuitPython can omit the errno module on small boards.
    EEXIST, EINVAL, ENOENT = 17, 22, 2


CHUNK = 512
DIRECTORY = 0x4000
REGULAR = 0x8000
TYPE_MASK = 0xF000

# This module is exec()ed into each command's globals (see dd.py, split.py,
# csplit.py, mktemp.py, truncate.py, du.py, stat.py, realpath.py, _basen.py,
# test.py, pr.py, df.py), so the kernel facade `be` (and `cli`) is in scope.


def absolute(fs, path):
    if not path:
        raise ValueError("empty file name")
    # Kernel cwd, not os.getcwd(): the kernel never calls os.chdir, so the
    # interpreter cwd is frozen at boot. resolve() -> _nativize() absolutizes
    # bare words against vr("cwd", pid=0) and collapses the result.
    return fs._nativize(fs.resolve(path))


def display(root, path):
    if path == root:
        return "/"
    if path.startswith(root + "/"):
        return path[len(root) :]
    return "&" + path


def parent(path):
    return path[: path.rfind("/")] or "/"


def lookup(path):
    # Callers hand us native (absolute()) paths; route them through the VFS
    # table so virtual mounts win, exactly as be.api.fs.stat does internally.
    try:
        vfs, pathv = be.api.fs._routed(path)
        return vfs.stat(pathv)
    except OSError as exc:
        if exc.args and exc.args[0] == ENOENT:
            return None
        raise


def mount_for(path):
    # Flash-only semantics: CircuitPython storage.getmount knows nothing about
    # the kernel's virtual mounts (vfs_table); only flash-backed paths work.
    from storage import getmount

    while True:
        try:
            return path, getmount(path)
        except OSError as exc:
            if path == "/" or not exc.args or exc.args[0] != EINVAL:
                raise
            path = parent(path)


class Writable:
    # Flash-only semantics: storage.remount is a kernel gap with no VFS
    # facade equivalent, so writable-mode toggling only applies to the
    # flash mount, not to virtual mounts in vfs_table.
    def __init__(self, path):
        self.path = path
        self.restore = False

    def __enter__(self):
        from storage import remount

        mount, volume = mount_for(self.path)
        if volume.readonly:
            if mount != "/":
                raise OSError(f"filesystem '{mount}' is read-only")
            try:
                remount("/", readonly=False)
            except RuntimeError as exc:
                raise OSError(str(exc))
            self.restore = True

    def __exit__(self, kind, error, traceback):
        if self.restore:
            from storage import remount

            try:
                remount("/", readonly=True)
            except RuntimeError as exc:
                raise OSError(str(exc))


def quantity(text):
    # GNU accepts lowercase suffixes (dd bs=1k, split -b1k); kB=1000, KiB=1024.
    suffixes = {
        "": 1,
        "B": 1,
        "K": 1024,
        "M": 1024**2,
        "G": 1024**3,
        "T": 1024**4,
        "P": 1024**5,
        "E": 1024**6,
        "KiB": 1024,
        "MiB": 1024**2,
        "GiB": 1024**3,
        "TiB": 1024**4,
        "PiB": 1024**5,
        "EiB": 1024**6,
        "kB": 1000,
        "KB": 1000,
        "MB": 1000**2,
        "GB": 1000**3,
        "TB": 1000**4,
        "k": 1024,
        "m": 1024**2,
        "g": 1024**3,
        "t": 1024**4,
        "p": 1024**5,
        "e": 1024**6,
    }
    digits = 0
    while digits < len(text) and text[digits] in "0123456789":
        digits += 1
    if not digits or text[digits:] not in suffixes:
        raise ValueError(f"invalid size or count '{text}'")
    return int(text[:digits]) * suffixes[text[digits:]]


def write(file, data):
    if file.write(data) != len(data):
        raise OSError("incomplete write")


def zeros(file, size, terminal):
    zeroes = bytes(min(size, CHUNK))
    while size:
        if terminal.is_interrupted():
            raise KeyboardInterrupt
        amount = min(size, CHUNK)
        write(file, zeroes if amount == len(zeroes) else zeroes[:amount])
        size -= amount


def copy(source, output, terminal, remaining=None):
    written = 0
    while remaining is None or remaining > 0:
        if terminal.is_interrupted():
            raise KeyboardInterrupt
        data = source.read(CHUNK if remaining is None else min(remaining, CHUNK))
        if not data:
            break
        write(output, data)
        written += len(data)
        if remaining is not None:
            remaining -= len(data)
    return written


def unique_name(template):
    prefix = template.rstrip("X")
    length = len(template) - len(prefix)
    return prefix + os.urandom((length + 1) // 2).hex()[:length]


def temporary(template, directory=False):
    for _ in range(32):
        candidate = unique_name(template)
        try:
            if directory:
                be.api.fs.mkdir(candidate)
                return candidate, None
            # be.api.fs.open is a context manager that returns None on
            # failure; None here means the name is already taken (EEXIST).
            handle = be.api.fs.open(candidate, "xb")
            if handle is None:
                raise FileExistsError(EEXIST, "file exists", candidate)
            return candidate, handle
        except OSError as exc:
            if not exc.args or exc.args[0] != EEXIST:
                raise
    raise OSError("could not allocate a unique temporary name")


def cleanup(path):
    try:
        be.api.fs.remove(path)
    except OSError as exc:
        if not exc.args or exc.args[0] != ENOENT:
            raise


def replace(path, scratch):
    backup = scratch + ".bak"
    if lookup(backup) is not None:
        raise OSError(f"temporary backup '{backup}' already exists")
    be.api.fs.rename(path, backup)
    try:
        be.api.fs.rename(scratch, path)
    except BaseException:
        try:
            be.api.fs.rename(backup, path)
        except OSError:
            raise OSError(
                f"could not restore '{path}'; original retained at '{backup}'"
            )
        raise
    try:
        be.api.fs.remove(backup)
    except OSError:
        raise OSError(f"updated '{path}'; previous copy retained at '{backup}'")


class ZeroInput:
    def __enter__(self):
        return self

    def __exit__(self, kind, error, traceback):
        return False

    def read(self, length):
        return bytes(length)


def binary_input(cli, path, zero=False):
    if path == "-":
        from io import BytesIO

        return BytesIO(cli.stdin().encode("utf-8"))
    if zero:
        return ZeroInput()
    native = absolute(cli.api.fs, path)
    handle = cli.api.fs.open(native, "rb")
    if handle is None:
        # The facade signals failure with None; keep the old ENOENT failure.
        raise OSError(ENOENT, "No such file or directory", native)
    return handle
