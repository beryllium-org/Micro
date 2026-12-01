rename_process("tac")


def tac(cli, args, helper):
    _, _, paths = cli.options(args)

    def reverse_file(source):
        source.seek(0, 2)
        position = source.tell()
        pending = trailing = b""
        while position > 0:
            length = min(position, 512)
            position -= length
            source.seek(position)
            parts = (source.read(length) + pending).split(b"\n")
            if len(parts) > 1:
                end = parts[-1] + trailing
                if end:
                    cli.term.nwrite(end.decode("utf-8"))
                trailing = b"\n"
                for index in range(len(parts) - 2, 0, -1):
                    cli.term.nwrite(parts[index].decode("utf-8") + "\n")
            pending = parts[0]
        if pending or trailing:
            cli.term.nwrite((pending + trailing).decode("utf-8"))

    failed = False
    stdin_used = False
    for path in paths or ["-"]:
        try:
            if path == "-":
                if not stdin_used:
                    lines = list(helper["text_lines"](cli.stdin()))
                    for line in reversed(lines):
                        cli.term.nwrite(line)
                    stdin_used = True
            else:
                with cli.inputs([path], "rb") as sources:
                    reverse_file(sources[0])
        except OSError as err:
            cli.error(f"{path}: {err}")
            failed = True
    return int(failed)


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, tac)
