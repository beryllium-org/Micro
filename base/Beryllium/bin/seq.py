rename_process("seq")


def sequence():
    # exec helper here: top-level assignments are invisible to this function
    # under fpexec's bare exec() (throwaway locals scope).
    helper = {"be": be, "pv": pv, "term": term}
    exec(be.api.code_load("/bin/_scriptutil.py"), helper)
    expand = helper["expand"]
    prefix = f"{colors.blue_t}seq{colors.endc}"
    args = iter(be.based.lex(be.api.getvar("argj"))[1:])
    separator = "\n"
    operands = []
    options = True

    for arg in args:
        if options and arg == "--":
            options = False
        elif options and arg in ("-h", "--help"):
            be.api.setvar("argj", "a /usr/share/help/seq.txt")
            be.based.command.fpexec("/bin/cat.py")
            return
        elif options and arg.startswith("--separator"):
            if arg == "--separator":
                separator = next(args, None)
                if separator is None:
                    be.based.error(9, prefix=prefix)
                    return
            elif arg.startswith("--separator="):
                separator = arg.split("=", 1)[1]
            else:
                be.based.error(1, prefix=prefix)
                return
        elif options and arg.startswith("-s"):
            separator = arg[2:] or next(args, None)
            if separator is None:
                be.based.error(9, prefix=prefix)
                return
        else:
            operands.append(expand(arg))

    if not operands:
        be.based.error(9, prefix=prefix)
        return
    if len(operands) > 3:
        be.based.error(1, prefix=prefix)
        return
    try:
        numbers = [int(operand) for operand in operands]
    except ValueError:
        be.based.error(1, prefix=prefix)
        return
    first = numbers[0] if len(numbers) > 1 else 1
    increment = numbers[1] if len(numbers) == 3 else 1
    last = numbers[-1]
    if increment == 0:
        be.based.error(1, prefix=prefix)
        return
    if separator.startswith("$"):
        separator = be.api.adv_input(separator[1:])

    width = 0
    for operand in operands:
        digits = operand.lstrip("+-")
        if len(digits) > 1 and digits.startswith("0"):
            width = max(width, len(operand))

    value = first
    while value <= last if increment > 0 else value >= last:
        if term.is_interrupted():
            raise KeyboardInterrupt
        if value != first:
            term.nwrite(separator)
        digits = str(abs(value))
        sign = "-" if value < 0 else ""
        term.nwrite(sign + "0" * (width - len(sign) - len(digits)) + digits)
        value += increment
    if value != first:
        term.write()
    be.api.setvar("return", "0")


be.api.setvar("return", "1")
sequence()
