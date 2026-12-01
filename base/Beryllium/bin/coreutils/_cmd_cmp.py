_command_status = 0
try:
    flags, _, paths = cli.options(args, flags="s")
    if len(paths) != 2 or paths == ["-", "-"]:
        raise ValueError("expected two inputs and at most one '-'")
    byte = line = 1
    with storage["binary_input"](cli, paths[0]) as first:
        with storage["binary_input"](cli, paths[1]) as second:
            while True:
                if cli.term.is_interrupted():
                    raise KeyboardInterrupt
                a = first.read(storage["CHUNK"])
                b = second.read(storage["CHUNK"])
                if a == b:
                    if not a:
                        _command_status = 0
                        break
                    byte += len(a)
                    line += a.count(b"\n")
                    continue
                if "s" not in flags:
                    for index in range(min(len(a), len(b))):
                        if a[index] != b[index]:
                            line += a[:index].count(b"\n")
                            prefix = f"{paths[0]} {paths[1]} differ"
                            cli.term.write(
                                f"{prefix}: byte {byte + index}, line {line}"
                            )
                            break
                    else:
                        shorter = paths[0] if len(a) < len(b) else paths[1]
                        end = byte + min(len(a), len(b)) - 1
                        cli.term.write(f"cmp: EOF on '{shorter}' after byte {end}")
                _command_status = 1
                break
except (OSError, ValueError) as err:
    cli.error(err)
    _command_status = 2
