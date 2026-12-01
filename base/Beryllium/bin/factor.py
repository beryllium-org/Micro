rename_process("factor")


def factor(cli, args, helpers):
    _, _, tokens = cli.options(args)
    failed = False

    def print_factors(token):
        nonlocal failed
        if cli.term.is_interrupted():
            raise KeyboardInterrupt
        digits = token[1:] if token.startswith("+") else token
        if not digits or any(char not in "0123456789" for char in digits):
            cli.error(f"'{token}' is not a nonnegative integer")
            failed = True
            return
        value = int(digits)
        cli.term.nwrite(f"{value}:")
        if value > 1:
            for divisor in (2, 3):
                while value % divisor == 0:
                    cli.term.nwrite(f" {divisor}")
                    value //= divisor
            divisor, step = 5, 2
            while divisor * divisor <= value:
                if divisor % 257 == 0 and cli.term.is_interrupted():
                    raise KeyboardInterrupt
                while value % divisor == 0:
                    cli.term.nwrite(f" {divisor}")
                    value //= divisor
                divisor, step = divisor + step, 6 - step
            if value > 1:
                cli.term.nwrite(f" {value}")
        cli.term.write()

    if tokens:
        for token in tokens:
            print_factors(token)
    else:
        with cli.inputs(["-"]) as sources:
            for line in sources[0]:
                for token in line.split():
                    print_factors(token)
    return int(failed)


helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, factor)
