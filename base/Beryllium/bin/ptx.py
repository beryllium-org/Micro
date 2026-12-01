rename_process("ptx")


def ptx(cli, args, helpers):
    import gc

    flags, options, paths = cli.options(args, flags="frA", values="gw")
    width = int(options.get("w", ["80"])[-1])
    gap = int(options.get("g", ["3"])[-1])
    if gap < 1 or width < gap + 2:
        raise ValueError("output must have room for two columns and the gap")
    if "r" in flags and "A" in flags:
        raise ValueError("-r and -A cannot be combined")
    left_width = (width - gap) // 2
    right_width = width - gap - left_width
    rows = []
    free = getattr(gc, "mem_free", None)

    def words(text):
        start = None
        for index, char in enumerate(text):
            if char.isalnum() or (start is not None and char == "'"):
                if start is None:
                    start = index
            elif start is not None:
                yield start, index
                start = None
        if start is not None:
            yield start, len(text)

    for path in paths or ["-"]:
        with cli.inputs([path]) as sources:
            for number, line in enumerate(sources[0], 1):
                if cli.term.is_interrupted():
                    raise KeyboardInterrupt
                text = line.strip()
                ref = ""
                if "r" in flags and text:
                    reference = text.split(None, 1)
                    ref = reference[0]
                    text = reference[1] if len(reference) == 2 else ""
                elif "A" in flags:
                    ref = f"{path}:{number}"
                for start, end in words(text):
                    if free is not None and free() < 4096:
                        raise ValueError("index exceeds available memory")
                    key = text[start:end]
                    if "f" in flags:
                        key = key.lower()
                    left = text[:start].rstrip()[-left_width:]
                    right = text[start : start + right_width].rstrip()
                    rows.append((key, left, right, ref))

    rows.sort()
    for _, left, right, ref in rows:
        if cli.term.is_interrupted():
            raise KeyboardInterrupt
        suffix = " " * gap + ref if ref else ""
        lead = " " * (left_width - len(left)) + left
        cli.term.write(lead + " " * gap + right + suffix)


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, ptx)
