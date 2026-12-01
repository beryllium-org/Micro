rename_process("rmdir")
vr("opts", be.api.xarg())
if ("help" in vr("opts")["o"]) or ("h" in vr("opts")["o"]):
    be.api.setvar("argj", "a /usr/share/help/rmdir.txt")
    be.based.command.fpexec("/bin/cat.py")
    be.api.setvar("return", "1")
else:
    if len(vr("opts")["w"]) > 0:
        for pv[get_pid()]["i"] in vr("opts")["w"]:
            if be.api.fs.isdir(vr("i")) == 1:
                vr("pr", be.api.fs.resolve(vr("i")))
                if not len(be.api.fs.listdir(vr("pr"))):
                    try:
                        try:
                            be.api.fs.rmdir(vr("pr"))
                        except OSError:
                            be.based.error(4, vr("pr"), prefix="rmdir")
                    except RuntimeError:
                        be.based.error(7, prefix="rmdir")
                else:
                    be.based.error(16, prefix="rmdir")
            else:
                be.based.error(17, prefix="rmdir")
