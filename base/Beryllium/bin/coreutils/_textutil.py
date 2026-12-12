def text_lines(text):
    start = 0
    while start < len(text):
        stop = text.find("\n", start)
        if stop < 0:
            yield text[start:]
            break
        yield text[start : stop + 1]
        start = stop + 1


def file_lines(file):
    while True:
        line = file.readline()
        if not line:
            break
        yield line


def line_text(line):
    return line[:-1] if line.endswith("\n") else line


def escape_at(text, index, octal_prefix=False):
    """Read an escape starting at a backslash, returning its text and end."""
    if index + 1 >= len(text):
        return "\\", index + 1
    code = text[index + 1]
    escapes = {
        "a": "\a",
        "b": "\b",
        "e": "\x1b",
        "f": "\f",
        "n": "\n",
        "r": "\r",
        "t": "\t",
        "v": "\v",
        "\\": "\\",
    }
    if code in escapes:
        return escapes[code], index + 2
    if code in "01234567":
        start = index + (2 if octal_prefix and code == "0" else 1)
        stop = index + 2
        while stop < min(start + 3, len(text)) and text[stop] in "01234567":
            stop += 1
        return chr(int(text[start:stop] or "0", 8) % 256), stop
    if code == "x":
        start = stop = index + 2
        while (
            stop < min(start + 2, len(text)) and text[stop] in "0123456789abcdefABCDEF"
        ):
            stop += 1
        if stop > start:
            return chr(int(text[start:stop], 16)), stop
    return "\\" + code, index + 2


class Inputs:
    def __init__(self, command, paths, mode):
        self.command = command
        self.paths = paths
        self.mode = mode
        self.contexts = []

    def __enter__(self):
        sources = []
        stdin = None
        try:
            for path in self.paths:
                if path == "-":
                    if stdin is None:
                        stdin = text_lines(self.command.stdin())
                    sources.append(stdin)
                    continue
                if not path:
                    raise OSError("empty file name")
                context = self.command.api.fs.open(path, self.mode)
                file = context.__enter__()
                self.contexts.append(context)
                if file is None:
                    raise OSError(f"cannot open '{path}'")
                sources.append(file if "b" in self.mode else file_lines(file))
            return sources
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def __exit__(self, kind, error, traceback):
        close_error = None
        while self.contexts:
            try:
                self.contexts.pop().__exit__(kind, error, traceback)
            except OSError as exc:
                close_error = exc
        if close_error is not None and kind is None:
            raise close_error


class TextCommand:
    def __init__(self, be, terminal, name, protected=False):
        self.api = be.api
        self.unprotect = be.based._unprotect if protected else None
        self.term = terminal
        self.name = name

    def error(self, error):
        self.term.write(f"{self.name}: {error}")

    def expand(self, word):
        if self.unprotect:
            word, protected = self.unprotect(word)
            if protected:
                return word
        if word.startswith("$("):
            return word
        return self.api.adv_input(word[1:]) if word.startswith("$") else word

    def options(self, args, flags="", values=""):
        enabled = []
        attributes = {}
        operands = []
        parsing = True
        iterator = iter(args)
        for token in iterator:
            if parsing and token == "--":
                parsing = False
            elif parsing and token.startswith("-") and token != "-":
                index = 1
                while index < len(token):
                    option = token[index]
                    if option in flags:
                        enabled.append(option)
                    elif option in values:
                        try:
                            value = token[index + 1 :] or next(iterator)
                        except StopIteration:
                            raise ValueError(f"option -{option} requires a value")
                        attributes.setdefault(option, []).append(self.expand(value))
                        break
                    else:
                        raise ValueError(f"unknown option '{token}'")
                    index += 1
            else:
                operands.append(self.expand(token))
        return enabled, attributes, operands

    def input_path(self, paths):
        if len(paths) > 1:
            raise ValueError("expected at most one input file")
        return paths[0] if paths else "-"

    def stdin(self):
        data = self.api.getvar("in")
        if data is None:
            raise ValueError("no piped input")
        return data

    def inputs(self, paths, mode="r"):
        return Inputs(self, paths, mode)


def ordered(rows, path, key):
    """Yield (key, row) pairs; GNU never aborts on unsorted input here."""
    for row in rows:
        yield key(row), row


class CommandExit(Exception):
    pass


def run_command():
    # Only dispatch known applets: argj is shell data, not a file path.
    raw = be.api.getvar("argj") or ""
    end = raw.find(" ")
    name = raw if end < 0 else raw[:end]
    program = name
    if name in ("head", "tail"):
        program = "headtail"
    elif name in ("base32", "basenc"):
        program = "base64"
    elif name in ("expand", "unexpand"):
        program = "tabs"
    elif name == "[":
        name = program = "test"

    if program in ("cut", "headtail", "seq", "sleep", "sort", "wc"):
        mode = "raw"
    elif program in ("env", "export", "expr", "printenv", "test", "timeout"):
        mode = "script"
    elif program in (
        "b2sum",
        "base64",
        "cksum",
        "cmp",
        "csplit",
        "dd",
        "du",
        "mktemp",
        "od",
        "realpath",
        "split",
        "stat",
        "sum",
        "truncate",
    ):
        mode = "storage"
    elif program in (
        "comm",
        "factor",
        "fmt",
        "fold",
        "join",
        "nl",
        "numfmt",
        "paste",
        "pr",
        "printf",
        "ptx",
        "shuf",
        "tabs",
        "tac",
        "tee",
        "tr",
        "tsort",
        "uniq",
        "yes",
    ):
        mode = "text"
    else:
        be.based.error(1)
        return

    rename_process(name)
    path = f"/bin/{program}.py"
    # Applet globals (including imports and loop targets) belong to this PID.
    vr(
        "_cli.command",
        {
            "be": be,
            "pv": pv,
            "term": term,
            "colors": colors,
            "vr": vr,
            "get_pid": get_pid,
            "CommandExit": CommandExit,
        },
    )
    scope = vr("_cli.command")
    library = None
    try:
        if mode == "raw":
            try:
                library = {"be": be, "pv": pv, "term": term}
                exec(be.api.code_load("/bin/coreutils/_scriptutil.py"), library)
                scope["expand"] = library["expand"]
                scope["TextCommand"] = TextCommand
                exec(be.api.code_load(path), scope)
            except CommandExit:
                pass
        else:
            protect = "\\$" in raw
            if "$" in raw and name in ("export", "env"):
                protect = "assign"
            words = be.based.lex(raw, protect=protect)
            command = TextCommand(be, term, words[0], bool(protect))
            args = words[1:]
            try:
                if args == ["--help"] or (args == ["-h"] and command.name != "du"):
                    with command.inputs([f"/usr/share/help/{name}.txt"]) as sources:
                        for line in sources[0]:
                            term.nwrite(line)
                    status = 0
                else:
                    if mode == "text":
                        scope["helper"] = scope["helpers"] = globals()
                    else:
                        library = {"be": be, "pv": pv, "term": term}
                        exec(
                            be.api.code_load(f"/bin/coreutils/_{mode}util.py"), library
                        )
                        scope[mode] = library
                    scope["cli"] = command
                    scope["args"] = args
                    exec(be.api.code_load(path), scope)
                    status = scope.get("_command_status", 0)
            except CommandExit as result:
                status = result.args[0] if result.args else 0
            except (OSError, ValueError) as error:
                command.error(error)
                status = 1
            be.api.setvar("return", str(status or 0))
    finally:
        scope.clear()
        vrd("_cli.command")
        if library is not None:
            library.clear()
