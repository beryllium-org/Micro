import time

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
    index += 1
except (ValueError, OverflowError) as err:
    cli.error(err)
    raise CommandExit(125)

if not seconds:
    try:
        _command_status = script["run_child"](be, cli, args, index)
    except ValueError as err:
        cli.error(err)
        _command_status = 125
else:
    had_deadline = hasattr(be.based, "_command_deadline")
    previous_deadline = getattr(be.based, "_command_deadline", None)
    previous_check = term.is_interrupted
    previous_break = be.chkbreak
    own_deadline = time.monotonic() + seconds
    deadline = own_deadline
    if previous_deadline is not None:
        deadline = min(deadline, previous_deadline)
    expired = False

    def own_timeout():
        global expired
        expired = time.monotonic() >= own_deadline
        return expired

    def expired_or_interrupted():
        return own_timeout() or previous_check()

    def expired_or_break():
        return own_timeout() or previous_break()

    try:
        be.based._command_deadline = deadline
        term.is_interrupted = expired_or_interrupted
        be.chkbreak = expired_or_break
        status = script["run_child"](be, cli, args, index)
    except KeyboardInterrupt:
        if not expired:
            raise
        status = 1
    except ValueError as err:
        cli.error(err)
        status = 125
    finally:
        term.is_interrupted = previous_check
        be.chkbreak = previous_break
        if had_deadline:
            be.based._command_deadline = previous_deadline
        elif hasattr(be.based, "_command_deadline"):
            del be.based._command_deadline
    if time.monotonic() >= own_deadline and not preserve:
        _command_status = 124
    else:
        _command_status = status
