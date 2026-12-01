rename_process("timeout")


def timeout(cli, args, script):
    scanned = be.based._lex_scan(be.api.getvar("argj"))[1:]
    preserve = False
    index = 0
    for arg in args:
        if arg == "--preserve-status":
            preserve = True
        elif arg == "--":
            index += 1
            break
        else:
            break
        index += 1
    try:
        if len(args) - index < 2:
            raise ValueError("expected a duration and command")
        seconds = script["duration"](cli.expand(args[index]))
        scanned = scanned[index + 1 :]
        if not seconds:
            return script["run_child"](be, cli, scanned)
    except (ValueError, OverflowError) as err:
        cli.error(err)
        return 125

    previous_deadline = getattr(be.based, "_command_deadline", None)
    previous_check = cli.term.is_interrupted
    previous_break = be.chkbreak
    own_deadline = time.monotonic() + seconds
    deadline = own_deadline
    if previous_deadline is not None:
        deadline = min(deadline, previous_deadline)
    be.based._command_deadline = deadline

    def expired_or_interrupted():
        return time.monotonic() >= deadline or previous_check()

    def expired_or_break():
        return time.monotonic() >= deadline or previous_break()

    cli.term.is_interrupted = expired_or_interrupted
    be.chkbreak = expired_or_break
    try:
        status = script["run_child"](be, cli, scanned)
    except ValueError as err:
        cli.error(err)
        return 125
    finally:
        cli.term.is_interrupted = previous_check
        be.chkbreak = previous_break
        be.based._command_deadline = previous_deadline
    if time.monotonic() >= own_deadline and not preserve:
        return 124
    return status


script = {}
exec(be.api.code_load("/bin/_scriptutil.py"), script)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, timeout, script)
