CHANNELS = ("argj", "in", "out", "return")


def environment(based):
    inherited = getattr(based, "_hidden_environment", ())
    values = {
        key: value
        for key, value in based.system_vars.items()
        if key not in inherited and key not in CHANNELS
    }
    for key, value in based.user_vars.items():
        if key not in CHANNELS:
            values[key] = value
    return values


def check_name(name):
    if not name or name in CHANNELS or "\x00" in name or "=" in name:
        raise ValueError(f"invalid environment variable name '{name}'")


def quote(word, quoted):
    if quoted:
        return "'" + word.replace("'", "'\\''") + "'"
    return word


def run_child(be, cli, scanned):
    executable = cli.expand(scanned[0][0])
    if not executable or executable[0] == "#":
        raise ValueError("expected a command name")
    argv = " ".join(quote(word, quoted) for word, quoted in scanned[1:])
    be.api.setvar("return", None)
    be.based.run(executable, argv)
    status = be.api.getvar("return")
    if str(status) == "1":
        target = be.based.alias_dict.get(executable, executable).split(" ", 1)[0]
        if (
            target
            and target not in be.based.get_bins()
            and target not in be.based.get_internal()
        ):
            return 127
    return int(status) if status is not None else 0


def integer(value):
    text = str(value)
    digits = text[1:] if text[:1] in ("+", "-") else text
    if not digits or any(char not in "0123456789" for char in digits):
        raise ValueError(f"expected an integer, got '{text}'")
    return int(text)


def duration(value):
    units = {"s": 1, "m": 60, "h": 3600, "d": 86400}
    multiplier = units.get(value[-1:])
    result = float(value if multiplier is None else value[:-1])
    if multiplier is not None:
        result *= multiplier
    if not 0 <= result < float("inf"):
        raise ValueError(f"invalid duration '{value}'")
    return result
