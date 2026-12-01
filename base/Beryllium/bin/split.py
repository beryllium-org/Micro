rename_process("split")


def split(cli, args, storage):
    flags, options, paths = cli.options(args, flags="d", values="abl")
    if len(paths) > 2 or ("b" in options and "l" in options):
        raise ValueError("expected [INPUT [PREFIX]] and at most one of -b or -l")
    path = paths[0] if paths else "-"
    prefix = paths[1] if len(paths) == 2 else "x"
    if not prefix:
        raise ValueError("empty output prefix")
    by_bytes = "b" in options
    limit = storage["quantity"](options.get("b" if by_bytes else "l", ["1000"])[-1])
    suffix_length = int(options.get("a", ["2"])[-1])
    if not limit or not 1 <= suffix_length <= 16:
        raise ValueError("size must be positive and suffix length must be 1–16")
    alphabet = "0123456789" if "d" in flags else "abcdefghijklmnopqrstuvwxyz"
    base = len(alphabet)

    def name(number):
        suffix = ""
        for _ in range(suffix_length):
            number, digit = divmod(number, base)
            suffix = alphabet[digit] + suffix
        if number:
            raise ValueError("output suffixes exhausted")
        return storage["absolute"](cli.api.fs, prefix + suffix)

    with storage["binary_input"](cli, path) as source:
        chunk = source.read(storage["CHUNK"])
        if not chunk:
            return
        with storage["Writable"](name(0)):
            output = None
            current = None
            part = used = 0
            try:
                while chunk:
                    if cli.term.is_interrupted():
                        raise KeyboardInterrupt
                    offset = 0
                    while offset < len(chunk):
                        if output is None:
                            current = name(part)
                            output = open(current, "xb")
                            part += 1
                        if by_bytes:
                            end = min(offset + limit - used, len(chunk))
                            used += end - offset
                        else:
                            newline = chunk.find(b"\n", offset)
                            end = len(chunk) if newline < 0 else newline + 1
                            if newline >= 0:
                                used += 1
                        storage["write"](output, chunk[offset:end])
                        offset = end
                        if used == limit:
                            output.close()
                            output = None
                            used = 0
                    chunk = source.read(storage["CHUNK"])
                if output is not None:
                    output.close()
            except BaseException:
                if output is not None:
                    try:
                        output.close()
                    finally:
                        storage["cleanup"](current)
                raise


storage = {}
exec(be.api.code_load("/bin/_storageutil.py"), storage)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, split, storage)
