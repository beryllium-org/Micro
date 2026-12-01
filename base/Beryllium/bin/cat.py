rename_process("cat")


def concatenate():
    # helper must be exec'd inside this function: fpexec's bare exec() gives
    # scripts a throwaway locals scope, so top-level assignments are invisible
    # to functions (their globals are the be module namespace).
    helper = {"be": be, "pv": pv, "term": term}
    exec(be.api.code_load("/bin/_scriptutil.py"), helper)
    expand = helper["expand"]
    prefix = f"{colors.blue_t}cat{colors.endc}"
    paths = be.based.lex(be.api.getvar("argj"))[1:]
    if "--" in paths:
        # only the first -- ends options; later ones are operands
        paths.pop(paths.index("--"))
    failed = False
    for path in paths or ["-"]:
        path = expand(path)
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
                source = be.api.fs.open(path, "r")
                if source is None:
                    raise OSError
                with source:
                    for line in source:
                        term.nwrite(line)
            except OSError:
                be.based.error(4, path, prefix=prefix)
                failed = True
    be.api.setvar("return", "1" if failed else "0")


concatenate()
