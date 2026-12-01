import os
import time

from storage import remount, getmount


class FlashVfs:
    def __init__(self) -> None:
        self.root: str = "/"
        self.devmode: bool = False
        self.write_handles: int = 0

    def _rw(self) -> bool:
        return self.devmode or self.write_handles > 0

    def open(self, path: str, mode: str):
        rw: bool = "w" in mode or "a" in mode or "+" in mode or "x" in mode
        opened: bool = False
        if rw and not self._rw():
            # RuntimeError propagates: USB MSC holds the drive.
            remount("/", False)
            opened = True
        try:
            f = open(path, mode)
        except:
            if opened:
                remount("/", True)
            raise
        if rw:
            self.write_handles += 1
            return _FlashHandle(f, self)
        return f

    def _release(self) -> None:
        self.write_handles -= 1
        if self.write_handles <= 0:
            self.write_handles = 0
            if not self.devmode:
                remount("/", True)

    def begin_write(self) -> None:
        # Public refcounted window for multi-operation flash transactions.
        if not self._rw():
            remount("/", False)
        self.write_handles += 1

    def end_write(self) -> None:
        self._release()

    def probe(self) -> bool:
        try:
            remount("/", False)
            remount("/", True)
            return True
        except RuntimeError:
            return False

    def stat(self, path: str):
        while path.endswith("/") and path != "/":
            path = path[:-1]
        return os.stat(path)

    def ilistdir(self, path: str):
        # CP's os module has no ilistdir; the mounted native VfsFat does.
        # VfsFat rejects trailing slashes, same as stat.
        while path.endswith("/") and path != "/":
            path = path[:-1]
        return getmount("/").ilistdir(path)

    def statvfs(self, path: str):
        return os.statvfs(path)

    def mkdir(self, path: str) -> None:
        self.begin_write()
        try:
            os.mkdir(path)
        finally:
            self.end_write()

    def rmdir(self, path: str) -> None:
        self.begin_write()
        try:
            os.rmdir(path)
        finally:
            self.end_write()

    def remove(self, path: str) -> None:
        self.begin_write()
        try:
            os.remove(path)
        finally:
            self.end_write()

    def rename(self, src: str, dst: str) -> None:
        self.begin_write()
        try:
            os.rename(src, dst)
        finally:
            self.end_write()

    def isdir(self, path: str) -> int:
        try:
            while path.endswith("/") and path != "/":
                path = path[:-1]
            return 0 if os.stat(path)[0] == 0x8000 else 1
        except OSError:
            return 2


class _FlashHandle:
    # Write-handle wrapper: proxies the native file, releases the rw window
    # on close. Doubles as a context manager.

    def __init__(self, f, vfs) -> None:
        self._f = f
        self._vfs = vfs
        self._closed: bool = False

    def __getattr__(self, name: str):
        if name in ("_f", "_vfs", "_closed"):
            raise AttributeError(name)
        return getattr(self._f, name)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            self._f.close()
        finally:
            self._vfs._release()

    def __enter__(self):
        return self

    def __iter__(self):
        return self

    def __next__(self):
        return next(self._f)

    def __exit__(self, typee, value, traceback) -> None:
        self.close()


class _ReadOnlyVfs:
    def __init__(self, vfs) -> None:
        self._vfs = vfs

    def open(self, path: str, mode: str):
        if "w" in mode or "a" in mode or "+" in mode or "x" in mode:
            raise OSError("Read-only filesystem")
        return self._vfs.open(path, mode)

    def stat(self, path: str):
        return self._vfs.stat(path)

    def ilistdir(self, path: str):
        return self._vfs.ilistdir(path)

    def statvfs(self, path: str):
        return self._vfs.statvfs(path)

    def mkdir(self, path: str) -> None:
        raise OSError("Read-only filesystem")

    def rmdir(self, path: str) -> None:
        raise OSError("Read-only filesystem")

    def remove(self, path: str) -> None:
        raise OSError("Read-only filesystem")

    def rename(self, src: str, dst: str) -> None:
        raise OSError("Read-only filesystem")

    def isdir(self, path: str) -> int:
        return self._vfs.isdir(path)


