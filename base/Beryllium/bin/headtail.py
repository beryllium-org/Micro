args = be.based.lex(be.api.getvar("argj"), protect=True)
name = args[0].rsplit("/", 1)[-1]
prefix = f"{colors.blue_t}{name}{colors.endc}"
be.api.setvar("return", "1")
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
            raise CommandExit
        if arg == "-n":
            try:
                count = next(operands)
            except StopIteration:
                count = ""
        elif arg.startswith("-n"):
            count = arg[2:]
        elif arg[1:2].isdigit():
            count = arg[1:]
        elif arg.startswith("--lines="):
            count = arg.split("=", 1)[1]
        else:
            be.based.error(1, prefix=prefix)
            raise CommandExit
        count = expand(count)
        if not count.isdigit():
            term.write(f"{prefix}: invalid line count '{count}'")
            raise CommandExit
        try:
            limit = int(count)
        except ValueError:
            term.write(f"{prefix}: invalid line count '{count}'")
            raise CommandExit
    else:
        paths.append(expand(arg))

header_written = False
failed = False
for path in paths or ["-"]:
    if path == "-":
        data = be.api.getvar("in")
        if data is None:
            be.based.error(9, prefix=prefix)
            failed = True
            continue
        lines = data.split("\n")
        last = len(lines) - 1
        lines = [
            line + "\n" if index < last else line
            for index, line in enumerate(lines)
            if index < last or line
        ]
    elif not path:
        be.based.error(4, path, prefix=prefix)
        failed = True
        continue
    else:
        try:
            with be.api.fs.open(path, "r") as source:
                if source is None:
                    raise OSError("cannot open file")
                lines = []
                while limit:
                    line = source.readline()
                    if not line:
                        break
                    if name == "head":
                        lines.append(line)
                        if len(lines) >= limit:
                            break
                    elif len(lines) < limit:
                        lines.append(line)
                    else:
                        lines.pop(0)
                        lines.append(line)
        except OSError:
            be.based.error(4, path, prefix=prefix)
            failed = True
            continue
    if len(paths) > 1:
        label = "standard input" if path == "-" else path
        term.write(("\n" if header_written else "") + f"==> {label} <==")
        header_written = True
    if limit:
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
be.api.setvar("return", "1" if failed else "0")
