rename_process("fold")


def fold(cli, args, helper):
    flags, options, files = cli.options(args, flags="bs", values="w")
    width = int(options.get("w", ["80"])[-1])
    if width < 1:
        raise ValueError("width must be positive")
    byte_width = "b" in flags
    word_wrap = "s" in flags

    def advance(column, char):
        if byte_width:
            return column + len(char.encode("utf-8"))
        if char == "\t":
            return column + 8 - column % 8
        if char == "\b":
            return max(0, column - 1)
        if char == "\r":
            return 0
        return column + 1

    def wrap(line):
        buffer = []
        column = blank = 0
        for char in line:
            if char == "\n":
                cli.term.write("".join(buffer))
                buffer = []
                break
            if buffer and advance(column, char) > width:
                split = blank if word_wrap and blank else len(buffer)
                cli.term.write("".join(buffer[:split]))
                buffer = buffer[split:]
                column = blank = 0
                for index, remaining in enumerate(buffer, 1):
                    column = advance(column, remaining)
                    if remaining in " \t":
                        blank = index
                if buffer and advance(column, char) > width:
                    cli.term.write("".join(buffer))
                    buffer = []
                    column = blank = 0
            buffer.append(char)
            column = advance(column, char)
            if char in " \t":
                blank = len(buffer)
        if buffer:
            cli.term.nwrite("".join(buffer))

    with cli.inputs([cli.input_path(files)]) as sources:
        for line in sources[0]:
            wrap(line)


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, fold)
