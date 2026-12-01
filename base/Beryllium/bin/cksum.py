rename_process("cksum")


def cksum(cli, args, storage):
    _, _, paths = cli.options(args)
    mask = 0xFFFFFFFF
    polynomial = 0x04C11DB7
    table = []
    for nibble in range(16):
        value = nibble << 28
        for _ in range(4):
            carry = bool(value & 0x80000000)
            value = (value << 1) & mask
            if carry:
                value ^= polynomial
        table.append(value)

    def update(crc, byte):
        crc ^= byte << 24
        crc = ((crc << 4) & mask) ^ table[crc >> 28]
        return ((crc << 4) & mask) ^ table[crc >> 28]

    failed = False
    stdin_used = False
    for path in paths or ["-"]:
        crc = length = 0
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
                        for byte in block:
                            crc = update(crc, byte)
                if path == "-":
                    stdin_used = True
        except (OSError, ValueError) as err:
            cli.error(f"{path}: {err}")
            failed = True
            continue

        # POSIX appends the byte length, least significant byte first.
        remaining = length
        while remaining:
            crc = update(crc, remaining & 255)
            remaining >>= 8
        result = f"{crc ^ mask} {length}"
        cli.term.write(result + (" " + path if paths else ""))
    return int(failed)


storage = {}
exec(be.api.code_load("/bin/_storageutil.py"), storage)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, cksum, storage)
