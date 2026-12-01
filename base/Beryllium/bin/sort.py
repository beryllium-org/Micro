rename_process("sort")


def sort_lines():
    # exec helper here: top-level assignments are invisible to this function
    # under fpexec's bare exec() (throwaway locals scope).
    helper = {"be": be, "pv": pv, "term": term}
    exec(be.api.code_load("/bin/_scriptutil.py"), helper)
    expand = helper["expand"]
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
            if any(flag not in "nrubfd" for flag in arg[1:]):
                be.based.error(1, prefix=prefix)
                return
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
                source = be.api.fs.open(path, "r")
                if source is None:
                    raise OSError
                with source:
                    lines.extend(line.rstrip("\r\n") for line in source)
            except OSError:
                be.based.error(4, path, prefix=prefix)
                failed = True

    def transform(line):
        # GNU -b strips leading blanks, -d keeps only blanks and
        # alphanumerics, -f folds case
        if "b" in flags:
            line = line.lstrip(" \t")
        if "d" in flags:
            line = "".join(c for c in line if c.isalnum() or c in " \t")
        if "f" in flags:
            line = line.lower()
        return line

    def key(line):
        text = transform(line)
        if "n" in flags:
            try:
                value = float(text)
                if value == value:
                    return (0, value, text)
            except ValueError:
                pass
            return (1, 0, text)
        return text

    lines.sort(key=key, reverse="r" in flags)
    previous = None
    for line in lines:
        if "u" not in flags or line != previous:
            term.write(line)
        previous = line
    be.api.setvar("return", "1" if failed else "0")


be.api.setvar("return", "1")
sort_lines()
