rename_process("wc")


def word_count():
    # exec helper here: top-level assignments are invisible to this function
    # under fpexec's bare exec() (throwaway locals scope).
    helper = {"be": be, "pv": pv, "term": term}
    exec(be.api.code_load("/bin/_scriptutil.py"), helper)
    expand = helper["expand"]
    prefix = f"{colors.blue_t}wc{colors.endc}"
    flags = ""
    paths = []
    options = True
    be.api.setvar("return", "1")

    for arg in be.based.lex(be.api.getvar("argj"))[1:]:
        if options and arg == "--":
            options = False
        elif options and arg in ("-h", "--help"):
            be.api.setvar("argj", "a /usr/share/help/wc.txt")
            be.based.command.fpexec("/bin/cat.py")
            return
        elif options and arg.startswith("-") and arg != "-":
            if any(flag not in "lwcmL" for flag in arg[1:]):
                be.based.error(1, prefix=prefix)
                return
            flags += arg[1:]
        else:
            paths.append(expand(arg))

    # GNU output order: lines, words, chars, bytes, max line length
    order = "lwmcL"
    columns = [index for index, flag in enumerate(order) if flag in (flags or "lwc")]
    need_chars = "m" in flags
    need_max = "L" in flags

    def utf8_carry(data):
        # length of a trailing incomplete UTF-8 sequence in data
        tail = data[-4:] if len(data) > 4 else data
        for back in range(1, len(tail) + 1):
            byte = tail[-back]
            if byte & 0xC0 == 0x80:
                continue
            if byte & 0xE0 == 0xC0:
                need = 2
            elif byte & 0xF0 == 0xE0:
                need = 3
            elif byte & 0xF8 == 0xF0:
                need = 4
            else:
                return 0
            return back if back < need else 0
        return 0

    def count(chunks):
        # streams in 512B chunks; -m decodes chunk-wise carrying
        # incomplete sequences, -L is measured in bytes like GNU
        lines = words = size = chars = maxline = 0
        last = None
        in_word = False
        current = 0
        pending = b""
        for chunk in chunks:
            size += len(chunk)
            lines += chunk.count(b"\n")
            if chunk:
                last = chunk[-1]
            if need_chars:
                data = pending + chunk
                carry = utf8_carry(data)
                text = data[: len(data) - carry]
                try:
                    chars += len(text.decode("utf-8"))
                except ValueError:
                    chars += len(text.decode("utf-8", "replace"))
                pending = data[len(data) - carry :]
            if 1 in columns or need_max:
                for byte in chunk:
                    if byte in b" \t\r\n\v\f":
                        in_word = False
                    elif not in_word:
                        words += 1
                        in_word = True
                    if need_max:
                        if byte == 10:
                            if current > maxline:
                                maxline = current
                            current = 0
                        else:
                            current += 1
        if need_chars and pending:
            chars += len(pending.decode("utf-8", "replace"))
        if last is not None and last != 10:
            lines += 1
            if current > maxline:
                maxline = current
        return (lines, words, chars, size, maxline)

    def file_chunks(source):
        while True:
            data = source.read(512)
            if not data:
                break
            yield data

    def print_counts(counts, label):
        text = " ".join(str(counts[column]) for column in columns)
        term.write(text if label is None else text + " " + label)

    totals = [0, 0, 0, 0, 0]
    done = 0
    failed = False
    for path in paths or ["-"]:
        if path == "-":
            data = be.api.getvar("in")
            if data is None:
                be.based.error(9, prefix=prefix)
                failed = True
                continue
            counts = count((data.encode("utf-8"),))
        elif not path:
            be.based.error(4, path, prefix=prefix)
            failed = True
            continue
        else:
            try:
                source = be.api.fs.open(path, "rb")
                if source is None:
                    raise OSError
                with source:
                    counts = count(file_chunks(source))
            except OSError:
                be.based.error(4, path, prefix=prefix)
                failed = True
                continue
        print_counts(counts, path if paths else None)
        for index in range(len(totals)):
            totals[index] += counts[index]
        done += 1
    if done > 1:
        print_counts(totals, "total")
    be.api.setvar("return", "1" if failed else "0")


word_count()
