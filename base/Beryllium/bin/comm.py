rename_process("comm")


def comm(cli, args, helper):
    flags, _, paths = cli.options(args, flags="123")
    if len(paths) != 2 or paths == ["-", "-"]:
        raise ValueError("expected two sorted inputs and at most one '-'")
    columns = [number not in flags for number in "123"]
    line_text = helper["line_text"]
    warned = [False, False]
    unpairable = [False]

    def write(column, text):
        if columns[column]:
            prefix = "\t" * sum(columns[:column])
            cli.term.write(prefix + text)

    # Like GNU comm, complain about disorder in a file only once, and only
    # after an unpairable line has been seen; it is a warning, not an error.
    def check(index, prev, current):
        if unpairable[0] and not warned[index] and prev > current:
            warned[index] = True
            cli.error(f"file {index + 1} is not in sorted order")

    with cli.inputs(paths) as sources:
        rows = [iter(line_text(line) for line in sources[index]) for index in (0, 1)]
        back = [None, None]
        prev = [None, None]
        current = [next(rows[0], None), next(rows[1], None)]
        while current[0] is not None or current[1] is not None:
            if current[0] is None:
                order = 1
            elif current[1] is None:
                order = -1
            elif current[0] < current[1]:
                order = -1
            elif current[1] < current[0]:
                order = 1
            else:
                order = 0
            if order == 0:
                write(2, current[1])
            else:
                unpairable[0] = True
                write(1 if order > 0 else 0, current[1] if order > 0 else current[0])
            for index in (0, 1):
                if (index == 0 and order <= 0) or (index == 1 and order >= 0):
                    back[index] = prev[index]
                    prev[index] = current[index]
                    current[index] = next(rows[index], None)
                    if current[index] is not None:
                        check(index, prev[index], current[index])
                    elif back[index] is not None:
                        check(index, back[index], prev[index])
        if warned[0] or warned[1]:
            cli.error("input is not in sorted order")
            return 1


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, comm)
