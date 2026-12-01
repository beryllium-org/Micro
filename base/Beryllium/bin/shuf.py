rename_process("shuf")


def shuf(cli, args, helpers):
    from os import urandom

    flags, options, paths = cli.options(args, flags="er", values="in")
    count = int(options["n"][-1]) if "n" in options else None
    if count is not None and count < 0:
        raise ValueError("count must be nonnegative")
    repeat = "r" in flags

    def pick(size):
        bytes_needed, space = 1, 256
        while space < size:
            bytes_needed += 1
            space <<= 8
        limit = space - space % size
        while True:
            candidate = int.from_bytes(urandom(bytes_needed), "big")
            if candidate < limit:
                return candidate % size

    def sample(source):
        values = []
        for index, line in enumerate(source):
            if cli.term.is_interrupted():
                raise KeyboardInterrupt
            line = helpers["line_text"](line)
            if repeat or count is None or len(values) < count:
                values.append(line)
            elif count:
                chosen = pick(index + 1)
                if chosen < count:
                    values[chosen] = line
        return values

    low = None
    entries = []
    if "i" in options:
        if "e" in flags or paths:
            raise ValueError("range input excludes files and -e")
        bounds = options["i"][-1].split("-")
        if len(bounds) != 2 or not all(value.isdigit() for value in bounds):
            raise ValueError("-i expects a nonnegative LOW-HIGH range")
        low, high = int(bounds[0]), int(bounds[1])
        size = high - low + 1
        if size < 1:
            raise ValueError("range endpoints are reversed")
    else:
        if "e" in flags:
            entries = paths
        elif count != 0:
            with cli.inputs([cli.input_path(paths)]) as sources:
                entries = sample(sources[0])
        size = len(entries)

    if count == 0:
        return
    if not size:
        if repeat:
            raise ValueError("cannot repeat an empty input")
        return
    total = count if repeat else min(count, size) if count is not None else size
    swaps = {}
    capture = be.based.silent and getattr(be.based, "_in_driver", False)
    remaining = 2048 if capture else None
    sent = 0
    while total is None or sent < total:
        if cli.term.is_interrupted():
            raise KeyboardInterrupt
        index = pick(size)
        if low is None:
            text = entries[index]
            if not repeat:
                entries[index] = entries[-1]
                entries.pop()
        elif repeat:
            text = str(low + index)
        else:
            last = size - 1
            text = str(low + swaps.get(index, index))
            swaps[index] = swaps.get(last, last)
            swaps.pop(last, None)
        if remaining is None:
            cli.term.write(text)
        else:
            line = text + "\n"
            cli.term.nwrite(line[:remaining])
            remaining -= min(remaining, len(line))
            if not remaining:
                return
        if not repeat:
            size -= 1
        sent += 1


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, shuf)
