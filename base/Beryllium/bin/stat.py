rename_process("stat")


def file_stat(cli, args, storage):
    from os import stat, statvfs
    from time import localtime

    flags, options, paths = cli.options(args, flags="f", values="c")
    if not paths:
        raise ValueError("expected at least one path")
    volume = "f" in flags
    custom = options.get("c", [None])[-1]

    def modified(epoch):
        year, month, day, hour, minute, second = localtime(epoch)[:6]
        return f"{year:04d}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}:{second:02d}"

    def expand(format_string, fields):
        fragments = []
        index = 0
        while index < len(format_string):
            char = format_string[index]
            index += 1
            if char == "%":
                code = format_string[index : index + 1]
                # Like GNU, unavailable or unknown conversions print '?'.
                char = fields.get(code, "?")
                index += 1
            fragments.append(str(char))
        return "".join(fragments)

    failed = False
    for path in paths:
        try:
            native = storage["absolute"](cli.api.fs, path)
            result = stat(native)
            if volume:
                directory = (
                    native
                    if result[0] & storage["DIRECTORY"]
                    else storage["parent"](native)
                )
                stats = statvfs(directory)
                fields = {
                    "n": path,
                    "%": "%",
                    "S": stats[1] or stats[0],
                    "b": stats[2],
                    "f": stats[3],
                    "a": stats[4],
                    "l": stats[9],
                }
                default = (
                    "  File: %n\nBlock size: %S\n"
                    "Blocks: %b  Free: %f  Available: %a\nName length: %l"
                )
            else:
                mode = result[0] & storage["TYPE_MASK"]
                kinds = {
                    storage["DIRECTORY"]: "directory",
                    storage["REGULAR"]: "regular file",
                }
                epoch = int(result[8])
                fields = {
                    "n": path,
                    "%": "%",
                    "i": result[1],
                    "a": f"{result[0] & 0o7777:o}",
                    "b": (result[6] + 511) // 512,
                    "h": result[3],
                    "s": result[6],
                    "F": kinds.get(mode, "other"),
                    "Y": epoch,
                    "y": modified(epoch),
                }
                default = "  File: %n\n  Size: %s bytes  Type: %F\nModify: %y"
            cli.term.write(expand(default if custom is None else custom, fields))
        except (OSError, ValueError) as err:
            cli.error(f"{path}: {err}")
            failed = True
    return int(failed)


storage = {}
exec(be.api.code_load("/bin/_storageutil.py"), storage)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, file_stat, storage)
