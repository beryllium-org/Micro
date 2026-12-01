rename_process("sleep")


def pause():
    # exec helper here: top-level assignments are invisible to this function
    # under fpexec's bare exec() (throwaway locals scope).
    helper = {"be": be, "pv": pv, "term": term}
    exec(be.api.code_load("/bin/_scriptutil.py"), helper)
    expand = helper["expand"]
    prefix = f"{colors.blue_t}sleep{colors.endc}"
    args = be.based.lex(be.api.getvar("argj"))[1:]
    if args in (["-h"], ["--help"]):
        be.api.setvar("argj", "a /usr/share/help/sleep.txt")
        be.based.command.fpexec("/bin/cat.py")
        return
    if not args:
        term.write(f"{prefix}: missing operand")
        return

    multipliers = {"s": 1, "m": 60, "h": 3600, "d": 86400}
    total = 0.0
    for arg in args:
        arg = expand(arg)
        multiplier = multipliers.get(arg[-1:])
        try:
            duration = float(arg[:-1] if multiplier is not None else arg)
            total += duration * (multiplier if multiplier is not None else 1)
            if not (duration >= 0 and total < float("inf")):
                raise ValueError
        except ValueError:
            term.write(f"{prefix}: invalid time interval '{arg}'")
            return

    end = time.monotonic() + total
    while True:
        now = time.monotonic()
        remaining = end - now
        if remaining <= 0:
            break
        if term.is_interrupted():
            raise KeyboardInterrupt
        deadline = getattr(be.based, "_command_deadline", None)
        if deadline is not None:
            remaining = min(remaining, deadline - now)
        time.sleep(min(remaining, 0.5))
    be.api.setvar("return", "0")


be.api.setvar("return", "1")
pause()