class BindVfs:
    # Alias mount: forwards everything with the prefix prepended; binds may
    # wrap other binds (prefix concatenation falls out naturally).

    def __init__(self, vfs, prefix: str) -> None:
        self.vfs = vfs
        self.prefix: str = prefix

    def _full(self, path: str) -> str:
        # '/' under a bind maps to the bind root itself; never join a
        # trailing slash (CircuitPython's VfsFat.stat rejects it).
        return self.prefix if path == "/" else self.prefix + path

    def open(self, path: str, mode: str):
        return self.vfs.open(self._full(path), mode)

    def stat(self, path: str):
        return self.vfs.stat(self._full(path))

    def ilistdir(self, path: str):
        return self.vfs.ilistdir(self._full(path))

    def statvfs(self, path: str):
        return self.vfs.statvfs(self._full(path))

    def mkdir(self, path: str) -> None:
        return self.vfs.mkdir(self._full(path))

    def rmdir(self, path: str) -> None:
        return self.vfs.rmdir(self._full(path))

    def remove(self, path: str) -> None:
        return self.vfs.remove(self._full(path))

    def rename(self, src: str, dst: str) -> None:
        return self.vfs.rename(self._full(src), self._full(dst))

    def isdir(self, path: str) -> int:
        return self.vfs.isdir(self._full(path))


class TmpFS:
    # Pure-Python RAM filesystem; zero footprint when empty.

    def __init__(self, max_bytes: int = 0) -> None:
        self.files: dict = {}  # '/dir/name' -> [data, mtime, handles, linked]
        self.dirs: set = set()  # explicitly created empty dirs
        self.max: int = max_bytes  # 0 = unlimited
        self.total: int = 0

    def _norm(self, path: str) -> str:
        while "//" in path:
            path = path.replace("//", "/")
        while path != "/" and path.endswith("/"):
            path = path[:-1]
        if not path.startswith("/"):
            path = "/" + path
        return path

    def _dirlike(self, path: str) -> bool:
        return path == "/" or path in self.dirs or self._has_under(path)

    def _has_under(self, path: str) -> bool:
        marker = path + "/"
        for k in self.files:
            if k.startswith(marker):
                return True
        for k in self.dirs:
            if k.startswith(marker):
                return True
        return False

    def _check_parent(self, path: str) -> bool:
        parent = path[: path.rfind("/")] or "/"
        return self._dirlike(parent)

    def open(self, path: str, mode: str):
        path = self._norm(path)
        if path == "/":
            raise OSError(21, "is a directory")
        primary = [c for c in mode if c in "rwax"]
        if (
            len(primary) != 1
            or any(c not in "rwaxbt+" for c in mode)
            or mode.count("+") > 1
            or mode.count("b") + mode.count("t") > 1
        ):
            raise ValueError("invalid mode: " + mode)
        primary = primary[0]
        readable = primary == "r" or "+" in mode
        writable = primary in "wax" or "+" in mode
        binary = "b" in mode
        entry = self.files.get(path)
        if path in self.dirs:
            raise OSError(21, "is a directory: " + path)
        if primary == "x" and entry is not None:
            raise OSError(17, "file exists: " + path)
        if entry is None:
            if primary not in "wax":
                raise OSError(2, "no such file: " + path)
            if not self._check_parent(path):
                raise OSError(2, "no such directory: " + path)
            entry = [bytearray(), int(time.time()), 0, True]
            self.files[path] = entry
        if primary == "w":
            self.total -= len(entry[0])
            entry[0] = bytearray()
            entry[1] = int(time.time())
        pos = len(entry[0]) if primary == "a" else 0
        return _TmpHandle(self, entry, path, pos, readable, writable, binary)

    def isdir(self, path: str) -> int:
        path = self._norm(path)
        if path in self.files:
            return 0
        if self._dirlike(path):
            return 1
        return 2

    def ilistdir(self, path: str):
        path = self._norm(path)
        if not self._dirlike(path):
            raise OSError(2, "no such directory: " + path)
        marker = "/" if path == "/" else path + "/"
        seen = set()
        res = []
        for k in self.files:
            if k.startswith(marker):
                name = k[len(marker) :]
                if "/" in name or name in seen:
                    continue
                seen.add(name)
                res.append((name, 0x8000, 0))
        for k in self.dirs:
            if k.startswith(marker):
                name = k[len(marker) :]
                if "/" in name or name in seen:
                    continue
                seen.add(name)
                res.append((name, 0x4000, 0))
        res.sort()
        return res

    def stat(self, path: str):
        path = self._norm(path)
        entry = self.files.get(path)
        if entry is not None:
            # Match the os.stat layout: mtime at 8, ctime at 9.
            return (0x8000, 0, 0, 0, 0, 0, len(entry[0]), 0, entry[1], entry[1])
        if self._dirlike(path):
            return (0x4000, 0, 0, 0, 0, 0, 0, 0, 0, 0)
        raise OSError(2, "no such file or directory: " + path)

    def statvfs(self, path: str):
        bs = 4096
        used = (self.total + bs - 1) // bs
        if self.max:
            total_blocks = self.max // bs
        else:
            total_blocks = used + (1 << 20)
        free = total_blocks - used
        if free < 0:
            free = 0
        return (bs, bs, total_blocks, free, free, len(self.files), 0, 0, 0, 0)

    def mkdir(self, path: str) -> None:
        path = self._norm(path)
        if path == "/":
            raise OSError(17, "file exists")
        if path in self.files or self._dirlike(path):
            raise OSError(17, "file exists: " + path)
        if not self._check_parent(path):
            raise OSError(2, "no such directory: " + path)
        self.dirs.add(path)

    def rmdir(self, path: str) -> None:
        path = self._norm(path)
        if path == "/":
            raise OSError(16, "device or resource busy")
        if path not in self.dirs:
            raise OSError(2, "no such directory: " + path)
        if self._has_under(path):
            raise OSError(39, "directory not empty: " + path)
        self.dirs.discard(path)

    def remove(self, path: str) -> None:
        path = self._norm(path)
        entry = self.files.get(path)
        if entry is None:
            if self._dirlike(path):
                raise OSError(21, "is a directory: " + path)
            raise OSError(2, "no such file: " + path)
        del self.files[path]
        entry[3] = False
        if entry[2] == 0:
            self.total -= len(entry[0])

    def rename(self, src: str, dst: str) -> None:
        src = self._norm(src)
        dst = self._norm(dst)
        if src == dst:
            return
        if dst == "/" or dst in self.files or self._dirlike(dst):
            raise OSError(17, "file exists: " + dst)
        if not self._check_parent(dst):
            raise OSError(2, "no such directory: " + dst)
        entry = self.files.get(src)
        if entry is not None:
            del self.files[src]
            self.files[dst] = entry
            entry[1] = int(time.time())
            return
        if src in self.dirs:
            if dst.startswith(src + "/"):
                raise OSError(22, "cannot move directory into itself: " + dst)
            old = src + "/"
            new = dst + "/"
            moved = [(k, self.files[k]) for k in self.files if k.startswith(old)]
            for k, v in moved:
                del self.files[k]
                self.files[new + k[len(old) :]] = v
            moved_dirs = [k for k in self.dirs if k.startswith(old)]
            for k in moved_dirs:
                self.dirs.discard(k)
                self.dirs.add(new + k[len(old) :])
            self.dirs.discard(src)
            self.dirs.add(dst)
            return
        raise OSError(2, "no such file or directory: " + src)


