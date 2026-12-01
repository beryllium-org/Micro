rename_process("uniq")


def uniq(cli, args, helper):
    flags, _, paths = cli.options(args, flags="cdiu")
    path = cli.input_path(paths)
    duplicate = "d" in flags
    single = "u" in flags
    if duplicate and single:
        raise ValueError("-d and -u cannot be combined")

    def write(line, count):
        if (duplicate and count < 2) or (single and count != 1):
            return
        if "c" in flags:
            number = str(count)
            cli.term.nwrite(" " * (7 - len(number)) + number + " ")
        cli.term.write(line)

    with cli.inputs([path]) as sources:
        previous = None
        for line in sources[0]:
            line = helper["line_text"](line)
            key = line.lower() if "i" in flags else line
            if previous == key:
                count += 1
            else:
                if previous is not None:
                    write(group, count)
                previous, group, count = key, line, 1
        if previous is not None:
            write(group, count)


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, uniq)
