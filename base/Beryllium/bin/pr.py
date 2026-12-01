rename_process("pr")


def pr(cli, args, helpers):
    flags, options, paths = cli.options(args, flags="dnt", values="hlw")
    length = int(options.get("l", ["66"])[-1])
    width = int(options["w"][-1]) if "w" in options else None
    spacing = 2 if "d" in flags else 1
    headers = "t" not in flags
    overhead = 10 if headers else 0
    if length < spacing + overhead or (width is not None and width < 1):
        raise ValueError("invalid page length or width")

    def dated(path):
        from os import stat
        from time import localtime

        epoch = None
        if path != "-":
            epoch = stat(cli.api.fs.resolve(path))[8]
        date = localtime() if epoch is None else localtime(int(epoch))
        year, month, day, hour, minute = date[:5]
        return f"{year:04d}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}"

    for path in paths or ["-"]:
        with cli.inputs([path]) as sources:
            label = options.get("h", [path if path != "-" else ""])[-1]
            timestamp = dated(path) if headers else ""
            page = line_number = body = 0
            available = length - overhead
            for line in sources[0]:
                if cli.term.is_interrupted():
                    raise KeyboardInterrupt
                if headers and body + spacing > available:
                    cli.term.nwrite("\n" * (length - 5 - body))
                    body = 0
                if headers and body == 0:
                    page += 1
                    cli.term.write(f"\n\n{timestamp} {label} Page {page}\n\n")
                text = helpers["line_text"](line)
                if "n" in flags:
                    line_number += 1
                    cli.term.nwrite("%5d\t" % line_number)
                cli.term.write(text if width is None else text[:width])
                if spacing == 2:
                    cli.term.write()
                body += spacing
            if headers and body:
                cli.term.nwrite("\n" * (length - 5 - body))


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, pr)