class _TmpHandle:
    def __init__(
        self, fs, entry, path: str, pos: int, readable: bool, rw: bool, binary: bool
    ) -> None:
        self._fs = fs
        self._entry = entry
        self._path: str = path
        self._pos: int = pos
        self._readable: bool = readable
        self._rw: bool = rw
        self._binary: bool = binary
        self._closed: bool = False
        self._entry[2] += 1

    def _out(self, data):
        if self._binary:
            return bytes(data)
        return bytes(data).decode("utf-8")

    def read(self, n=-1):
        if not self._readable:
            raise OSError(9, "bad file descriptor")
        data = self._entry[0]
        if n is None or n < 0:
            chunk = data[self._pos :]
            self._pos = len(data)
        else:
            chunk = data[self._pos : self._pos + n]
            self._pos += len(chunk)
        return self._out(chunk)

    def readline(self):
        if not self._readable:
            raise OSError(9, "bad file descriptor")
        data = self._entry[0]
        idx = data.find(b"\n", self._pos)
        if idx == -1:
            chunk = data[self._pos :]
            self._pos = len(data)
        else:
            chunk = data[self._pos : idx + 1]
            self._pos = idx + 1
        return self._out(chunk)

    def readlines(self):
        res = []
        while True:
            line = self.readline()
            if not line:
                break
            res.append(line)
        return res

    def __iter__(self):
        return self

    def __next__(self):
        line = self.readline()
        if not line:
            raise StopIteration
        return line

    def write(self, data):
        if not self._rw:
            raise OSError(9, "bad file descriptor")
        if self._binary:
            try:
                data = bytes(memoryview(data))
            except TypeError:
                raise TypeError("a bytes-like object is required")
        else:
            if not isinstance(data, str):
                raise TypeError("write() argument must be str")
            data = data.encode("utf-8")
        end = self._pos + len(data)
        growth = max(0, end - len(self._entry[0]))
        if self._fs.max and self._fs.total + growth > self._fs.max:
            raise OSError(28, "no space left on device")
        if self._pos > len(self._entry[0]):
            self._entry[0].extend(b"\0" * (self._pos - len(self._entry[0])))
        self._entry[0][self._pos : end] = data
        self._fs.total += growth
        self._entry[1] = int(time.time())
        self._pos = end
        return len(data)

    def seek(self, pos: int, whence: int = 0) -> int:
        if whence == 0:
            target = pos
        elif whence == 1:
            target = self._pos + pos
        elif whence == 2:
            target = len(self._entry[0]) + pos
        else:
            raise ValueError("invalid whence")
        if target < 0:
            raise ValueError("negative seek position")
        self._pos = target
        return self._pos

    def tell(self) -> int:
        return self._pos

    def flush(self) -> None:
        return None

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._entry[2] -= 1
        if self._entry[2] == 0 and not self._entry[3]:
            self._fs.total -= len(self._entry[0])

    def __enter__(self):
        return self

    def __exit__(self, typee, value, traceback) -> None:
        self.close()


