prefix = f"{colors.blue_t}sort{colors.endc}"
flags = ""
operands = []
options = True
for arg in be.based.lex(be.api.getvar("argj"), protect=True)[1:]:
    if options and arg == "--":
        options = False
    elif options and arg in ("-h", "--help"):
        be.api.setvar("argj", "a /usr/share/help/sort.txt")
        be.based.command.fpexec("/bin/cat.py")
        raise CommandExit
    elif options and arg.startswith("-") and arg != "-":
        if any(flag not in "nrubfd" for flag in arg[1:]):
            be.based.error(1, prefix=prefix)
            raise CommandExit
        flags += arg[1:]
    else:
        operands.append(expand(arg))
lines = []
failed = False
for path in operands or ["-"]:
    if path == "-":
        data = be.api.getvar("in")
        if data is None:
            be.based.error(9, prefix=prefix)
            failed = True
            continue
        chunk = data.split("\n")
        if chunk[-1] == "":
            chunk.pop()
        lines.extend(line.rstrip("\r") for line in chunk)
    elif not path:
        be.based.error(4, path, prefix=prefix)
        failed = True
    else:
        try:
            with be.api.fs.open(path, "r") as source:
                if source is None:
                    raise OSError("cannot open file")
                while True:
                    line = source.readline()
                    if not line:
                        break
                    lines.append(line.rstrip("\r\n"))
        except OSError:
            be.based.error(4, path, prefix=prefix)
            failed = True


def key(line):
    if "b" in flags:
        line = line.lstrip(" \t")
    if "d" in flags:
        line = "".join(c for c in line if c.isalnum() or c in " \t")
    if "f" in flags:
        line = line.lower()
    if "n" in flags:
        try:
            value = float(line)
            if value == value:
                return (0, value, line)
        except ValueError:
            pass
        return (1, 0, line)
    return line


lines.sort(key=key, reverse="r" in flags)
previous = None
for line in lines:
    if "u" not in flags or line != previous:
        term.write(line)
    previous = line
be.api.setvar("return", "1" if failed else "0")
