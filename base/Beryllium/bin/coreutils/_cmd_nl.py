_, options, paths = cli.options(args, values="bvisw")
style = options.get("b", ["t"])[-1]
if style not in ("a", "t", "n"):
    raise ValueError("-b expects 'a', 't', or 'n'")
number = int(options.get("v", ["1"])[-1])
step = int(options.get("i", ["1"])[-1])
width = int(options.get("w", ["6"])[-1])
if step < 1 or width < 1:
    raise ValueError("increment and width must be positive")
separator = options.get("s", ["\t"])[-1]
path = cli.input_path(paths)

with cli.inputs([path]) as sources:
    for line in sources[0]:
        if style == "a" or (style == "t" and line != "\n"):
            digits = str(number)
            cli.term.nwrite(" " * (width - len(digits)) + digits + separator)
            number += step
        else:
            cli.term.nwrite(" " * (width + len(separator)))
        cli.term.write(helper["line_text"](line))
