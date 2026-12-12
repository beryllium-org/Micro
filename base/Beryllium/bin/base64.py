FORMATS = {
    "base2msbf": (b"01", 1, 8),
    "base2lsbf": (b"01", 1, 8),
    "base16": (b"0123456789ABCDEF", 4, 2),
    "base32": (b"ABCDEFGHIJKLMNOPQRSTUVWXYZ234567", 5, 8),
    "base32hex": (b"0123456789ABCDEFGHIJKLMNOPQRSTUV", 5, 8),
    "base64": (
        b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/",
        6,
        4,
    ),
    "base64url": (
        b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_",
        6,
        4,
    ),
    "z85": (
        b"0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
        b".-:+=^!/*?&<>()[]{}@%$#",
        0,
        5,
    ),
}


if cli.name == "basenc" or cli.name in FORMATS:
    aliases = {
        "--decode": "-d",
        "--ignore-garbage": "-i",
        "--wrap": "-w",
        "--output": "-o",
    }
    scheme = None if cli.name == "basenc" else cli.name
    normalized = []
    pending_option = False
    options_open = True
    for arg in args:
        if pending_option:
            normalized.append(arg)
            pending_option = False
            continue
        if arg == "--":
            options_open = False
        parts = arg.split("=", 1)
        option = parts[0]
        if (
            options_open
            and cli.name == "basenc"
            and arg.startswith("--")
            and arg[2:] in FORMATS
        ):
            if scheme is not None:
                raise ValueError("choose exactly one encoding")
            scheme = arg[2:]
        elif options_open and option in aliases:
            if len(parts) == 2:
                if option in ("--decode", "--ignore-garbage") or not parts[1]:
                    raise ValueError(f"invalid argument '{arg}'")
                normalized.extend((aliases[option], parts[1]))
            else:
                normalized.append(aliases[option])
                pending_option = option in ("--wrap", "--output")
        else:
            normalized.append(arg)
            if options_open and arg.startswith("-") and not arg.startswith("--"):
                for index, flag in enumerate(arg[1:], 1):
                    if flag in "wo":
                        pending_option = index == len(arg) - 1
                        break
    if scheme is None:
        raise ValueError("choose an encoding such as --base32 or --base64url")

    flags, options, paths = cli.options(normalized, flags="di", values="wo")
    path = cli.input_path(paths)
    decode = "d" in flags
    ignore = "i" in flags
    wrap = int(options.get("w", ["76"])[-1])
    if wrap < 0:
        raise ValueError("wrap width must be nonnegative")
    alphabet, bits, quantum = FORMATS[scheme]
    chunk_size = storage["CHUNK"]
    padding = bits in (5, 6)
    little = scheme == "base2lsbf"
    label = scheme.replace("base", "Base", 1)

    def chunks(source):
        while True:
            if cli.term.is_interrupted():
                raise KeyboardInterrupt
            block = source.read(chunk_size)
            if not block:
                break
            yield block

    def reverse(byte):
        result = 0
        for _ in range(8):
            result = (result << 1) | (byte & 1)
            byte >>= 1
        return result

    def encoded(source):
        data = bytearray()
        accumulator = pending = count = 0
        carry = b""
        for block in chunks(source):
            if bits:
                mask = (1 << bits) - 1
                for byte in block:
                    value = reverse(byte) if little else byte
                    accumulator = (accumulator << 8) | value
                    pending += 8
                    while pending >= bits:
                        pending -= bits
                        data.append(alphabet[(accumulator >> pending) & mask])
                    accumulator &= (1 << pending) - 1
            else:
                block = carry + block
                end = len(block) - len(block) % 4
                for start in range(0, end, 4):
                    value = int.from_bytes(block[start : start + 4], "big")
                    digits = bytearray(5)
                    for index in range(4, -1, -1):
                        value, digit = divmod(value, 85)
                        digits[index] = alphabet[digit]
                    data.extend(digits)
                carry = block[end:]
            if data:
                count += len(data)
                yield data
                data = bytearray()
        if carry:
            raise ValueError("Z85 input length must be a multiple of 4 bytes")
        if pending:
            data.append(alphabet[accumulator << (bits - pending)])
            count += 1
        if padding and count % quantum:
            data.extend(b"=" * (quantum - count % quantum))
        if data:
            yield data

    def encode(source, emit):
        column = 0
        for data in encoded(source):
            if not wrap:
                emit(data)
                continue
            offset = 0
            while offset < len(data):
                end = min(offset + wrap - column, len(data))
                emit(data[offset:end])
                column += end - offset
                if column == wrap:
                    emit(b"\n")
                    column = 0
                offset = end
        if wrap and column:
            emit(b"\n")

    def decode_data(source, emit):
        codes = bytearray(b"\xff" * 256)
        for index, byte in enumerate(alphabet):
            codes[byte] = index
        if scheme == "base16":
            for index in range(6):
                codes[97 + index] = 10 + index
        accumulator = pending = used = pads = 0
        finished = False
        for block in chunks(source):
            output = bytearray()
            for byte in block:
                if byte in (10, 13):
                    continue
                code = codes[byte]
                if code == 255 and not (padding and byte == 61):
                    if ignore:
                        continue
                    raise ValueError(f"invalid {label} input")
                if finished:
                    raise ValueError(f"unexpected data after {label} padding")
                if padding and byte == 61:
                    full = used * bits // 8
                    if not full or used != (full * 8 + bits - 1) // bits:
                        raise ValueError(f"invalid {label} padding")
                    pads += 1
                    finished = used + pads == quantum
                    continue
                if pads:
                    raise ValueError(f"invalid {label} padding")
                used += 1
                if bits:
                    accumulator = (accumulator << bits) | code
                    pending += bits
                    if pending >= 8:
                        pending -= 8
                        value = (accumulator >> pending) & 255
                        output.append(reverse(value) if little else value)
                        accumulator &= (1 << pending) - 1
                else:
                    accumulator = accumulator * 85 + code
                if used == quantum:
                    if not bits:
                        if accumulator > 0xFFFFFFFF:
                            raise ValueError("Z85 value exceeds 32 bits")
                        output.extend(accumulator.to_bytes(4, "big"))
                    accumulator = used = 0
            if output:
                emit(bytes(output))
        if used and not finished:
            unit = "quartet" if bits == 6 else "group"
            raise ValueError(f"incomplete {label} {unit}")

    utf8_pending = b""

    def text_output(data):
        global utf8_pending
        data = utf8_pending + data
        index = 0
        while index < len(data):
            lead = data[index]
            if lead < 128:
                index += 1
                continue
            if 194 <= lead <= 223:
                size = 2
            elif 224 <= lead <= 239:
                size = 3
            elif 240 <= lead <= 244:
                size = 4
            else:
                raise ValueError("decoded output is not UTF-8; use -o FILE")
            if index + size > len(data):
                break
            low = 160 if lead == 224 else (144 if lead == 240 else 128)
            high = 159 if lead == 237 else (143 if lead == 244 else 191)
            if not low <= data[index + 1] <= high or any(
                not 128 <= byte <= 191 for byte in data[index + 2 : index + size]
            ):
                raise ValueError("decoded output is not UTF-8; use -o FILE")
            index += size
        if index:
            cli.term.nwrite(data[:index].decode("utf-8"))
        utf8_pending = data[index:]

    transform = decode_data if decode else encode
    with storage["binary_input"](cli, path) as source:
        if "o" in options:
            dest = storage["absolute"](cli.api.fs, options["o"][-1])
            created = False
            try:
                with storage["file_open"](dest, "xb") as output:
                    created = True
                    transform(source, lambda data: storage["write"](output, data))
            except BaseException:
                if created:
                    storage["cleanup"](dest)
                raise
        elif decode:
            transform(source, text_output)
            if utf8_pending:
                raise ValueError("decoded output is not UTF-8; use -o FILE")
        else:
            transform(source, lambda data: cli.term.nwrite(bytes(data).decode("utf-8")))
else:
    raise ValueError(f"unknown encoding '{cli.name}'")
