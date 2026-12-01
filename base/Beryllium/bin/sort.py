rename_process("sort")


def sort_lines():
    prefix = f"{colors.blue_t}sort{colors.endc}"
    flags = ""
    operands = []
    options = True
    for arg in be.based.lex(be.api.getvar("argj"))[1:]:
        if options and arg == "--":
            options = False
        elif options and arg in ("-h", "--help"):
            be.api.setvar("argj", "a /usr/share/help/sort.txt")
            be.based.command.fpexec("/bin/cat.py")
            return
        elif options and arg.startswith("-") and arg != "-":
            if any(flag not in "nru" for flag in arg[1:]):
                be.based.error(1, prefix=prefix)
                return
            flags += arg[1:]
        else:
            operands.append(be.api.adv_input(arg[1:]) if arg.startswith("$") else arg)

    if len(operands) > 1:
        be.based.error(1, prefix=prefix)
        return
    if not operands or operands[0] == "-":
        data = be.api.getvar("in")
        if data is None:
            be.based.error(9, prefix=prefix)
            return
        lines = data.split("\n")
        if lines[-1] == "":
            lines.pop()
        lines = [line.rstrip("\r") for line in lines]
    else:
        with be.api.fs.open(operands[0], "r") as source:
            if source is None:
                be.based.error(4, operands[0], prefix=prefix)
                return
            lines = [line.rstrip("\r\n") for line in source]

    def numeric_key(line):
        try:
            value = float(line)
            if value == value:
                return (0, value, line)
        except ValueError:
            pass
        return (1, 0, line)

    lines.sort(key=numeric_key if "n" in flags else None, reverse="r" in flags)
    previous = None
    for line in lines:
        if "u" not in flags or line != previous:
            term.write(line)
        previous = line
    be.api.setvar("return", "0")


be.api.setvar("return", "1")
sort_lines()
