CHANNELS = ("argj", "in", "out", "return")


def environment(based):
    inherited = getattr(based, "_hidden_environment", ())
    values = {
        key: value
        for key, value in based.system_vars.items()
        if key not in inherited and key not in CHANNELS
    }
    for key in based._exports or ():
        if key in based.user_vars and key not in CHANNELS:
            values[key] = based.user_vars[key]
    return values


def expand(word):
    # Mirror xarg's word-start expansion, including GPIO pseudo-vars.
    word, protected = be.based._unprotect(word)
    if protected or word.startswith("$("):
        return word
    if word.startswith("$"):
        return be.api.adv_input(word[1:])
    gpio = be.devices.get("gpiochip")
    if not gpio:
        return word
    chip = gpio[0]
    if word.startswith("gp#") and word[3:] in chip.pins:
        pin = word[3:]
        if pin in pv[0]["digitalio_store"]:
            return str(pv[0]["digitalio_store"][pin].value)
        if chip.is_free(pin):
            tmp_gpio = chip.input(pin)
            val = str(tmp_gpio.value)
            tmp_gpio.deinit()
            return val
        term.write("Could not allocate GPIO " + pin)
        return word
    if word.startswith("adc#") and word[4:] in chip.pins:
        pin = word[4:]
        if pin in pv[0]["analogio_store"]:
            return str(pv[0]["analogio_store"][pin].value)
        if pin in pv[0]["digitalio_store"]:
            return str(pv[0]["digitalio_store"][pin].value)
        if chip.is_free(pin):
            tmp_gpio = chip.adc(pin)
            val = str(tmp_gpio.value)
            if pin not in pv[0]["analogio_store"]:
                tmp_gpio.deinit()
            return val
        term.write("Could not allocate GPIO " + pin)
        return word
    if word.startswith("adcv#") and word[5:] in chip.pins:
        pin = word[5:]
        if pin in pv[0]["digitalio_store"]:
            return str(pv[0]["digitalio_store"][pin].value)
        if pin in pv[0]["analogio_store"]:
            tmp_gpio = pv[0]["analogio_store"][pin]
        elif chip.is_free(pin):
            tmp_gpio = chip.adc(pin)
        else:
            term.write("Could not allocate GPIO " + pin)
            return word
        val = str(tmp_gpio.value * (tmp_gpio.reference_voltage / 65535))
        if pin not in pv[0]["analogio_store"]:
            tmp_gpio.deinit()
        return val
    return word


def check_name(name):
    if not name or name in CHANNELS or "\x00" in name or "=" in name:
        raise ValueError(f"invalid environment variable name '{name}'")


def quote(word, quoted):
    if quoted:
        return "'" + word.replace("'", "'\\''") + "'"
    return word


def run_child(be, cli, args, index):
    executable = cli.expand(args[index])
    if not executable or executable[0] == "#":
        raise ValueError("expected a command name")
    _, argv = be.based._lex_scan(be.api.getvar("argj"), tail=index + 2)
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
    try:
        return int(status) if status is not None else 0
    except ValueError:
        # a non-numeric $return means the child failed (like the 127 path)
        return 1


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
