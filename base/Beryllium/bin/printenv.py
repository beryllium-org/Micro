rename_process("printenv")


def printenv(cli, args, script):
    for index, arg in enumerate(args):
        if arg == "--":
            break
        if arg == "--null":
            args[index] = "-0"
    flags, _, names = cli.options(args, flags="0")
    values = script["environment"](be.based)
    ending = "\x00" if "0" in flags else "\n"
    missing = False
    for name in names or sorted(values):
        if name in values:
            field = str(values[name])
            cli.term.write(field if names else f"{name}={field}", end=ending)
        else:
            missing = True
    return int(missing)


script = {}
exec(be.api.code_load("/bin/_scriptutil.py"), script)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, printenv, script)
