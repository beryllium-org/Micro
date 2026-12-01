rename_process("truncate")


def truncate(cli, args, storage):
    flags, options, paths = cli.options(args, flags="c", values="sr")
    if not paths or (("s" in options) == ("r" in options)):
        raise ValueError("expected files and exactly one of -s SIZE or -r FILE")
    direction = ""
    if "r" in options:
        reference = storage["absolute"](cli.api.fs, options["r"][-1])
        original = storage["lookup"](reference)
        if original is None or original[0] & storage["TYPE_MASK"] != storage["REGULAR"]:
            raise ValueError("reference must be a regular file")
        requested = original[6]
    else:
        spec = options["s"][-1]
        if spec.startswith(("+", "-")):
            direction, spec = spec[0], spec[1:]
        requested = storage["quantity"](spec)

    def resize(path, before, after, existing):
        if existing and before == after:
            return
        with storage["Writable"](path):
            be.code_cache.pop(path, None)
            if after == 0:
                with open(path, "wb" if existing else "xb"):
                    pass
            elif after > before:
                with open(path, "ab" if existing else "xb") as output:
                    storage["zeros"](output, after - before, cli.term)
            else:
                # FAT FileIO has no truncate method. Prepare the new data
                # before changing the directory entry for the original.
                folder = storage["parent"](path)
                template = folder.rstrip("/") + "/.truncate-XXXXXXXXXXXX"
                scratch, output = storage["temporary"](template)
                try:
                    with output:
                        with open(path, "rb") as source:
                            copied = storage["copy"](source, output, cli.term, after)
                            if copied != after:
                                raise OSError("input ended during resize")
                    storage["replace"](path, scratch)
                finally:
                    storage["cleanup"](scratch)

    failed = False
    for path in paths:
        try:
            native = storage["absolute"](cli.api.fs, path)
            attrs = storage["lookup"](native)
            if attrs is None and "c" in flags:
                continue
            if (
                attrs is not None
                and attrs[0] & storage["TYPE_MASK"] != storage["REGULAR"]
            ):
                raise OSError("expected a regular file")
            before = attrs[6] if attrs is not None else 0
            after = requested
            if direction == "+":
                after = before + requested
            elif direction == "-":
                after = max(0, before - requested)
            resize(native, before, after, attrs is not None)
        except (OSError, ValueError) as err:
            cli.error(f"{path}: {err}")
            failed = True
    return int(failed)


storage = {}
exec(be.api.code_load("/bin/_storageutil.py"), storage)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, truncate, storage)
