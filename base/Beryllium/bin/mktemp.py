rename_process("mktemp")


def mktemp(cli, args, storage):
    flags, options, paths = cli.options(args, flags="d", values="p")
    if len(paths) > 1:
        raise ValueError("expected at most one template")
    template = paths[0] if paths else "tmp.XXXXXXXXXX"
    if len(template) - len(template.rstrip("X")) < 3:
        raise ValueError("template must end with at least three X characters")
    directory = options.get("p", ["/tmp"])[-1]
    if "p" in options and (template.startswith(("/", "~/", "&/")) or not directory):
        raise ValueError("-p requires a non-empty directory and a relative template")
    if not paths:
        # The default template lives under TMPDIR (or /tmp) like GNU.
        try:
            from os import getenv
        except ImportError:
            getenv = None
        if directory == "/tmp" and getenv is not None:
            directory = getenv("TMPDIR") or "/tmp"
    if "p" in options or not paths:
        template = directory.rstrip("/") + "/" + template

    native = storage["absolute"](cli.api.fs, template)
    with storage["Writable"](native):
        path, file = storage["temporary"](native, directory="d" in flags)
        if file is not None:
            file.close()
    cli.term.write(storage["display"](vr("root", pid=0), path))


storage = {}
exec(be.api.code_load("/bin/_storageutil.py"), storage)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, mktemp, storage)
