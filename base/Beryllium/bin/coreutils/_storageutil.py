import os

EEXIST = 17
ENOENT = 2


CHUNK = 512
DIRECTORY = 0x4000
REGULAR = 0x8000
TYPE_MASK = 0xF000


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
    try:
        return be.api.fs.stat("&" + path)
    except OSError as exc:
        if exc.args and exc.args[0] == ENOENT:
            return None
        raise


class Routed:
    # Context manager over be.api.fs.open. Keep the facade wrapper alive until
    # exit so it can flush and release its refcounted write window.
    def __init__(self, path, mode):
        self.path = path
        self.mode = mode
        self.wrapper = None
        self.file = None

    def __enter__(self):
        if self.file is not None:
            return self
        self.wrapper = be.api.fs.open("&" + self.path, self.mode)
        self.file = self.wrapper.__enter__()
        if self.file is None:
            self.wrapper.__exit__(None, None, None)
            self.wrapper = None
            if "x" in self.mode:
                raise OSError(EEXIST, "file exists", self.path)
            raise OSError(ENOENT, "no such file or directory", self.path)
        return self

    def __getattr__(self, name):
        if self.file is None:
            raise AttributeError(name)
        return getattr(self.file, name)

    def close(self):
        if self.wrapper is not None:
            wrapper = self.wrapper
            self.wrapper = None
            self.file = None
            wrapper.__exit__(None, None, None)

    def __exit__(self, kind, error, traceback):
        if self.wrapper is not None:
            wrapper = self.wrapper
            self.wrapper = None
            self.file = None
            return wrapper.__exit__(kind, error, traceback)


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


def file_open(path, mode):
    # Open through the facade and hand back the real handle; the caller
    # closes it (close releases the refcounted write window).
    return Routed(path, mode).__enter__()


def temporary(template, directory=False):
    for _ in range(32):
        candidate = unique_name(template)
        try:
            if directory:
                be.api.fs.mkdir("&" + candidate)
                return candidate, None
            return candidate, file_open(candidate, "xb")
        except OSError as exc:
            if not exc.args or exc.args[0] != EEXIST:
                raise
    raise OSError("could not allocate a unique temporary name")


def cleanup(path):
    try:
        be.api.fs.remove("&" + path)
    except OSError as exc:
        if not exc.args or exc.args[0] != ENOENT:
            raise


def replace(path, scratch):
    backup = scratch + ".bak"
    if lookup(backup) is not None:
        raise OSError(f"temporary backup '{backup}' already exists")
    be.api.fs.rename("&" + path, "&" + backup)
    try:
        be.api.fs.rename("&" + scratch, "&" + path)
    except BaseException:
        try:
            be.api.fs.rename("&" + backup, "&" + path)
        except OSError:
            raise OSError(
                f"could not restore '{path}'; original retained at '{backup}'"
            )
        raise
    try:
        be.api.fs.remove("&" + backup)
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
    # Routed keeps the facade's ENOENT failure instead of an AttributeError
    # on the swallowed None handle.
    return Routed(native, "rb")
