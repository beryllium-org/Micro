rename_process("cat")


def concatenate():
    prefix = f"{colors.blue_t}cat{colors.endc}"
    paths = be.based.lex(be.api.getvar("argj"))[1:]
    if paths and paths[0] == "--":
        paths.pop(0)
    failed = False
    for path in paths or ["-"]:
        if path.startswith("$"):
            path = be.api.adv_input(path[1:])
        if path == "-":
            data = be.api.getvar("in")
            if data is None:
                be.based.error(9, prefix=prefix)
                failed = True
            else:
                term.nwrite(data)
        elif not path:
            be.based.error(4, path, prefix=prefix)
            failed = True
        else:
            try:
                with be.api.fs.open(path, "r") as source:
                    if source is None:
                        raise OSError
                    for line in source:
                        term.nwrite(line)
            except OSError:
                be.based.error(4, path, prefix=prefix)
                failed = True
    be.api.setvar("return", "1" if failed else "0")


concatenate()
