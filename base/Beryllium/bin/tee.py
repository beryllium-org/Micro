rename_process("tee")


def tee(cli, args, helper):
    flags, _, paths = cli.options(args, flags="a")
    data = cli.stdin()
    cli.term.nwrite(data)
    mode = "ab" if "a" in flags else "wb"
    payload = data.encode("utf-8") if paths else b""
    failed = False
    for path in paths:
        try:
            if not path:
                raise OSError("empty file name")
            with cli.api.fs.open(path, mode) as file:
                if file is None:
                    raise OSError(f"cannot open '{path}'")
                if file.write(payload) != len(payload):
                    raise OSError(f"incomplete write to '{path}'")
        except OSError as err:
            cli.error(err)
            failed = True
    return int(failed)


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, tee)
