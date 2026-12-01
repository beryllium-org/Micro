rename_process("printf")


def printf(cli, args, helper):
    failed = False
    if args[:1] == ["--"]:
        args = args[1:]
    if not args:
        raise ValueError("missing format")
    format_string = cli.expand(args[0])
    operands = iter(args[1:])
    escape_at = helper["escape_at"]
    operand = next(operands, None)

    def escapes(value):
        out = []
        index = 0
        while index < len(value):
            if value[index] == "\\":
                if value[index + 1 : index + 2] == "c":
                    return "".join(out), True
                part, index = escape_at(value, index, octal_prefix=True)
            else:
                part = value[index]
                index += 1
            out.append(part)
        return "".join(out), False

    while True:
        index = 0
        used_conversion = False
        while index < len(format_string):
            char = format_string[index]
            if char == "\\":
                if format_string[index + 1 : index + 2] == "c":
                    return
                part, index = escape_at(format_string, index)
                cli.term.nwrite(part)
            elif char != "%":
                start = index
                index += 1
                while index < len(format_string) and format_string[index] not in "\\%":
                    index += 1
                cli.term.nwrite(format_string[start:index])
            elif format_string[index + 1 : index + 2] == "%":
                cli.term.nwrite("%")
                index += 2
            else:
                start = index + 1
                index = start
                while index < len(format_string) and format_string[index] in "-+ #0":
                    index += 1
                while index < len(format_string) and format_string[index].isdigit():
                    index += 1
                if format_string[index : index + 1] == ".":
                    index += 1
                    while index < len(format_string) and format_string[index].isdigit():
                        index += 1
                conversion = format_string[index : index + 1]
                if not conversion or conversion not in "sbcdiuoxXfeEgG":
                    raise ValueError("invalid format conversion")
                value = cli.expand(operand) if operand is not None else ""
                operand = next(operands, None)
                used_conversion = True
                stop = False
                if conversion == "b":
                    value, stop = escapes(value)
                    conversion = "s"
                elif conversion == "c":
                    value = value[:1] or "\x00"
                    conversion = "s"
                elif conversion in "diuoxX":
                    digits = value.lstrip("+-")
                    # GNU prints 0 for a bad operand and continues with exit 1.
                    try:
                        if digits.startswith(("0x", "0X")):
                            value = int(value, 16)
                        elif len(digits) > 1 and digits.startswith("0"):
                            value = int(value, 8)
                        else:
                            value = int(value or "0")
                    except ValueError as err:
                        cli.error(err)
                        value = 0
                        failed = True
                    if conversion in "iu":
                        conversion = "d"
                elif conversion != "s":
                    try:
                        value = float(value or "0")
                    except ValueError as err:
                        cli.error(err)
                        value = 0.0
                        failed = True
                cli.term.nwrite(("%" + format_string[start:index] + conversion) % value)
                if stop:
                    return 1 if failed else 0
                index += 1
        if not used_conversion or operand is None:
            return 1 if failed else 0


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, printf)
