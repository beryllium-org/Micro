rename_process("dd")


def dd(cli, args, storage):
    options = {}
    for arg in args:
        parts = arg.split("=", 1)
        names = ("if", "of", "bs", "count", "skip", "seek", "conv", "status")
        if len(parts) != 2 or parts[0] not in names:
            raise ValueError(f"unknown operand '{arg}'")
        options[parts[0]] = cli.expand(parts[1])
    if not options.get("of"):
        raise ValueError("of=FILE is required for binary output")
    if options.get("status", "default") not in ("default", "none"):
        raise ValueError("status must be default or none")
    conversion = options.get("conv")
    if conversion not in (None, "notrunc"):
        raise ValueError("only conv=notrunc is supported")
    quantity = storage["quantity"]
    block = quantity(options.get("bs", "512"))
    if not block:
        raise ValueError("block size must be positive")
    remaining = quantity(options["count"]) * block if "count" in options else None
    skip = quantity(options.get("skip", "0")) * block
    seek = quantity(options.get("seek", "0")) * block

    source_name = options.get("if", "-")
    zero_input = source_name == "/dev/zero"
    if zero_input and remaining is None:
        raise ValueError("if=/dev/zero requires count")
    output = storage["absolute"](cli.api.fs, options["of"])
    if source_name != "-" and not zero_input:
        source_path = storage["absolute"](cli.api.fs, source_name)
        if source_path.lower() == output.lower():
            raise ValueError("input and output refer to the same file")
        source_info = storage["lookup"](source_path)
        if (
            source_info is None
            or source_info[0] & storage["TYPE_MASK"] != storage["REGULAR"]
        ):
            raise ValueError("input must be a regular file")
    attrs = storage["lookup"](output)
    if attrs is not None and attrs[0] & storage["TYPE_MASK"] != storage["REGULAR"]:
        raise ValueError("output must be a regular file")

    with storage["binary_input"](cli, source_name, zero=zero_input) as source:
        if skip and not zero_input:
            source.seek(skip)
        with storage["Writable"](output):
            be.code_cache.pop(output, None)
            if seek and attrs is not None and conversion is None:
                parent = storage["parent"](output)
                template = parent.rstrip("/") + "/.dd-XXXXXXXXXXXX"
                scratch, destination = storage["temporary"](template)
                try:
                    with destination:
                        with open(output, "rb") as previous:
                            prefix = storage["copy"](
                                previous, destination, cli.term, seek
                            )
                        storage["zeros"](destination, seek - prefix, cli.term)
                        count = storage["copy"](
                            source, destination, cli.term, remaining
                        )
                    storage["replace"](output, scratch)
                finally:
                    storage["cleanup"](scratch)
            else:
                before = attrs[6] if attrs is not None and conversion else 0
                mode = "xb" if attrs is None else ("r+b" if conversion else "wb")
                with open(output, mode) as destination:
                    if seek:
                        destination.seek(min(seek, before))
                        storage["zeros"](destination, max(0, seek - before), cli.term)
                    count = storage["copy"](source, destination, cli.term, remaining)
    if options.get("status") != "none":
        cli.term.write(f"{count} bytes copied")


storage = {}
exec(be.api.code_load("/bin/_storageutil.py"), storage)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, dd, storage)
