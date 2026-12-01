rename_process("paste")


def paste(cli, args, helper):
    flags, options, paths = cli.options(args, flags="s", values="d")
    spec = options.get("d", ["\t"])[-1]
    delimiters = []
    index = 0
    while index < len(spec):
        if spec[index : index + 2] == "\\0":
            delimiters.append("")
            index += 2
        elif spec[index] == "\\":
            delimiter, index = helper["escape_at"](spec, index)
            delimiters.append(delimiter)
        else:
            delimiters.append(spec[index])
            index += 1
    if not delimiters:
        delimiters.append("")

    paths = paths or ["-"]
    line_text = helper["line_text"]
    if "s" in flags:
        stdin_used = False
        for path in paths:
            if path == "-" and stdin_used:
                cli.term.write()
                continue
            with cli.inputs([path]) as sources:
                for index, line in enumerate(sources[0]):
                    if index:
                        cli.term.nwrite(delimiters[(index - 1) % len(delimiters)])
                    cli.term.nwrite(line_text(line))
                cli.term.write()
            if path == "-":
                stdin_used = True
    else:
        with cli.inputs(paths) as sources:
            streams = [iter(source) for source in sources]
            while True:
                row = [next(stream, None) for stream in streams]
                if all(line is None for line in row):
                    break
                for index, line in enumerate(row):
                    if index:
                        cli.term.nwrite(delimiters[(index - 1) % len(delimiters)])
                    if line is not None:
                        cli.term.nwrite(line_text(line))
                cli.term.write()


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, paste)
