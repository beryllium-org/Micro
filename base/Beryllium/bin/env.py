rename_process("env")


def env(cli, args, script):
    based = be.based
    scanned = based._lex_scan(be.api.getvar("argj"))[1:]
    previous = based.user_vars
    hidden_before = getattr(based, "_hidden_environment", ())
    previous_get = be.api.getvar
    previous_expand = be.api.adv_input
    channels = script["CHANNELS"]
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
        if clear:
            hidden.update(script["environment"](based))
            local = {key: previous[key] for key in channels if key in previous}
        else:
            local = previous.copy()
        for name in remove:
            script["check_name"](name)
            local.pop(name, None)
            hidden.add(name)
        while index < len(args) and "=" in args[index]:
            name, value = args[index].split("=", 1)
            script["check_name"](name)
            local[name] = cli.expand(value)
            hidden.discard(name)
            index += 1
        if null and index < len(args):
            raise ValueError("-0 applies only when printing the environment")
    except ValueError as err:
        cli.error(err)
        return 125

    def getvar(name):
        if name in hidden and name not in based.user_vars:
            return None
        return previous_get(name)

    def expand(name, _type=str):
        if name in hidden and name not in based.user_vars:
            return _type("")
        return previous_expand(name, _type)

    based.user_vars = local
    based._hidden_environment = hidden
    be.api.getvar = getvar
    be.api.adv_input = expand
    run_command = index < len(scanned)
    try:
        if run_command:
            return script["run_child"](be, cli, scanned[index:])
        values = script["environment"](based)
        for name in sorted(values):
            cli.term.write(f"{name}={values[name]}", end="\x00" if null else "\n")
    except ValueError as err:
        cli.error(err)
        return 125
    finally:
        be.api.getvar = previous_get
        be.api.adv_input = previous_expand
        based._hidden_environment = hidden_before
        based.user_vars = previous
        if run_command:
            if "out" in local:
                previous["out"] = local["out"]
            else:
                previous.pop("out", None)


script = {}
exec(be.api.code_load("/bin/_scriptutil.py"), script)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, env, script)
