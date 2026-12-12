be.api.setvar("return", "1")

vr(
    "_cli.scope",
    {
        "be": be,
        "pv": pv,
        "term": term,
        "colors": colors,
        "rename_process": rename_process,
        "vr": vr,
        "vrd": vrd,
        "get_pid": get_pid,
    },
)
try:
    exec(be.api.code_load("/bin/coreutils/_textutil.py"), vr("_cli.scope"))
    vr("_cli.scope")["run_command"]()
finally:
    vr("_cli.scope").clear()
    vrd("_cli.scope")
