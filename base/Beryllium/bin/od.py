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

    def gcd(a, b):
        while b:
            a, b = b, a % b
        return a

    lcm = 1
    for _, size in formats:
        lcm = lcm * size // gcd(lcm, size)
    if "w" in options:
        width = quantity(options["w"][-1])
        if width < 1:
            raise ValueError(f"invalid -w argument '{options['w'][-1]}'")
    else:
        width = 16
    if width % lcm:
        cli.error(f"warning: invalid width {width}; using {lcm} instead")
        width = lcm

    # Each format spans the same total width; excess padding is spread
    # evenly over its fields, as GNU od does.
    layouts = []
    span = 0
    for kind, size in formats:
        count = width // size
        if kind in "ac":
            field_width = 3
        elif kind == "x":
            field_width = size * 2
        elif kind == "o":
            field_width = (size * 8 + 2) // 3
        else:
            field_width = {1: 3, 2: 5, 4: 10}[size] + (kind == "d")
        span = max(span, (field_width + 1) * count)
        layouts.append([kind, size, count, field_width])
    for entry in layouts:
        entry.append(span - entry[3] * entry[2])

    def pad_at(fields, index, pad):
        return pad // fields * index + pad % fields * index // fields

    def token(row, start, kind, size):
        byte = row[start]
        if kind == "a":
            byte &= 127
            if byte < 32:
                return named[byte]
            return {32: "sp", 127: "del"}.get(byte, chr(byte))
        if kind == "c":
            value = escapes.get(byte)
            if value is None:
                return chr(byte) if 32 <= byte < 127 else "%03o" % byte
            return value
        value = 0
        for index in range(start + size - 1, start - 1, -1):
            value = (value << 8) | (row[index] if index < len(row) else 0)
        if kind == "x":
            return ("%0" + str(size * 2) + "x") % value
        if kind == "o":
            return ("%0" + str((size * 8 + 2) // 3) + "o") % value
        if kind == "u":
            return "%d" % value
        if value & (1 << (size * 8 - 1)):
            value -= 1 << (size * 8)
        return "%d" % value

    blank = offsets[radix] % 0 if offsets[radix] else ""
    indent = " " * len(blank)

    def show(row, offset):
        nonlocal previous, abbreviated
        if "v" not in flags and row == previous:
            if not abbreviated:
                cli.term.write("*")
                abbreviated = True
            return
        lead = offsets[radix] % offset if offsets[radix] else ""
        for kind, size, count, field_width, pad in layouts:
            line = lead
            for rank, start in enumerate(range(0, len(row), size), 1):
                spot = count - rank + 1
                pitch = (
                    pad_at(count, spot, pad)
                    - pad_at(count, spot - 1, pad)
                    + field_width
                )
                text = token(row, start, kind, size)
                line += " " * (pitch - len(text)) + text
            cli.term.write(line)
            lead = indent
        previous = row
        abbreviated = False

    offset = 0
    previous = None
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
    if offsets[radix]:
        cli.term.write(offsets[radix] % offset)


storage = {}
exec(be.api.code_load("/bin/_storageutil.py"), storage)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, od, storage)
