def text_lines(text):
    start = 0
    while start < len(text):
        stop = text.find("\n", start)
        if stop < 0:
            yield text[start:]
            break
        yield text[start : stop + 1]
        start = stop + 1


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
                sources.append(file)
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
    def __init__(self, be, terminal, name):
        self.api = be.api
        self.term = terminal
        self.name = name

    def error(self, error):
        self.term.write(f"{self.name}: {error}")

    def expand(self, word):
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
                        value = token[index + 1 :]
                        if not value:
                            value = next(iterator, None)
                        if value is None:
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
    last = None
    for row in rows:
        value = key(row)
        if last is not None and last > value:
            raise ValueError(f"'{path}' is not sorted")
        last = value
        yield value, row


def run(be, terminal, implementation, helpers=None):
    args = be.based.lex(be.api.getvar("argj"))
    command = TextCommand(be, terminal, args[0])
    be.api.setvar("return", "1")
    try:
        if args[1:] == ["--help"] or (args[1:] == ["-h"] and command.name != "du"):
            name = "test" if command.name == "[" else command.name
            path = f"/usr/share/help/{name}.txt"
            with command.inputs([path]) as sources:
                for line in sources[0]:
                    terminal.nwrite(line)
            status = 0
        else:
            context = globals() if helpers is None else helpers
            status = implementation(command, args[1:], context)
    except (OSError, ValueError) as error:
        command.error(error)
    else:
        be.api.setvar("return", str(status or 0))
