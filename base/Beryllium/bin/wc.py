rename_process("wc")


def word_count():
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
            if any(flag not in "lwc" for flag in arg[1:]):
                be.based.error(1, prefix=prefix)
                return
            flags += arg[1:]
        else:
            paths.append(be.api.adv_input(arg[1:]) if arg.startswith("$") else arg)

    columns = [index for index, flag in enumerate("lwc") if flag in (flags or "lwc")]

    def count(chunks):
        lines = words = size = 0
        last = None
        in_word = False
        for chunk in chunks:
            size += len(chunk)
            lines += chunk.count(b"\n")
            if chunk:
                last = chunk[-1]
            if 1 in columns:
                for byte in chunk:
                    if byte in b" \t\r\n\v\f":
                        in_word = False
                    elif not in_word:
                        words += 1
                        in_word = True
        if last is not None and last != 10:
            lines += 1
        return (lines, words, size)

    def file_chunks(source):
        while True:
            data = source.read(512)
            if not data:
                break
            yield data

    def print_counts(counts, label):
        text = " ".join(str(counts[column]) for column in columns)
        term.write(text if label is None else text + " " + label)

    totals = [0, 0, 0]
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
                with be.api.fs.open(path, "rb") as source:
                    if source is None:
                        raise OSError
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
