rename_process("cut")


def cut():
    # exec helper here: top-level assignments are invisible to this function
    # under fpexec's bare exec() (throwaway locals scope).
    helper = {"be": be, "pv": pv, "term": term}
    exec(be.api.code_load("/bin/_scriptutil.py"), helper)
    expand = helper["expand"]
    prefix = f"{colors.blue_t}cut{colors.endc}"
    args = iter(be.based.lex(be.api.getvar("argj"))[1:])
    delimiter = "\t"
    mode = None
    selection = None
    suppress = False
    operands = []
    options = True

    for arg in args:
        if options and arg == "--":
            options = False
        elif options and arg in ("-h", "--help"):
            be.api.setvar("argj", "a /usr/share/help/cut.txt")
            be.based.command.fpexec("/bin/cat.py")
            return
        elif options and arg == "-s":
            suppress = True
        elif options and arg.startswith(("-d", "-f", "-c")):
            flag = arg[:2]
            value = arg[2:] or next(args, None)
            if value is None:
                be.based.error(9, prefix=prefix)
                return
            if value.startswith("$"):
                value = be.api.adv_input(value[1:])
            if flag == "-d":
                delimiter = value
            else:
                if mode and mode != flag:
                    be.based.error(1, prefix=prefix)
                    return
                mode = flag
                selection = value[1:] if arg[2:3] == "=" else value
        elif options and arg.startswith("-") and arg != "-":
            be.based.error(1, prefix=prefix)
            return
        else:
            operands.append(expand(arg))

    if not selection or len(delimiter) != 1:
        be.based.error(1, prefix=prefix)
        return

    ranges = []
    for part in selection.split(","):
        bounds = part.split("-")
        try:
            if len(bounds) == 1 and part.isdigit():
                start = stop = int(part)
            elif (
                len(bounds) == 2
                and (bounds[0] or bounds[1])
                and all(not bound or bound.isdigit() for bound in bounds)
            ):
                start = int(bounds[0]) if bounds[0] else 1
                stop = int(bounds[1]) if bounds[1] else None
            else:
                raise ValueError
            if start < 1 or (stop is not None and stop < start):
                raise ValueError
        except ValueError:
            term.write(f"{prefix}: invalid field or character range '{part}'")
            return
        ranges.append((start, stop))

    def write_lines(lines):
        for line in lines:
            line = line.rstrip("\r\n")
            if mode == "-f" and delimiter not in line:
                if not suppress:
                    term.write(line)
                continue
            fields = line.split(delimiter) if mode == "-f" else line
            selected = []
            for position, field in enumerate(fields, 1):
                for start, stop in ranges:
                    if position >= start and (stop is None or position <= stop):
                        selected.append(field)
                        break
            term.write((delimiter if mode == "-f" else "").join(selected))

    failed = False
    for path in operands or ["-"]:
        if path == "-":
            data = be.api.getvar("in")
            if data is None:
                be.based.error(9, prefix=prefix)
                failed = True
                continue
            lines = data.split("\n")
            if lines[-1] == "":
                lines.pop()
            write_lines(lines)
        elif not path:
            be.based.error(4, path, prefix=prefix)
            failed = True
            continue
        else:
            try:
                source = be.api.fs.open(path, "r")
                if source is None:
                    raise OSError
                with source:
                    write_lines(source)
            except OSError:
                be.based.error(4, path, prefix=prefix)
                failed = True
                continue
    be.api.setvar("return", "1" if failed else "0")


be.api.setvar("return", "1")
cut()
