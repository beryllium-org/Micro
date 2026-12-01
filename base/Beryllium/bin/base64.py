rename_process("base64")


def base64(cli, args, storage):
    aliases = {
        "--decode": "-d",
        "--ignore-garbage": "-i",
        "--wrap": "-w",
        "--output": "-o",
    }
    for index, arg in enumerate(args):
        if arg == "--":
            break
        parts = arg.split("=", 1)
        option = parts[0]
        if option in aliases:
            if len(parts) == 2:
                if option in ("--decode", "--ignore-garbage") or not parts[1]:
                    raise ValueError(f"invalid argument '{arg}'")
                args[index] = aliases[option] + parts[1]
            else:
                args[index] = aliases[option]

    flags, options, paths = cli.options(args, flags="di", values="wo")
    path = cli.input_path(paths)
    decode = "d" in flags
    ignore = "i" in flags
    wrap = int(options.get("w", ["76"])[-1])
    if wrap < 0:
        raise ValueError("wrap width must be nonnegative")
    alphabet = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
    chunk_size = storage["CHUNK"]

    def encode(source, emit):
        carry = b""
        column = 0

        def write(data):
            nonlocal column
            if not wrap:
                emit(data)
                return
            offset = 0
            while offset < len(data):
                end = min(offset + wrap - column, len(data))
                emit(data[offset:end])
                column += end - offset
                if column == wrap:
                    emit(b"\n")
                    column = 0
                offset = end

        def convert(data):
            output = bytearray()
            for index in range(0, len(data), 3):
                a = data[index]
                b = data[index + 1] if index + 1 < len(data) else 0
                c = data[index + 2] if index + 2 < len(data) else 0
                output.append(alphabet[a >> 2])
                output.append(alphabet[((a & 3) << 4) | (b >> 4)])
                output.append(
                    alphabet[((b & 15) << 2) | (c >> 6)]
                    if index + 1 < len(data)
                    else 61
                )
                output.append(alphabet[c & 63] if index + 2 < len(data) else 61)
            return bytes(output)

        while True:
            if cli.term.is_interrupted():
                raise KeyboardInterrupt
            block = source.read(chunk_size)
            if not block:
                break
            data = carry + block
            complete = len(data) - len(data) % 3
            if complete:
                write(convert(data[:complete]))
            carry = data[complete:]
        if carry:
            write(convert(carry))
        if wrap and column:
            emit(b"\n")

    def decode_data(source, emit):
        codes = {byte: index for index, byte in enumerate(alphabet)}
        codes[61] = 64
        quartet = []
        padded = False
        while True:
            if cli.term.is_interrupted():
                raise KeyboardInterrupt
            block = source.read(chunk_size)
            if not block:
                break
            output = bytearray()
            for byte in block:
                if byte in (10, 13):
                    continue
                code = codes.get(byte)
                if code is None:
                    if ignore:
                        continue
                    raise ValueError("invalid Base64 input")
                if padded:
                    raise ValueError("unexpected data after Base64 padding")
                quartet.append(code)
                if len(quartet) == 4:
                    a, b, c, d = quartet
                    if a == 64 or b == 64 or (c == 64 and d != 64):
                        raise ValueError("invalid Base64 padding")
                    output.append((a << 2) | (b >> 4))
                    if c != 64:
                        output.append(((b & 15) << 4) | (c >> 2))
                    if d != 64:
                        output.append(((c & 3) << 6) | d)
                    padded = d == 64
                    quartet = []
            if output:
                emit(bytes(output))
        if quartet:
            raise ValueError("incomplete Base64 quartet")

    utf8_pending = b""

    def text_output(data):
        nonlocal utf8_pending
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
            with storage["Writable"](dest):
                output = open(dest, "xb")
                try:
                    with output:
                        transform(source, lambda data: storage["write"](output, data))
                except BaseException:
                    storage["cleanup"](dest)
                    raise
        elif decode:
            transform(source, text_output)
            if utf8_pending:
                raise ValueError("decoded output is not UTF-8; use -o FILE")
        else:
            transform(source, lambda data: cli.term.nwrite(data.decode("utf-8")))


storage = {}
exec(be.api.code_load("/bin/_storageutil.py"), storage)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, base64, storage)