class MountTable:
    # The router owning all mount faking. entries stays sorted by mountpoint
    # length descending so the longest prefix wins.

    def __init__(self) -> None:
        self.entries: list = []  # [mountpoint, vfs, ro]

    @staticmethod
    def _norm(mp: str) -> str:
        if not mp.startswith("/"):
            raise OSError(22, "invalid mountpoint")
        while "//" in mp:
            mp = mp.replace("//", "/")
        while len(mp) > 1 and mp.endswith("/"):
            mp = mp[:-1]
        return mp

    def mount(self, mp: str, vfs, ro: bool = False) -> None:
        mp = self._norm(mp)
        for entry in self.entries:
            if entry[0] == mp:
                raise OSError(17, "mountpoint exists: " + mp)
        if mp != "/":
            parent = mp[: mp.rfind("/")] or "/"
            entry, within = self.route(parent)
            if entry[1].isdir(within) != 1:
                raise OSError(2, "mountpoint parent missing: " + mp)
        self.entries.append([mp, _ReadOnlyVfs(vfs) if ro else vfs, ro])
        self.entries.sort(key=lambda e: len(e[0]), reverse=True)

    def umount(self, mp: str):
        mp = self._norm(mp)
        if mp == "/":
            raise OSError(16, "cannot umount root")
        for entry in self.entries:
            if entry[0] != mp and entry[0].startswith(mp + "/"):
                raise OSError(16, "target busy: " + mp)
        for i in range(len(self.entries)):
            if self.entries[i][0] == mp:
                return self.entries.pop(i)
        raise OSError(2, "not mounted: " + mp)

    def remount(self, mp: str, ro: bool) -> None:
        # Flip a mount's policy in place: swap the wrapper so the flag,
        # not the wrapper, stays the source of truth.
        mp = self._norm(mp)
        for entry in self.entries:
            if entry[0] == mp:
                raw = entry[1]._vfs if entry[2] else entry[1]
                entry[1] = _ReadOnlyVfs(raw) if ro else raw
                entry[2] = ro
                return
        raise OSError(2, "not mounted: " + mp)

    def route(self, path: str):
        if not path.startswith("/"):
            raise OSError(22, "path must be absolute: " + path)
        for entry in self.entries:
            mp = entry[0]
            if mp == "/":
                return entry, path
            if path == mp:
                return entry, "/"
            if path.startswith(mp + "/"):
                return entry, path[len(mp) :]
        raise OSError(2, "no filesystem mounted for: " + path)

    def open(self, path: str, mode: str):
        entry, within = self.route(path)
        if ("w" in mode or "a" in mode or "+" in mode or "x" in mode) and entry[2]:
            raise OSError("Read-only filesystem")
        return entry[1].open(within, mode)

    def stat(self, path: str):
        entry, within = self.route(path)
        return entry[1].stat(within)

    def ilistdir(self, path: str):
        entry, within = self.route(path)
        return entry[1].ilistdir(within)

    def statvfs(self, path: str):
        entry, within = self.route(path)
        return entry[1].statvfs(within)

    def mkdir(self, path: str) -> None:
        entry, within = self.route(path)
        return entry[1].mkdir(within)

    def rmdir(self, path: str) -> None:
        entry, within = self.route(path)
        return entry[1].rmdir(within)

    def remove(self, path: str) -> None:
        entry, within = self.route(path)
        return entry[1].remove(within)

    def rename(self, src: str, dst: str) -> None:
        entry1, within1 = self.route(src)
        entry2, within2 = self.route(dst)
        if entry1 is not entry2:
            raise OSError("Cross-device rename")
        return entry1[1].rename(within1, within2)

    def isdir(self, path: str) -> int:
        entry, within = self.route(path)
        return entry[1].isdir(within)
