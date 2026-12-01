rename_process("realpath")


def realpath(cli, args, storage):
    from os import stat

    flags, _, paths = cli.options(args, flags="em")
    if not paths or ("e" in flags and "m" in flags):
        raise ValueError("expected a path and at most one of -e or -m")
    root = vr("root", pid=0)
    failed = False
    for path in paths:
        try:
            native = storage["absolute"](cli.api.fs, path)
            if "e" in flags:
                stat(native)
            elif "m" not in flags and storage["lookup"](native) is None:
                parent = storage["parent"](native)
                if not stat(parent)[0] & storage["DIRECTORY"]:
                    raise OSError(f"'{parent}' is not a directory")
            cli.term.write(storage["display"](root, native))
        except (OSError, ValueError) as err:
            cli.error(f"{path}: {err}")
            failed = True
    return int(failed)


storage = {}
exec(be.api.code_load("/bin/_storageutil.py"), storage)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, realpath, storage)
