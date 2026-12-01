rename_process("b2sum")


def b2sum(cli, args, storage):
    # BLAKE2b parameters and word schedule from RFC 7693.
    iv = (
        0x6A09E667F3BCC908,
        0xBB67AE8584CAA73B,
        0x3C6EF372FE94F82B,
        0xA54FF53A5F1D36F1,
        0x510E527FADE682D1,
        0x9B05688C2B3E6C1F,
        0x1F83D9ABFB41BD6B,
        0x5BE0CD19137E2179,
    )
    schedule = (
        (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15),
        (14, 10, 4, 8, 9, 15, 13, 6, 1, 12, 0, 2, 11, 7, 5, 3),
        (11, 8, 12, 0, 5, 2, 15, 13, 10, 14, 3, 6, 7, 1, 9, 4),
        (7, 9, 3, 1, 13, 12, 11, 14, 2, 6, 5, 10, 4, 0, 15, 8),
        (9, 0, 5, 7, 2, 4, 10, 15, 14, 1, 11, 12, 6, 8, 3, 13),
        (2, 12, 6, 10, 0, 11, 8, 3, 4, 13, 7, 5, 15, 14, 1, 9),
        (12, 5, 1, 15, 14, 13, 4, 10, 0, 7, 6, 3, 9, 2, 8, 11),
        (13, 11, 7, 14, 12, 1, 3, 9, 5, 0, 15, 4, 8, 6, 2, 10),
        (6, 15, 14, 9, 11, 3, 0, 8, 12, 2, 13, 7, 1, 4, 10, 5),
        (10, 2, 8, 4, 7, 6, 1, 5, 15, 11, 9, 14, 3, 12, 13, 0),
    )
    lanes = (
        (0, 4, 8, 12),
        (1, 5, 9, 13),
        (2, 6, 10, 14),
        (3, 7, 11, 15),
        (0, 5, 10, 15),
        (1, 6, 11, 12),
        (2, 7, 8, 13),
        (3, 4, 9, 14),
    )
    mask = (1 << 64) - 1
    flags, options, paths = cli.options(args, flags="bct", values="l")
    bits = int(options.get("l", ["512"])[-1])
    if bits < 8 or bits > 512 or bits % 8:
        raise ValueError("digest length must be a multiple of 8 from 8–512")

    def rotate(word, amount):
        return (word >> amount) | ((word << (64 - amount)) & mask)

    def digest(source, size):
        state = list(iv)
        state[0] ^= 0x01010000 | size
        block = source.read(128)
        total = 0
        while True:
            if cli.term.is_interrupted():
                raise KeyboardInterrupt
            following = source.read(128)
            total += len(block)
            padded = block + bytes(128 - len(block))
            words = [
                int.from_bytes(padded[i : i + 8], "little") for i in range(0, 128, 8)
            ]
            vector = state + list(iv)
            vector[12] ^= total & mask
            vector[13] ^= total >> 64
            if not following:
                vector[14] ^= mask
            for round_index in range(12):
                order = schedule[round_index % len(schedule)]
                for lane, (a, b, c, d) in enumerate(lanes):
                    first, second = words[order[2 * lane]], words[order[2 * lane + 1]]
                    vector[a] = (vector[a] + vector[b] + first) & mask
                    vector[d] = rotate(vector[d] ^ vector[a], 32)
                    vector[c] = (vector[c] + vector[d]) & mask
                    vector[b] = rotate(vector[b] ^ vector[c], 24)
                    vector[a] = (vector[a] + vector[b] + second) & mask
                    vector[d] = rotate(vector[d] ^ vector[a], 16)
                    vector[c] = (vector[c] + vector[d]) & mask
                    vector[b] = rotate(vector[b] ^ vector[c], 63)
            for index in range(8):
                state[index] ^= vector[index] ^ vector[index + 8]
            if not following:
                raw = b"".join(word.to_bytes(8, "little") for word in state)[:size]
                return "".join("%02x" % byte for byte in raw)
            block = following

    failed = False
    stdin_used = False
    for path in paths or ["-"]:
        try:
            if "c" in flags:
                count = 0
                mismatches = 0
                with cli.inputs([path]) as inputs:
                    for line in inputs[0]:
                        line = line.rstrip("\r\n")
                        if not line:
                            continue
                        parts = line.split(" ", 1)
                        expected = parts[0].lower()
                        if (
                            len(parts) != 2
                            or parts[1][:1] not in (" ", "*")
                            or len(expected) % 2
                            or not 2 <= len(expected) <= 128
                            or any(char not in "0123456789abcdef" for char in expected)
                        ):
                            cli.error("invalid checksum record")
                            failed = True
                            continue
                        name = parts[1][1:]
                        count += 1
                        try:
                            if name == "-":
                                raise ValueError("checksum records require named files")
                            with storage["binary_input"](cli, name) as source:
                                match = digest(source, len(expected) // 2) == expected
                            cli.term.write(f"{name}: {'OK' if match else 'FAILED'}")
                            failed = failed or not match
                            if not match:
                                mismatches += 1
                        except (OSError, ValueError) as err:
                            cli.error(f"{name}: {err}")
                            failed = True
                if not count:
                    cli.error(f"{path}: no checksum records")
                    failed = True
                if mismatches:
                    cli.error(
                        f"WARNING: {mismatches} computed checksum"
                        f"{'s' if mismatches != 1 else ''} did NOT match"
                    )
            else:
                if path == "-" and stdin_used:
                    from io import BytesIO

                    source = BytesIO(b"")
                else:
                    source = storage["binary_input"](cli, path)
                with source:
                    result = digest(source, bits // 8)
                if path == "-":
                    stdin_used = True
                binary = "b" in flags and ("t" not in flags or flags[-1] == "b")
                separator = " *" if binary else "  "
                cli.term.write(result + separator + path)
        except (OSError, ValueError) as err:
            cli.error(f"{path}: {err}")
            failed = True
    return int(failed)


storage = {}
exec(be.api.code_load("/bin/_storageutil.py"), storage)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, b2sum, storage)
