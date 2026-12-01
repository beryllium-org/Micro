rename_process("numfmt")


def numfmt(cli, args, helpers):
    options = {"from": "none", "to": "none", "round": "from-zero"}
    index = 0
    while index < len(args):
        token = args[index]
        if token == "--":
            index += 1
            break
        if not token.startswith("--"):
            break
        parts = token[2:].split("=", 1)
        name = parts[0]
        if name not in ("from", "to", "padding", "suffix", "round"):
            raise ValueError(f"unknown option '{token}'")
        if len(parts) == 2:
            options[name] = parts[1]
        else:
            index += 1
            if index == len(args):
                raise ValueError(f"{token} requires a value")
            options[name] = args[index]
        index += 1
    values = args[index:]
    source = options["from"]
    destination = options["to"]
    units = ("none", "si", "iec", "iec-i")
    rounding = options["round"]
    if source not in units + ("auto",) or destination not in units:
        raise ValueError("unknown input or output unit")
    if rounding not in ("from-zero", "towards-zero", "up", "down", "nearest"):
        raise ValueError("unknown rounding mode")
    padding = int(options.get("padding", "0"))
    suffix = options.get("suffix", "")
    # GNU prints lowercase SI kilo ('k'); uppercase 'K' is IEC-only.
    prefixes = "kmgtpezy" if destination == "si" else "KMGTPEZY"

    def rounded(numerator, denominator, negative):
        value, rest = divmod(numerator, denominator)
        if rest and (
            rounding == "from-zero"
            or (rounding == "up" and not negative)
            or (rounding == "down" and negative)
            or (rounding == "nearest" and rest * 2 >= denominator)
        ):
            value += 1
        return value

    def convert(token):
        token = cli.expand(token)
        if suffix and token.endswith(suffix):
            token = token[: -len(suffix)]
        negative = token.startswith("-")
        if token[:1] in ("+", "-"):
            token = token[1:]
        stop = 0
        while stop < len(token) and token[stop] in "0123456789.":
            stop += 1
        number = token[:stop].split(".")
        unit = token[stop:]
        if len(number) > 2 or not "".join(number):
            raise ValueError(f"invalid number '{token}'")
        places = len(number[1]) if len(number) == 2 else 0
        scale = 10**places
        value = int("".join(number))
        if unit:
            power = "KMGTPEZY".find(unit[:1].upper()) + 1
            if not power or source == "none":
                raise ValueError(f"invalid number suffix '{unit}'")
            if unit[1:] == "i" and source in ("auto", "iec-i"):
                factor = 1024
            elif len(unit) == 1 and source in ("auto", "si", "iec"):
                factor = 1024 if source == "iec" else 1000
            else:
                raise ValueError(f"invalid number suffix '{unit}'")
            value *= factor**power

        sign = "-" if negative and value else ""
        if destination == "none" and not unit:
            text = str(int(number[0] or "0"))
            if places:
                text += "." + number[1]
        elif destination != "none" and value < scale:
            text = "0"
        else:
            factor = 1000 if destination == "si" else 1024
            divisor = scale
            power = 0
            if destination != "none":
                while value >= divisor * factor and power < len(prefixes):
                    divisor *= factor
                    power += 1
            while True:
                precision = 10 if power and value < divisor * 10 else 1
                result = rounded(value * precision, divisor, negative)
                if precision == 10 and result >= 100:
                    precision = 1
                    result = rounded(value, divisor, negative)
                if (
                    destination == "none"
                    or result < factor * precision
                    or power == len(prefixes)
                ):
                    break
                divisor *= factor
                power += 1
            text = str(result) if precision == 1 else f"{result // 10}.{result % 10}"
            if power:
                text += prefixes[power - 1] + ("i" if destination == "iec-i" else "")

        text = sign + text + suffix
        space = " " * max(0, abs(padding) - len(text))
        return space + text if padding >= 0 else text + space

    # GNU numfmt aborts at the first invalid value and exits 2.
    def write(number, before="", after=""):
        try:
            cli.term.write(before + convert(number) + after)
        except ValueError as err:
            cli.error(err)
            return False
        return True

    if values:
        for value in values:
            if not write(value):
                return 2
    else:
        with cli.inputs(["-"]) as inputs:
            for line in inputs[0]:
                if cli.term.is_interrupted():
                    raise KeyboardInterrupt
                line = helpers["line_text"](line)
                content = line.lstrip(" \t")
                if not content:
                    cli.term.write(line)
                    continue
                end = 0
                while end < len(content) and not content[end].isspace():
                    end += 1
                if not write(
                    content[:end], line[: len(line) - len(content)], content[end:]
                ):
                    return 2
    return 0


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, numfmt)
