based = be.based

previous = based.user_vars
previous_system = based.system_vars
previous_exports = based._exports
had_hidden = hasattr(based, "_hidden_environment")
hidden_before = getattr(based, "_hidden_environment", ())
previous_get = be.api.getvar
previous_expand = be.api.adv_input
index = 0
clear = False
null = False
remove = []
try:
    while index < len(args):
        option = args[index]
        if option == "--":
            index += 1
            break
        if option in ("-i", "-", "--ignore-environment"):
            clear = True
        elif option in ("-0", "--null"):
            null = True
        elif option in ("-u", "--unset"):
            index += 1
            if index == len(args):
                raise ValueError(f"{option} requires a variable name")
            remove.append(cli.expand(args[index]))
        elif option.startswith("--unset="):
            remove.append(cli.expand(option.split("=", 1)[1]))
        elif option.startswith("-u"):
            remove.append(cli.expand(option[2:]))
        elif option.startswith("-"):
            raise ValueError(f"unknown option '{option}'")
        else:
            break
        index += 1

    hidden = set(hidden_before)
    local = {key: previous[key] for key in script["CHANNELS"] if key in previous}
    exported = set()
    if clear:
        hidden.update(previous_system)
        hidden.update(key for key in previous if key not in script["CHANNELS"])
    else:
        for name in previous_exports or ():
            if name in previous:
                local[name] = previous[name]
                exported.add(name)
    for name in remove:
        script["check_name"](name)
        local.pop(name, None)
        exported.discard(name)
        hidden.add(name)
    while index < len(args) and "=" in args[index]:
        name, value = args[index].split("=", 1)
        script["check_name"](name)
        local[name] = cli.expand(value)
        exported.add(name)
        hidden.discard(name)
        index += 1
    if null and index < len(args):
        raise ValueError("-0 applies only when printing the environment")
except ValueError as err:
    cli.error(err)
    raise CommandExit(125)

_env_hidden = hidden
_env_based = based
_env_previous_get = previous_get
_env_previous_expand = previous_expand


def getvar(name):
    if name in _env_hidden and name not in _env_based.user_vars:
        return None
    return _env_previous_get(name)


def expand(name, _type=str):
    if name in _env_hidden and name not in _env_based.user_vars:
        return _type("")
    return _env_previous_expand(name, _type)


run_command = index < len(args)
try:
    if run_command:
        based.system_vars = previous_system.copy()
    based.user_vars = local
    based._exports = exported
    based._hidden_environment = hidden
    be.api.getvar = getvar
    be.api.adv_input = expand
    if run_command:
        _command_status = script["run_child"](be, cli, args, index)
    else:
        values = script["environment"](based)
        for name in sorted(values):
            term.write(f"{name}={values[name]}", end="\x00" if null else "\n")
except ValueError as err:
    cli.error(err)
    _command_status = 125
finally:
    be.api.getvar = previous_get
    be.api.adv_input = previous_expand
    if had_hidden:
        based._hidden_environment = hidden_before
    elif hasattr(based, "_hidden_environment"):
        del based._hidden_environment
    based._exports = previous_exports
    based.system_vars = previous_system
    based.user_vars = previous
    if run_command:
        if "out" in local:
            previous["out"] = local["out"]
        else:
            previous.pop("out", None)
