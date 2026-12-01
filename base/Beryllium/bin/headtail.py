def select_lines():
    args = be.based.lex(be.api.getvar("argj"))
    name = args[0].rsplit("/", 1)[-1]
    rename_process(name)
    prefix = f"{colors.blue_t}{name}{colors.endc}"
    be.api.setvar("return", "1")

    helper = {"be": be, "pv": pv, "term": term}
    exec(be.api.code_load("/bin/_scriptutil.py"), helper)
    expand = helper["expand"]
    limit = 10
    paths = []
    options = True
    operands = iter(args[1:])
    for arg in operands:
        if options and arg == "--":
            options = False
        elif options and arg.startswith("-") and arg != "-":
            if arg in ("-h", "--help"):
                be.api.setvar("argj", f"a /usr/share/man/{name}.man")
                be.based.command.fpexec("/bin/cat.py")
                return
            if arg == "-n":
                count = next(operands, "")
            elif arg.startswith("-n"):
                count = arg[2:]
            elif arg[1:2].isdigit():
                # GNU shorthand: head -N / tail -N means -n N
                count = arg[1:]
            elif arg.startswith("--lines="):
                count = arg.split("=", 1)[1]
            else:
                be.based.error(1, prefix=prefix)
                return
            if count.startswith("$"):
                count = be.api.adv_input(count[1:])
            if not count.isdigit():
                term.write(f"{prefix}: invalid line count '{count}'")
                return
            try:
                limit = int(count)
            except ValueError:
                term.write(f"{prefix}: invalid line count '{count}'")
                return
        else:
            paths.append(expand(arg))

    def stdin_lines(data):
        lines = data.split("\n")
        last = len(lines) - 1
        for index, line in enumerate(lines):
            if index < last:
                yield line + "\n"
            elif line:
                yield line

    def write_lines(lines):
        if not limit:
            return
        if name == "head":
            for index, line in enumerate(lines, 1):
                term.nwrite(line)
                if index == limit:
                    break
        else:
            recent = []
            oldest = 0
            for line in lines:
                if len(recent) < limit:
                    recent.append(line)
                else:
                    recent[oldest] = line
                    oldest = (oldest + 1) % limit
            for index in range(len(recent)):
                term.nwrite(recent[(oldest + index) % len(recent)])

    header_written = False

    def write_input(path, lines):
        nonlocal header_written
        if len(paths) > 1:
            label = "standard input" if path == "-" else path
            term.write(("\n" if header_written else "") + f"==> {label} <==")
            header_written = True
        write_lines(lines)

    failed = False
    for path in paths or ["-"]:
        if path == "-":
            data = be.api.getvar("in")
            if data is None:
                be.based.error(9, prefix=prefix)
                failed = True
            else:
                write_input(path, stdin_lines(data))
        elif not path:
            be.based.error(4, path, prefix=prefix)
            failed = True
        else:
            try:
                source = be.api.fs.open(path, "r")
                if source is None:
                    raise OSError
                with source:
                    write_input(path, source)
            except OSError:
                be.based.error(4, path, prefix=prefix)
                failed = True

    be.api.setvar("return", "1" if failed else "0")


select_lines()
