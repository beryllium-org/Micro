rename_process(be.based.lex(be.api.getvar("argj"))[0])


def tabs(cli, args, helpers):
    convert = cli.name == "expand"
    normalized = []
    index = 0
    while index < len(args):
        arg = args[index]
        if arg == "--initial" and convert:
            normalized.append("-i")
        elif arg == "--first-only" and not convert:
            normalized.append("-I")
        elif arg == "--all" and not convert:
            normalized.append("-a")
        elif arg.startswith("--tabs="):
            normalized.extend(("-t", arg.split("=", 1)[1]))
        elif arg == "--tabs" and index + 1 < len(args):
            normalized.extend(("-t", args[index + 1]))
            index += 1
        else:
            normalized.append(arg)
        index += 1
    flags, options, paths = cli.options(
        normalized, flags="i" if convert else "aI", values="t"
    )
    stops = [
        int(value) for value in options.get("t", ["8"])[-1].replace(",", " ").split()
    ]
    if (
        not stops
        or stops[0] < 1
        or any(left >= right for left, right in zip(stops, stops[1:]))
    ):
        raise ValueError("tab stops must be positive and increasing")

    def next_stop(column):
        if len(stops) == 1:
            return column + stops[0] - column % stops[0]
        for stop in stops:
            if stop > column:
                return stop
        return column + 1

    def expand(line):
        output = []
        column = 0
        leading = True
        for char in line:
            if char == "\t":
                stop = next_stop(column)
                if leading or "i" not in flags:
                    output.append(" " * (stop - column))
                else:
                    output.append("\t")
                column = stop
            else:
                output.append(char)
                if char == "\b":
                    column = max(0, column - 1)
                else:
                    column += 1
                    if char != " ":
                        leading = False
        return "".join(output)

    def unexpand(line):
        output = []
        column = index = 0
        all_spaces = ("a" in flags or "t" in options) and "I" not in flags
        leading = True
        while index < len(line):
            char = line[index]
            if char in " \t" and (leading or all_spaces):
                start = index
                end = column
                while index < len(line) and line[index] in " \t":
                    end = next_stop(end) if line[index] == "\t" else end + 1
                    index += 1
                original = line[start:index]
                if not leading and original == " ":
                    output.append(original)
                    column = end
                    continue
                while column < end:
                    stop = next_stop(column)
                    tab_available = len(stops) == 1 or column < stops[-1]
                    if (
                        tab_available
                        and stop <= end
                        and (stop - column > 1 or "\t" in original)
                    ):
                        output.append("\t")
                        column = stop
                    else:
                        output.append(" ")
                        column += 1
            else:
                output.append(char)
                if char == "\b":
                    column = max(0, column - 1)
                elif char == "\t":
                    column = next_stop(column)
                else:
                    column += 1
                if char not in " \t":
                    leading = False
                index += 1
        return "".join(output)

    transform = expand if convert else unexpand
    for path in paths or ["-"]:
        with cli.inputs([path]) as sources:
            for line in sources[0]:
                if cli.term.is_interrupted():
                    raise KeyboardInterrupt
                cli.term.nwrite(transform(line))


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, tabs)
