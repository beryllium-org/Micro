unary = ("-n", "-z", "-e", "-f", "-d", "-s")
strings = ("=", "==", "!=", "<", ">")
numbers = ("-eq", "-ne", "-lt", "-le", "-gt", "-ge")
binary = strings + numbers
words = [cli.expand(word) for word in args]
index = [0]


def next_word():
    if index[0] >= len(words):
        raise ValueError("missing operand")
    word = words[index[0]]
    index[0] += 1
    return word


def compare(left, operator, right):
    if operator in numbers:
        left, right = script["integer"](left), script["integer"](right)
    if operator in ("=", "==", "-eq"):
        return left == right
    if operator in ("!=", "-ne"):
        return left != right
    if operator in ("<", "-lt"):
        return left < right
    if operator == "-le":
        return left <= right
    if operator == "-ge":
        return left >= right
    return left > right


def check(operator, value):
    if operator == "-n":
        return bool(value)
    if operator == "-z":
        return not value
    if not value:
        return False
    try:
        info = cli.api.fs.stat(value)
    except OSError:
        return False
    if operator == "-e":
        return True
    if operator == "-f":
        return info[0] & 0xF000 == 0x8000
    if operator == "-d":
        return info[0] & 0xF000 == 0x4000
    return info[6] > 0


def primary():
    token = next_word()
    if index[0] < len(words) and words[index[0]] in binary:
        return compare(token, next_word(), next_word())
    if token == "!" and index[0] < len(words):
        return not primary()
    if token == "(" and index[0] < len(words):
        value = disjunction()
        if next_word() != ")":
            raise ValueError("missing closing parenthesis")
        return value
    if token in unary and index[0] < len(words):
        return check(token, next_word())
    return bool(token)


def conjunction():
    value = primary()
    while index[0] < len(words) and words[index[0]] == "-a":
        next_word()
        other = primary()
        value = value and other
    return value


def disjunction():
    value = conjunction()
    while index[0] < len(words) and words[index[0]] == "-o":
        next_word()
        other = conjunction()
        value = value or other
    return value


try:
    if cli.name == "[":
        if not args or args[-1] != "]":
            raise ValueError("missing closing ']'")
        words.pop()
    if not words:
        _command_status = 1
    else:
        result = disjunction()
        if index[0] != len(words):
            raise ValueError(f"unexpected operand '{words[index[0]]}'")
        _command_status = 0 if result else 1
except ValueError as err:
    cli.error(err)
    _command_status = 2
