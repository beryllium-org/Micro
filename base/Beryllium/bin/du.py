rename_process("du")


def du(cli, args, storage):
    flags, _, paths = cli.options(args, flags="abksh")
    if ("a" in flags and "s" in flags) or ("b" in flags and "h" in flags):
        raise ValueError("-a and -s, or -b and -h, cannot be combined")
    apparent = "b" in flags
    report_files = "a" in flags
    summary = "s" in flags
    failed = False

    def write(size, name):
        if apparent:
            value = str(size)
        elif "h" in flags:
            for limit, suffix in ((1024**3, "G"), (1024**2, "M"), (1024, "K")):
                if size >= limit:
                    tenths = (size * 10 + limit - 1) // limit
                    value = f"{tenths // 10}.{tenths % 10}{suffix}"
                    break
            else:
                value = str(size)
        else:
            value = str((size + 1023) // 1024)
        cli.term.write(value + "\t" + name)

    def walk(native, name, argument=False, unit=0):
        nonlocal failed
        if cli.term.is_interrupted():
            raise KeyboardInterrupt
        try:
            attrs = cli.api.fs.stat(native)
            directory = bool(attrs[0] & storage["DIRECTORY"])
            if directory:
                size = 0
                if not apparent:
                    volume = cli.api.fs.statvfs(native)
                    unit = volume[1] or volume[0]
                for child in cli.api.fs.listdir(native):
                    size += walk(
                        native.rstrip("/") + "/" + child[0],
                        name.rstrip("/") + "/" + child[0],
                        unit=unit,
                    )
            else:
                size = attrs[6]
                if not apparent and size:
                    if not unit:
                        volume = cli.api.fs.statvfs(storage["parent"](native))
                        unit = volume[1] or volume[0]
                    size = ((size + unit - 1) // unit) * unit
            if argument or (not summary and (directory or report_files)):
                write(size, name)
            return size
        except OSError as err:
            cli.error(f"{name}: {err}")
            failed = True
            return 0

    for path in paths or ["."]:
        try:
            walk(storage["absolute"](cli.api.fs, path), path, True)
        except ValueError as err:
            cli.error(err)
            failed = True
    return int(failed)


storage = {}
exec(be.api.code_load("/bin/_storageutil.py"), storage)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, du, storage)
