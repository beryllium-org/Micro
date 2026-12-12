try:
    if not args or args == ["-p"]:
        for pv[get_pid()]["export.name"] in sorted(be.based._exports or ()):
            if vr("export.name") in be.based.user_vars:
                vr(
                    "export.value",
                    script["quote"](str(be.based.user_vars[vr("export.name")]), True),
                )
                term.write(f"export {vr('export.name')}={vr('export.value')}")
            else:
                term.write(f"export {vr('export.name')}")
    else:
        vr("export.remove", args[:1] == ["-n"])
        if vr("export.remove"):
            args.pop(0)
        if args[:1] == ["--"]:
            args.pop(0)
        if not args:
            raise ValueError("expected a variable name")
        for pv[get_pid()]["export.operand"] in args:
            vr("export.fields", vr("export.operand").split("=", 1))
            vr("export.name", vr("export.fields")[0])
            script["check_name"](vr("export.name"))
            if vr("export.name")[0].isdigit() or not all(
                c.isalpha() or c.isdigit() or c == "_" for c in vr("export.name")
            ):
                raise ValueError(f"invalid variable name '{vr('export.name')}'")
            if vr("export.name") in be.based.system_vars:
                if vr("export.remove") or len(vr("export.fields")) == 2:
                    raise ValueError(
                        f"cannot change system variable '{vr('export.name')}'"
                    )
                continue
            if vr("export.remove"):
                if len(vr("export.fields")) == 2:
                    raise ValueError("-n takes names only")
                if be.based._exports:
                    be.based._exports.discard(vr("export.name"))
            else:
                if len(vr("export.fields")) == 2:
                    be.api.setvar(vr("export.name"), cli.expand(vr("export.fields")[1]))
                if be.based._exports is None:
                    be.based._exports = set()
                be.based._exports.add(vr("export.name"))
finally:
    pv[get_pid()].pop("export.name", None)
    pv[get_pid()].pop("export.value", None)
    pv[get_pid()].pop("export.remove", None)
    pv[get_pid()].pop("export.operand", None)
    pv[get_pid()].pop("export.fields", None)
