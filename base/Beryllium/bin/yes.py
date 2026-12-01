rename_process("yes")


def yes(cli, args, helpers):
    if args[:1] == ["--"]:
        args = args[1:]
    line = " ".join(cli.expand(arg) for arg in args) + "\n" if args else "y\n"
    # Micro runs pipeline stages consecutively with a 2048-character capture.
    if be.based.silent and getattr(be.based, "_in_driver", False):
        remaining = 2048
        batch = line * max(1, 256 // len(line))
        while remaining:
            block = batch[:remaining]
            cli.term.nwrite(block)
            remaining -= len(block)
        return 0
    while not cli.term.is_interrupted():
        cli.term.nwrite(line)
    raise KeyboardInterrupt


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, yes)
