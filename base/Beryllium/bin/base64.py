rename_process(be.based.lex(be.api.getvar("argj"))[0])

storage = {}
exec(be.api.code_load("/bin/_storageutil.py"), storage)
encoding = {}
exec(be.api.code_load("/bin/_basen.py"), encoding)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, encoding["basen"], storage)
