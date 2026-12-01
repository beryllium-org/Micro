rename_process("join")


def join(cli, args, helper):
    _, options, paths = cli.options(args, values="12ajtv")
    if len(paths) != 2 or paths == ["-", "-"]:
        raise ValueError("expected two sorted inputs and at most one '-'")

    default = options.get("j", ["1"])[-1]
    left_field = int(options.get("1", [default])[-1]) - 1
    right_field = int(options.get("2", [default])[-1]) - 1
    if left_field < 0 or right_field < 0:
        raise ValueError("field numbering starts at 1")
    delimiter = options.get("t", [None])[-1]
    if delimiter is not None and len(delimiter) != 1:
        raise ValueError("-t requires a single character")
    separator = " " if delimiter is None else delimiter
    only_unpaired = options.get("v", [])
    unpaired = options.get("a", []) + only_unpaired
    if any(side not in ("1", "2") for side in unpaired):
        raise ValueError("-a and -v expect '1' or '2'")

    def fields(source):
        for line in source:
            line = helper["line_text"](line)
            yield line.split(delimiter)

    def key(fields, index):
        return fields[index] if index < len(fields) else ""

    def write(match, left, right):
        items = [match]
        items.extend(left[:left_field])
        items.extend(left[left_field + 1 :])
        items.extend(right[:right_field])
        items.extend(right[right_field + 1 :])
        cli.term.write(separator.join(items))

    ordered = helper["ordered"]
    with cli.inputs(paths) as sources:
        left_rows = ordered(
            fields(sources[0]), paths[0], lambda row: key(row, left_field)
        )
        right_rows = ordered(
            fields(sources[1]), paths[1], lambda row: key(row, right_field)
        )
        left = next(left_rows, None)
        right = next(right_rows, None)
        while left is not None or right is not None:
            if right is None or (left is not None and left[0] < right[0]):
                if "1" in unpaired:
                    write(left[0], left[1], [])
                left = next(left_rows, None)
            elif left is None or right[0] < left[0]:
                if "2" in unpaired:
                    write(right[0], [], right[1])
                right = next(right_rows, None)
            else:
                match, first_left = left
                left = next(left_rows, None)
                reuse = left is not None and left[0] == match
                matching_right = []
                while right is not None and right[0] == match:
                    if not only_unpaired:
                        write(match, first_left, right[1])
                        if reuse:
                            matching_right.append(right[1])
                    right = next(right_rows, None)
                while left is not None and left[0] == match:
                    for row in matching_right:
                        write(match, left[1], row)
                    left = next(left_rows, None)


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, join)
