rename_process("sum")


def sum_files(cli, args, storage):
    flags, _, paths = cli.options(args, flags="rs")
    sysv = bool(flags and flags[-1] == "s")
    capacity = 512 if sysv else 1024
    failed = False
    stdin_used = False
    for path in paths or ["-"]:
        value = length = 0
        try:
            if path != "-" or not stdin_used:
                with storage["binary_input"](cli, path) as source:
                    while True:
                        if cli.term.is_interrupted():
                            raise KeyboardInterrupt
                        block = source.read(storage["CHUNK"])
                        if not block:
                            break
                        length += len(block)
                        if sysv:
                            value += sum(block)
                        else:
                            for byte in block:
                                shifted = (value >> 1) | ((value & 1) << 15)
                                value = (shifted + byte) & 65535
                if path == "-":
                    stdin_used = True
        except (OSError, ValueError) as err:
            cli.error(f"{path}: {err}")
            failed = True
            continue
        if sysv:
            while value >> 16:
                value = (value & 65535) + (value >> 16)
        blocks = (length + capacity - 1) // capacity
        result = f"{value} {blocks}" if sysv else "%05d %5d" % (value, blocks)
        cli.term.write(result + (" " + path if paths else ""))
    return int(failed)


storage = {}
exec(be.api.code_load("/bin/_storageutil.py"), storage)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, sum_files, storage)
