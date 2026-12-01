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

    emitted = 0
    queued = set()

    def emit(node):
        nonlocal emitted
        if cli.term.is_interrupted():
            raise KeyboardInterrupt
        cli.term.write(node)
        queued.add(node)
        emitted += 1
        for following in outgoing[node]:
            incoming[following] -= 1

    def drain():
        while True:
            ready = [n for n in incoming if not incoming[n] and n not in queued]
            if not ready:
                return
            for node in ready:
                emit(node)

    drain()

    def find_loop():
        remaining = [n for n in incoming if incoming[n] > 0]
        if not remaining:
            return None
        path = []
        on_path = {}
        visited = set()
        for start in remaining:
            if start in visited:
                continue
            on_path[start] = len(path)
            path.append(start)
            visited.add(start)
            stack = [iter(n for n in outgoing[start] if incoming[n] > 0)]
            while stack:
                found = None
                for following in stack[-1]:
                    if following in on_path:
                        return path[on_path[following] :]
                    if following not in visited and incoming[following] > 0:
                        found = following
                        break
                if found is None:
                    stack.pop()
                    del on_path[path.pop()]
                    continue
                on_path[found] = len(path)
                path.append(found)
                visited.add(found)
                stack.append(iter(n for n in outgoing[found] if incoming[n] > 0))
        return None

    # Like GNU, print the acyclic prefix, report each loop with its
    # members, then emit the loop nodes and keep going; exit 1.
    looped = False
    while emitted < len(incoming):
        loop = find_loop()
        if loop is None:  # unreachable while nodes remain queued-less
            raise ValueError("input contains a dependency cycle")
        looped = True
        cli.error("input contains a loop:")
        for member in loop:
            cli.error(member)
        for member in loop:
            emit(member)
        drain()
    return 1 if looped else 0


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, tsort)
