rename_process("uniq")


def uniq(cli, args, helper):
    flags, options, paths = cli.options(args, flags="cdiu", values="fsw")
    if len(paths) > 2:
        raise ValueError("expected at most two operands")
    path = paths[0] if paths else "-"
    duplicate = "d" in flags
    single = "u" in flags
    if duplicate and single:
        raise ValueError("-d and -u cannot be combined")
    skip_fields = int(options.get("f", ["0"])[-1])
    skip_chars = int(options.get("s", ["0"])[-1])
    width = options.get("w")
    width = int(width[-1]) if width else None
    output = None
    if len(paths) > 1:
        output = cli.api.fs.open(paths[1], "w")
        if output is None:
            raise OSError(f"cannot open '{paths[1]}'")

    def key(line):
        text = line
        for _ in range(skip_fields):
            text = text.lstrip(" \t")
            index = 0
            while index < len(text) and text[index] not in " \t":
                index += 1
            text = text[index:]
        if skip_chars:
            text = text[skip_chars:]
        if width is not None:
            text = text[:width]
        return text.lower() if "i" in flags else text

    def write(line, count):
        if (duplicate and count < 2) or (single and count != 1):
            return
        text = line
        if "c" in flags:
            number = str(count)
            text = " " * (7 - len(number)) + number + " " + line
        if output is None:
            cli.term.write(text)
        else:
            output.write(text + "\n")

    try:
        with cli.inputs([path]) as sources:
            previous = None
            group = None
            count = 0
            for line in sources[0]:
                if cli.term.is_interrupted():
                    raise KeyboardInterrupt
                line = helper["line_text"](line)
                current = key(line)
                if current == previous:
                    count += 1
                else:
                    if previous is not None:
                        write(group, count)
                    previous, group, count = current, line, 1
            if previous is not None:
                write(group, count)
    finally:
        if output is not None:
            output.close()


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, uniq)
