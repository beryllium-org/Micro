rename_process("od")


def od(cli, args, storage):
    flags, options, paths = cli.options(args, flags="abcdovx", values="AjNtw")
    radix = options.get("A", ["o"])[-1]
    offsets = {"d": "%07d", "o": "%07o", "x": "%06x", "n": ""}
    if radix not in offsets:
        raise ValueError("-A expects d, o, x, or n")
    quantity = storage["quantity"]
    skip = quantity(options.get("j", ["0"])[-1])
    remaining = quantity(options["N"][-1]) if "N" in options else None
    width = quantity(options.get("w", ["16"])[-1])
    named = (
        "nul",
        "soh",
        "stx",
        "etx",
        "eot",
        "enq",
        "ack",
        "bel",
        "bs",
        "ht",
        "nl",
        "vt",
        "ff",
        "cr",
        "so",
        "si",
        "dle",
        "dc1",
        "dc2",
        "dc3",
        "dc4",
        "nak",
        "syn",
        "etb",
        "can",
        "em",
        "sub",
        "esc",
        "fs",
        "gs",
        "rs",
        "us",
    )
    escapes = {
        0: r"\0",
        7: r"\a",
        8: r"\b",
        9: r"\t",
        10: r"\n",
        11: r"\v",
        12: r"\f",
        13: r"\r",
    }
    shortcuts = {"a": "a", "b": "o1", "c": "c", "d": "u2", "o": "o2", "x": "x2"}
    specs = options.get("t", []) + [
        shortcuts[flag] for flag in flags if flag in shortcuts
    ]
    formats = []
    for spec in specs or ["o2"]:
        if not spec:
            raise ValueError("empty output format")
        index = 0
        while index < len(spec):
            kind = spec[index]
            index += 1
            if kind in "ac":
                size = 1
            elif kind in "doux":
                if index < len(spec) and spec[index] in "124":
                    size = int(spec[index])
                    index += 1
                else:
                    size = 4
            else:
                raise ValueError(f"unsupported output format '{spec}'")
            formats.append((kind, size))
    if not 1 <= width <= 64 or any(width % size for _, size in formats):
        raise ValueError("width must be 1–64 and a multiple of each data unit")

    def fields(row, kind, size):
        values = []
        for start in range(0, len(row), size):
            byte = row[start]
            if kind == "a":
                byte &= 127
                if byte < 32:
                    value = named[byte]
                else:
                    value = {32: "sp", 127: "del"}.get(byte, chr(byte))
                token = "%3s" % value
            elif kind == "c":
                value = escapes.get(byte)
                if value is None:
                    value = chr(byte) if 32 <= byte < 127 else "%03o" % byte
                token = "%3s" % value
            else:
                value = 0
                for index in range(start + size - 1, start - 1, -1):
                    value = (value << 8) | (row[index] if index < len(row) else 0)
                if kind == "x":
                    token = ("%0" + str(size * 2) + "x") % value
                elif kind == "o":
                    token = ("%0" + str((size * 8 + 2) // 3) + "o") % value
                else:
                    digits = {1: 3, 2: 5, 4: 10}[size]
                    if kind == "d":
                        digits += 1
                        if value & (1 << (size * 8 - 1)):
                            value -= 1 << (size * 8)
                    token = ("%" + str(digits) + "d") % value
            values.append(token)
        return " " + " ".join(values)

    offset = 0
    previous = None
    abbreviated = False
    offset_format = offsets[radix]

    def show(row, offset):
        nonlocal previous, abbreviated
        if "v" not in flags and row == previous:
            if not abbreviated:
                cli.term.write("*")
                abbreviated = True
            return
        lead = offset_format % offset if offset_format else ""
        for kind, size in formats:
            cli.term.write(lead + fields(row, kind, size))
            lead = " " * len(lead)
        previous = row
        abbreviated = False

    pending = b""
    stdin_used = False
    for index, path in enumerate(paths or ["-"]):
        if remaining == 0 and offset >= skip:
            if index == 0:
                with storage["binary_input"](cli, path):
                    pass
            break
        if path == "-" and stdin_used:
            continue
        with storage["binary_input"](cli, path) as source:
            while remaining != 0 or offset < skip:
                if cli.term.is_interrupted():
                    raise KeyboardInterrupt
                if offset < skip:
                    data = source.read(min(storage["CHUNK"], skip - offset))
                    if not data:
                        break
                    offset += len(data)
                    continue
                limit = storage["CHUNK"]
                length = limit if remaining is None else min(limit, remaining)
                data = source.read(length)
                if not data:
                    break
                if remaining is not None:
                    remaining -= len(data)
                rows = pending + data
                complete = len(rows) - len(rows) % width
                for start in range(0, complete, width):
                    show(rows[start : start + width], offset)
                    offset += width
                pending = rows[complete:]
        if path == "-":
            stdin_used = True
    if offset < skip:
        raise ValueError("cannot skip past end of input")
    if pending:
        show(pending, offset)
        offset += len(pending)
    if offset_format:
        cli.term.write(offset_format % offset)


storage = {}
exec(be.api.code_load("/bin/_storageutil.py"), storage)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, od, storage)
