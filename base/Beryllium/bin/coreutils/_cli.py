be.api.setvar("return", "1")
vr(
    "_cli.scope",
    {
        "be": be,
        "pv": pv,
        "term": term,
        "colors": colors,
        "gc": gc,
        "vr": vr,
        "vra": vra,
        "vrp": vrp,
        "vrd": vrd,
        "get_pid": get_pid,
        "rename_process": rename_process,
    },
)
try:
    exec(be.api.code_load("/bin/coreutils/_textutil.py"), vr("_cli.scope"))
    vr("_cli.scope")["run_stage"](vr("_cli.stage"))
finally:
    vr("_cli.scope").clear()
    vrd("_cli.scope")
    vrd("_cli.stage")
