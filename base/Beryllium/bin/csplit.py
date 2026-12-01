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
    last_number = None
    for value in paths[1:]:
        if value.startswith("{") and value.endswith("}"):
            if not patterns or patterns[-1][5] is not None:
                raise ValueError("repeat must follow a split pattern")
            count = value[1:-1]
            if count == "*":
                repeat = -1
            else:
                repeat = int(count)
                if repeat < 0:
                    raise ValueError("invalid repeat for this pattern")
            patterns[-1][5] = repeat
        elif value[:1] in ("/", "%"):
            try:
                from re import compile as regex
            except ImportError:
                raise ValueError("regular expressions are unavailable on this board")

            end = value.rfind(value[0])
            if end <= 0:
                raise ValueError("missing end of regular expression")
            offset = int(value[end + 1 :] or "0")
            try:
                match = regex(value[1:end])
            except Exception:
                raise ValueError("invalid regular expression")
            patterns.append([value, True, match, value[0] == "%", offset, None])
        else:
            number = int(value)
            if number <= 0:
                raise ValueError("line numbers start at 1")
            if last_number is not None:
                if number < last_number:
                    raise ValueError(
                        f"line number '{value}' is smaller than preceding"
                        f" line number, {last_number}"
                    )
                if number == last_number:
                    cli.error(
                        f"warning: line number '{value}' is the same as"
                        " preceding line number"
                    )
            last_number = number
            patterns.append([value, False, None, False, number, None])

    def filename(part):
        suffix = ("%0" + str(digits) + "d") % part
        return storage["absolute"](cli.api.fs, prefix + suffix)

    made = 0
    current_line = 0
    next_number = 1
    pool = []  # lines not yet claimed, as (number, bytes)
    out_file = None
    out_len = 0

    def save_line(line):
        nonlocal made, out_file, out_len
        if out_file is None:
            out_file = open(filename(made), "xb")
            made += 1
            out_len = 0
        storage["write"](out_file, line)
        out_len += len(line)

    def close_section(suppress):
        nonlocal made, out_file
        if out_file is not None:
            out_file.close()
            out_file = None
            if "s" not in flags:
                cli.term.write(str(out_len))
        elif not suppress and "z" not in flags:
            open(filename(made), "xb").close()
            made += 1
            if "s" not in flags:
                cli.term.write("0")

    def claim_to(limit, suppress, spec, suffix=""):
        nonlocal next_number
        # Write or discard every unclaimed line before line LIMIT.
        while True:
            if pool and pool[0][0] < limit:
                _, line = pool.pop(0)
                if not suppress:
                    save_line(line)
            elif not pool:
                line = source.readline()
                if not line:
                    if next_number < limit:
                        raise ValueError(f"'{spec}': line number out of range{suffix}")
                    break
                pool.append((next_number, line))
                next_number += 1
            else:
                break
        if pool and pool[0][0] > limit:
            raise ValueError(f"'{spec}': line number out of range{suffix}")

    def process_regexp(spec, regex, suppress, offset, optional, suffix=""):
        nonlocal current_line, next_number
        while True:
            num = current_line + 1
            line = None
            if pool and pool[-1][0] >= num and num >= pool[0][0]:
                line = pool[num - pool[0][0]][1]
            if line is None:
                line = source.readline()
                if not line:
                    if optional:
                        if not suppress:
                            while pool:
                                save_line(pool.pop(0)[1])
                            close_section(False)
                        return "done"
                    if not suppress:
                        while pool:
                            save_line(pool.pop(0)[1])
                        close_section(False)
                    raise ValueError(f"'{spec}': match not found{suffix}")
                pool.append((next_number, line))
                next_number += 1
            current_line = num
            if regex.search(line.decode("utf-8").rstrip("\r\n")):
                break
            if offset >= 0:
                _, scanned = pool.pop(0)
                if not suppress:
                    save_line(scanned)
        limit = num + offset
        claim_to(limit, suppress, spec, suffix)
        close_section(suppress)
        if offset > 0:
            current_line = limit
        return "matched"

    with storage["binary_input"](cli, paths[0]) as source:
        finished = False
        try:
            for spec, is_regex, regex, suppress, offset, repeat in patterns:
                count = 0
                while True:
                    suffix = f" on repetition {count}" if count else ""
                    if is_regex:
                        if (
                            process_regexp(
                                spec,
                                regex,
                                suppress,
                                offset,
                                repeat == -1 and count > 0,
                                suffix,
                            )
                            == "done"
                        ):
                            finished = True
                            break
                    else:
                        claim_to(offset * (count + 1), False, spec, suffix)
                        close_section(False)
                        if not pool:
                            # GNU reports the boundary at end of input.
                            raise ValueError(
                                f"'{spec}': line number out of range{suffix}"
                            )
                    if repeat is None or count == repeat:
                        break
                    count += 1
                if finished:
                    break
            if not finished:
                while pool:
                    save_line(pool.pop(0)[1])
                while True:
                    line = source.readline()
                    if not line:
                        break
                    save_line(line)
                close_section(False)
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
