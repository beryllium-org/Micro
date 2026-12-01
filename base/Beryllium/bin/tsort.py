rename_process("tsort")


def tsort(cli, args, helpers):
    _, _, paths = cli.options(args)
    incoming = {}
    outgoing = {}
    left = None

    with cli.inputs([cli.input_path(paths)]) as sources:
        for line in sources[0]:
            if cli.term.is_interrupted():
                raise KeyboardInterrupt
            for token in line.split():
                if left is None:
                    left = token
                    continue
                for node in (left, token):
                    if node not in incoming:
                        incoming[node] = 0
                        outgoing[node] = {}
                if left != token and token not in outgoing[left]:
                    outgoing[left][token] = None
                    incoming[token] += 1
                left = None
    if left is not None:
        raise ValueError("input must contain pairs of nodes")

    ready = [node for node in incoming if not incoming[node]]
    emitted = 0
    for node in ready:
        if cli.term.is_interrupted():
            raise KeyboardInterrupt
        cli.term.write(node)
        emitted += 1
        for following in outgoing[node]:
            incoming[following] -= 1
            if incoming[following] == 0:
                ready.append(following)
    if emitted != len(incoming):
        raise ValueError("input contains a dependency cycle")


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, tsort)
