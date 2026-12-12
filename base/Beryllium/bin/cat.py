rename_process("cat")
vr("cat.helper", {"be": be, "pv": pv, "term": term})
try:
    exec(be.api.code_load("/bin/coreutils/_scriptutil.py"), vr("cat.helper"))
    vr("cat.prefix", f"{colors.blue_t}cat{colors.endc}")
    vr("cat.paths", be.based.lex(be.api.getvar("argj"), protect=True)[1:])
    if "--" in vr("cat.paths"):
        vr("cat.paths").remove("--")
    be.api.setvar("return", "0")
    for pv[get_pid()]["cat.path"] in vr("cat.paths") or ["-"]:
        vr("cat.path", vr("cat.helper")["expand"](vr("cat.path")))
        if vr("cat.path") == "-":
            vr("cat.data", be.api.getvar("in"))
            if vr("cat.data") is None:
                be.based.error(9, prefix=vr("cat.prefix"))
                be.api.setvar("return", "1")
            else:
                term.nwrite(vr("cat.data"))
        elif not vr("cat.path"):
            be.based.error(4, vr("cat.path"), prefix=vr("cat.prefix"))
            be.api.setvar("return", "1")
        else:
            try:
                with be.api.fs.open(vr("cat.path")) as pv[get_pid()]["cat.file"]:
                    if vr("cat.file") is None:
                        raise OSError("cannot open file")
                    while True:
                        vr("cat.data", vr("cat.file").readline())
                        if not vr("cat.data"):
                            break
                        term.nwrite(vr("cat.data"))
            except OSError:
                be.based.error(4, vr("cat.path"), prefix=vr("cat.prefix"))
                be.api.setvar("return", "1")
finally:
    vr("cat.helper").clear()
    pv[get_pid()].pop("cat.helper", None)
    pv[get_pid()].pop("cat.prefix", None)
    pv[get_pid()].pop("cat.paths", None)
    pv[get_pid()].pop("cat.path", None)
    pv[get_pid()].pop("cat.file", None)
    pv[get_pid()].pop("cat.data", None)
