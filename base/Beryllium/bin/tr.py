rename_process("tr")


def tr(cli, args, helper):
    flags, _, operands = cli.options(args, flags="cds")
    delete = "d" in flags
    squeeze = "s" in flags
    complement = "c" in flags
    if len(operands) not in (1, 2) or (delete and not squeeze and len(operands) != 1):
        raise ValueError("expected one or two character sets")
    if (delete and squeeze and len(operands) != 2) or (
        not delete and not squeeze and len(operands) != 2
    ):
        raise ValueError("expected two character sets")
    translate = not delete and len(operands) == 2

    lower = "abcdefghijklmnopqrstuvwxyz"
    upper = lower.upper()
    digits = "0123456789"
    classes = {
        "lower": lower,
        "upper": upper,
        "digit": digits,
        "alpha": lower + upper,
        "alnum": lower + upper + digits,
        "xdigit": digits + "abcdefABCDEF",
        "space": " \t\r\n\v\f",
        "blank": " \t",
    }

    def expand_set(spec):
        tokens = []
        index = 0
        while index < len(spec):
            if spec.startswith("[:", index):
                end = spec.find(":]", index + 2)
                name = spec[index + 2 : end] if end >= 0 else ""
                if name not in classes:
                    raise ValueError("unknown character class")
                tokens.append((classes[name], False))
                index = end + 2
            elif spec[index] == "\\":
                text, index = helper["escape_at"](spec, index)
                tokens.append((text, False))
            else:
                tokens.append((spec[index], spec[index] == "-"))
                index += 1

        result = []
        index = 0
        while index < len(tokens):
            start, _ = tokens[index]
            if index + 2 < len(tokens) and tokens[index + 1][1]:
                end = tokens[index + 2][0]
                if len(start) != 1 or len(end) != 1:
                    raise ValueError("invalid character range")
                first, last = ord(start), ord(end)
                if last < first or last - first > 255:
                    raise ValueError("invalid character range")
                result.extend(chr(code) for code in range(first, last + 1))
                index += 3
            else:
                result.append(start)
                index += 1
        return "".join(result)

    first = expand_set(operands[0])
    second = expand_set(operands[1]) if len(operands) == 2 else ""
    if translate and not second:
        raise ValueError("empty translation set")
    table = {}
    if translate:
        if complement:
            index = 0
            for code in range(256):
                char = chr(code)
                if char not in first:
                    table[char] = second[min(index, len(second) - 1)]
                    index += 1
        else:
            for index, char in enumerate(first):
                table[char] = second[min(index, len(second) - 1)]
    deleted = set(first)
    squeezed = set(second if len(operands) == 2 else first)
    squeeze_complement = complement and not delete and not translate
    last = None
    with cli.inputs(["-"]) as sources:
        for line in sources[0]:
            output = []
            for char in line:
                if delete and ((char in deleted) != complement):
                    continue
                char = table.get(char, char)
                if (
                    squeeze
                    and char == last
                    and ((char in squeezed) != squeeze_complement)
                ):
                    continue
                output.append(char)
                last = char
            if output:
                cli.term.nwrite("".join(output))


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, tr)
