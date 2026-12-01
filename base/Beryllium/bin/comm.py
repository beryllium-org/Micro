rename_process("comm")


def comm(cli, args, helper):
    flags, _, paths = cli.options(args, flags="123")
    if len(paths) != 2 or paths == ["-", "-"]:
        raise ValueError("expected two sorted inputs and at most one '-'")
    columns = [number not in flags for number in "123"]
    ordered = helper["ordered"]
    line_text = helper["line_text"]

    def write(column, text):
        if columns[column]:
            prefix = "\t" * sum(columns[:column])
            cli.term.write(prefix + text)

    with cli.inputs(paths) as sources:
        left_rows = ordered(sources[0], paths[0], line_text)
        right_rows = ordered(sources[1], paths[1], line_text)
        left = next(left_rows, None)
        right = next(right_rows, None)
        while left is not None or right is not None:
            if right is None or (left is not None and left[0] < right[0]):
                write(0, left[0])
                left = next(left_rows, None)
            elif left is None or right[0] < left[0]:
                write(1, right[0])
                right = next(right_rows, None)
            else:
                write(2, left[0])
                left = next(left_rows, None)
                right = next(right_rows, None)


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, comm)
