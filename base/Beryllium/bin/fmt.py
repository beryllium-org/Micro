rename_process("fmt")


def fmt(cli, args, helpers):
    flags, options, paths = cli.options(args, flags="s", values="w")
    width = int(options.get("w", ["75"])[-1])
    if width < 1:
        raise ValueError("width must be positive")

    for path in paths or ["-"]:
        with cli.inputs([path]) as sources:
            line = ""
            indent = ""
            for raw in sources[0]:
                if cli.term.is_interrupted():
                    raise KeyboardInterrupt
                text = raw.rstrip("\r\n")
                words = text.split()
                if not words:
                    if line:
                        cli.term.write(line)
                        line = ""
                    cli.term.write()
                    continue
                prefix = text[: len(text) - len(text.lstrip(" \t"))]
                if line and (prefix != indent or "s" in flags):
                    cli.term.write(line)
                    line = ""
                indent = prefix
                goal = width * 93 // 100  # GNU fmt fills to ~93% (LEEWAY)
                for word in words:
                    if line and len(line) + 1 + len(word) > goal:
                        cli.term.write(line)
                        line = ""
                    line = line + " " + word if line else indent + word
            if line:
                cli.term.write(line)


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, fmt)
