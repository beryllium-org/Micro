if args[:1] == ["--"]:
    args = args[1:]
line = " ".join(cli.expand(arg) for arg in args) + "\n" if args else "y\n"
if be.based.silent and getattr(be.based, "_in_driver", False):
    remaining = 2048
    batch = line * max(1, 256 // len(line))
    while remaining:
        block = batch[:remaining]
        cli.term.nwrite(block)
        remaining -= len(block)
    _command_status = 0
else:
    while not cli.term.is_interrupted():
        cli.term.nwrite(line)
    raise KeyboardInterrupt
