rename_process("expr")


def expr(cli, args, script):
    levels = {
        "|": 1,
        "&": 2,
        "=": 3,
        "==": 3,
        "!=": 3,
        "<": 3,
        "<=": 3,
        ">": 3,
        ">=": 3,
        "+": 4,
        "-": 4,
        "*": 5,
        "/": 5,
        "%": 5,
        ":": 6,
    }
    if args[:1] == ["--"]:
        args = args[1:]
    operands = [cli.expand(word) for word in args]
    index = 0

    def read():
        nonlocal index
        if index >= len(operands):
            raise ValueError("missing operand")
        value = operands[index]
        index += 1
        return value

    def truth(value):
        if value == "":
            return False
        try:
            return script["integer"](value) != 0
        except ValueError:
            return True

    def match(value, template):
        try:
            import re
        except ImportError:
            raise ValueError("regular expressions are unavailable on this board")
        pattern = []
        capture = False
        escaped = False
        for char in str(template):
            if escaped:
                if char in "(){}+?|":
                    capture = capture or char == "("
                    pattern.append(char)
                else:
                    pattern.append("\\" + char)
                escaped = False
            elif char == "\\":
                escaped = True
            else:
                pattern.append(("\\" if char in "(){}+?|" else "") + char)
        if escaped:
            raise ValueError("unfinished escape in regular expression")
        try:
            result = re.match("".join(pattern), str(value))
            if capture:
                return (result.group(1) or "") if result is not None else ""
            return len(result.group(0)) if result is not None else 0
        except Exception:
            raise ValueError("invalid or unsupported regular expression")

    def atom(evaluate):
        token = read()
        if token == "(":
            result = expression(1, evaluate)
            if read() != ")":
                raise ValueError("missing closing parenthesis")
            return result
        if token == "+":
            return read()
        if token in ("length", "index", "substr", "match"):
            value = atom(evaluate)
            if token == "length":
                return len(str(value)) if evaluate else 0
            second = atom(evaluate)
            if token == "substr":
                third = atom(evaluate)
                if not evaluate:
                    return ""
                start, length = script["integer"](second), script["integer"](third)
                if start < 1 or length < 1:
                    return ""
                return str(value)[start - 1 : start - 1 + length]
            if not evaluate:
                return 0
            if token == "match":
                return match(value, second)
            for position, char in enumerate(str(value), 1):
                if char in str(second):
                    return position
            return 0
        if token in levels or token == ")":
            raise ValueError(f"unexpected operator '{token}'")
        return token

    def apply(op, left, right):
        if op == "|":
            return left if truth(left) else right if truth(right) else 0
        if op == "&":
            return left if truth(left) and truth(right) else 0
        if op == ":":
            return match(left, right)
        if levels[op] == 3:
            try:
                a, b = script["integer"](left), script["integer"](right)
            except ValueError:
                a, b = str(left), str(right)
            if op in ("=", "=="):
                return int(a == b)
            if op == "!=":
                return int(a != b)
            if op == "<":
                return int(a < b)
            if op == "<=":
                return int(a <= b)
            if op == ">":
                return int(a > b)
            return int(a >= b)

        a, b = script["integer"](left), script["integer"](right)
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if not b:
            raise ValueError("division by zero")
        quotient = abs(a) // abs(b)
        if (a < 0) != (b < 0):
            quotient = -quotient
        return quotient if op == "/" else a - b * quotient

    def expression(minimum, evaluate):
        left = atom(evaluate)
        while index < len(operands):
            level = levels.get(operands[index], 0)
            if level < minimum:
                break
            op = read()
            skip = evaluate and (
                (op == "|" and truth(left)) or (op == "&" and not truth(left))
            )
            right = expression(level + 1, evaluate and not skip)
            if evaluate:
                if skip:
                    left = left if op == "|" else 0
                else:
                    left = apply(op, left, right)
        return left

    try:
        value = expression(1, True)
        if index != len(operands):
            raise ValueError(f"unexpected operand '{operands[index]}'")
        cli.term.write(str(value))
        return 0 if truth(value) else 1
    except (ValueError, OverflowError) as err:
        cli.error(err)
        return 2


script = {}
exec(be.api.code_load("/bin/_scriptutil.py"), script)
helper = {}
exec(be.api.code_load("/bin/_textutil.py"), helper)
helper["run"](be, term, expr, script)
