rename_process("csplit")


def csplit(cli, args, storage):
    flags, options, paths = cli.options(args, flags="ksz", values="fn")
    if len(paths) < 2:
        raise ValueError("expected an input and at least one split pattern")
    prefix = options.get("f", ["xx"])[-1]
    digits = int(options.get("n", ["2"])[-1])
    if not prefix or not 1 <= digits <= 16:
        raise ValueError("nonempty prefix and suffix length 1–16 required")

    patterns = []
    for value in paths[1:]:
        if value.startswith("{") and value.endswith("}"):
            if not patterns or patterns[-1][4] is not None:
                raise ValueError("repeat must follow a split pattern")
            count = value[1:-1]
            repeat = -1 if count == "*" else int(count)
            if repeat < 0 and (count != "*" or patterns[-1][2]):
                raise ValueError("invalid repeat for this pattern")
            patterns[-1][4] = repeat
        elif value[:1] in ("/", "%"):
            try:
                from re import compile as regex
            except ImportError:
                raise ValueError("regular expressions are unavailable on this board")

            end = value.rfind(value[0])
            if end <= 0:
                raise ValueError("missing end of regular expression")
            offset = int(value[end + 1 :] or "0")
            if offset < 0:
                raise ValueError("negative regular expression offsets are unavailable")
            try:
                match = regex(value[1:end])
            except Exception:
                raise ValueError("invalid regular expression")
            patterns.append([None, match, value[0] == "%", offset, None])
        else:
            number = int(value)
            if number <= 0:
                raise ValueError("line numbers start at 1")
            patterns.append([number, None, False, 0, None])

    def filename(part):
        suffix = ("%0" + str(digits) + "d") % part
        return storage["absolute"](cli.api.fs, prefix + suffix)

    made = 0
    number = 1
    last_match = 0
    with storage["binary_input"](cli, paths[0]) as source:
        current = source.readline()
        with storage["Writable"](filename(0)):

            def section(target, match, suppress, offset, optional=False):
                nonlocal made, number, last_match, current
                output = None
                length = 0
                found = False
                try:
                    while current:
                        if cli.term.is_interrupted():
                            raise KeyboardInterrupt
                        if match is not None and number > last_match:
                            if match.search(current.decode("utf-8").rstrip("\r\n")):
                                last_match = number
                                target = number + offset
                                match = None
                        if match is None and target is not None and number >= target:
                            if number != target:
                                raise ValueError("line numbers must increase")
                            found = True
                            break
                        if not suppress:
                            if output is None:
                                output = open(filename(made), "xb")
                                made += 1
                            storage["write"](output, current)
                            length += len(current)
                        current = source.readline()
                        number += 1
                    if (
                        not found
                        and (match is not None or target is not None)
                        and not optional
                    ):
                        raise ValueError("split pattern did not match an input line")
                    if not suppress and output is None and "z" not in flags:
                        output = open(filename(made), "xb")
                        made += 1
                finally:
                    if output is not None:
                        output.close()
                if output is not None and "s" not in flags:
                    cli.term.write(str(length))
                return found

            try:
                exhausted = False
                for target, match, suppress, offset, repeat in patterns:
                    interval = target
                    count = 0
                    while True:
                        optional = repeat == -1 and count > 0
                        if not section(target, match, suppress, offset, optional):
                            exhausted = True
                            break
                        if repeat is None or count == repeat:
                            break
                        count += 1
                        if interval is not None:
                            target += interval
                    if exhausted:
                        break
                if not exhausted:
                    section(None, None, False, 0)
            except BaseException:
                if "k" not in flags:
                    for part in range(made):
                        storage["cleanup"](filename(part))
                raise


storage = {}
exec(be.api.code_load("/bin/_storageutil.py"), storage)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, csplit, storage)
