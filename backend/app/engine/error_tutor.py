"""Turns a Python error into a lesson.

An error message tells you *what* Python objected to. A learner also needs the
concept behind it and a question that points at the next thing to check. This
module never hands over a fix: it explains, names the concept, and asks.
"""

from __future__ import annotations

import ast
import difflib
import re
from dataclasses import asdict, dataclass


@dataclass
class Explanation:
    title: str  # plain-language name of what went wrong
    what: str  # what happened, in terms of what Python was trying to do
    concept: str  # the underlying idea worth understanding
    ask: str  # a question that directs the next attempt

    def to_dict(self) -> dict:
        return asdict(self)


def _identifiers(code: str) -> set[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", code))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
    return names


def _where(error: dict) -> str:
    line = error.get("line")
    function = error.get("function")
    if line and function:
        return f"line {line}, inside `{function}`"
    if line:
        return f"line {line}"
    return "your code"


def _syntax(error: dict, message: str) -> Explanation:
    text = (error.get("text") or "").strip()
    where = _where(error)
    if "expected ':'" in message:
        return Explanation(
            "A colon is missing",
            f"Python reached the end of the header on {where} and expected a colon.",
            "Statements that introduce a block (`if`, `else`, `for`, `while`, `def`, `class`) end with a colon. "
            "The indented lines underneath are the block that statement controls.",
            "Which statement on that line opens a block, and where does its header end?",
        )
    if "was never closed" in message or "unexpected EOF" in message:
        return Explanation(
            "A bracket was opened but never closed",
            f"Python read to the end of your file still waiting for the bracket opened on {where} to be closed.",
            "Brackets come in pairs. Python reports the opening bracket, but the mistake is wherever the closing "
            "one should have been, which can be several lines later.",
            "Starting from that line, can you pair every opening bracket with its closing partner?",
        )
    if "unmatched" in message or "does not match opening parenthesis" in message:
        return Explanation(
            "Brackets do not pair up",
            f"On {where} Python met a closing bracket that has no matching opening bracket of the same kind.",
            "Round, square and curly brackets must each close in the reverse of the order they were opened.",
            "Reading that line left to right, which bracket is closed before the one inside it?",
        )
    if "unterminated string literal" in message or "EOL while scanning" in message:
        return Explanation(
            "A string is missing its closing quote",
            f"The text that starts on {where} never ends, so Python treated the rest of the line as part of it.",
            "A string begins and ends with the same quote character. A quote inside the text ends it early "
            "unless you use the other kind of quote around the whole string.",
            "Where does that string start, and which character should end it?",
        )
    if "Maybe you meant '=='" in message or "cannot assign to" in message:
        return Explanation(
            "Assignment where a comparison was needed (or the reverse)",
            f"On {where} Python found `=` in a place where a value cannot be stored.",
            "`=` stores a value under a name. `==` asks whether two values are equal. Only names, attributes and "
            "items can sit on the left of `=`.",
            "On that line, are you storing something or asking a question?",
        )
    if "invalid decimal literal" in message or "invalid character" in message:
        return Explanation(
            "Python could not read a number or symbol",
            f"Something on {where} is not valid Python text: often a number with a currency symbol, a thousands "
            "separator, or a percent sign attached.",
            "Numeric literals contain only digits, one optional decimal point and optional underscores "
            "(1_250_000). Currency symbols and `%` belong in strings or in formatting, never in the number itself.",
            "How would you write that amount using only digits and a decimal point?",
        )
    if "f-string" in message:
        return Explanation(
            "An f-string is malformed",
            f"The f-string on {where} has braces or quotes that Python cannot pair up.",
            "Inside an f-string, `{...}` holds an expression and an optional format after a colon, for example "
            "`{value:,.2f}`. The quotes inside the braces must differ from the quotes around the string "
            "on older Python versions.",
            "Does every `{` in that string have a matching `}`?",
        )
    hint = f" The line reads: `{text}`." if text else ""
    return Explanation(
        "Python could not parse this line",
        f"The code on {where} does not follow Python's grammar, so nothing was run.{hint}",
        "A syntax error is found before any of your code executes. The marked position is where Python gave up, "
        "which is at or just after the real mistake; sometimes the cause is on the line above.",
        "Compare that line (and the one before it) with a working example of the same statement. What differs?",
    )


def _indentation(error: dict, message: str) -> Explanation:
    where = _where(error)
    if "expected an indented block" in message:
        return Explanation(
            "A block has no body",
            f"The statement before {where} ends with a colon, so Python expected indented lines beneath it.",
            "Indentation is how Python knows which lines belong to an `if`, a loop or a function. "
            "A header with nothing indented under it controls nothing.",
            "Which lines are meant to belong to that block? Are they indented one level further than its header?",
        )
    if "unindent does not match" in message:
        return Explanation(
            "Indentation levels do not line up",
            f"The line at {where} steps back to an indentation that matches no earlier block.",
            "Each block uses one consistent indentation (four spaces by convention). A line that ends a block "
            "must return exactly to the indentation of an enclosing block.",
            "How many spaces start that line, and how many start the block it should belong to?",
        )
    return Explanation(
        "Unexpected indentation",
        f"The line at {where} is indented more than the line before it, but no block was opened.",
        "Extra indentation is only allowed directly after a line that ends with a colon.",
        "Should that line be part of a block, or should it line up with the line above?",
    )


def explain(error: dict | None, code: str = "") -> dict | None:
    """Explain an error description produced by the sandbox runner."""
    if not error:
        return None
    kind = error.get("type", "")
    message = error.get("message", "") or ""
    where = _where(error)
    text = (error.get("text") or "").strip()

    if kind in ("IndentationError", "TabError"):
        return _indentation(error, message).to_dict()
    if kind == "SyntaxError":
        return _syntax(error, message).to_dict()

    if kind in ("NameError", "UnboundLocalError"):
        match = re.search(r"name '(\w+)' is not defined", message) or re.search(
            r"local variable '(\w+)'|variable '(\w+)'", message
        )
        name = next((g for g in match.groups() if g), None) if match else None
        if kind == "UnboundLocalError" or "cannot access local variable" in message:
            return Explanation(
                "A variable was read before the function assigned it",
                f"On {where} the function uses `{name}` before giving it a value.",
                "If a function assigns to a name anywhere in its body, Python treats that name as local to the "
                "function for the whole body. Reading it before the assignment has run fails, even if a variable "
                "of the same name exists outside.",
                f"Is there a path through the function where `{name}` is used before any line assigns it?",
            ).to_dict()
        suggestion = ""
        if name:
            close = difflib.get_close_matches(name, _identifiers(code) - {name}, n=1, cutoff=0.75)
            if close:
                suggestion = f" Your code does define `{close[0]}`, which is spelled differently."
        return Explanation(
            "Python does not know that name",
            f"On {where} your code uses `{name or 'a name'}`, but nothing by that name exists at that moment."
            f"{suggestion}",
            "A name exists only after an assignment, a `def`, or an `import` has run. Python is case-sensitive, "
            "runs top to bottom, and names created inside a function are not visible outside it.",
            f"Where is `{name or 'that name'}` given a value, and has that line run before this one?",
        ).to_dict()

    if kind == "ZeroDivisionError":
        return Explanation(
            "Division by zero",
            f"On {where} the denominator evaluated to zero.",
            "A return is a change relative to a starting value, so it is undefined when the starting value is "
            "zero. Financial data contains zeros far more often than you would like: unlisted days, "
            "written-off positions, missing fields stored as 0.",
            "Which value is the denominator, and what should your code do when it is zero?",
        ).to_dict()

    if kind == "TypeError":
        if re.search(r"unsupported operand type|can only concatenate|must be str, not", message):
            return Explanation(
                "Two values of incompatible types were combined",
                f"On {where} an operator was applied to values whose types do not work together: {message}.",
                "Every value has a type, and operators mean different things for different types. `+` adds "
                "numbers and joins strings, but it will not mix them. Text that looks like a number "
                "(`'12.5'`) is still text until you convert it.",
                "What is the type of each value on that line? Which one needs converting, and to what?",
            ).to_dict()
        if "missing" in message and "required positional argument" in message:
            return Explanation(
                "A function was called with too few arguments",
                f"On {where}: {message}.",
                "A function's parameters are a contract. Every parameter without a default value must be "
                "supplied on every call, in order or by name.",
                "Compare the call with the function's `def` line. Which parameter did not receive a value?",
            ).to_dict()
        if re.search(r"takes \d+ positional arguments? but \d+ (was|were) given", message):
            return Explanation(
                "A function was called with too many arguments",
                f"On {where}: {message}.",
                "The number of positional arguments in a call cannot exceed the number of parameters in the "
                "function's definition.",
                "Compare the call with the function's `def` line. Which argument has no parameter to receive it?",
            ).to_dict()
        if "got an unexpected keyword argument" in message:
            return Explanation(
                "An argument name does not match any parameter",
                f"On {where}: {message}.",
                "Keyword arguments must use the exact parameter names from the function's definition.",
                "What are the parameter names in the `def` line?",
            ).to_dict()
        if "is not callable" in message:
            return Explanation(
                "Something that is not a function was called",
                f"On {where} your code put brackets after a value that is not a function: {message}.",
                "Round brackets after a name mean 'call this'. If a variable was given the same name as a "
                "function (including built-ins such as `sum`, `max` or `round`), the name now refers to the "
                "variable and the function is hidden.",
                "Is the name before those brackets still a function, or has a variable taken that name?",
            ).to_dict()
        if "is not subscriptable" in message:
            return Explanation(
                "Square brackets used on something that cannot be indexed",
                f"On {where}: {message}.",
                "Indexing with `[...]` works on sequences and mappings (strings, lists, tuples, dicts). "
                "Numbers, None and functions have no items to look up. A `None` here usually means an earlier "
                "function returned nothing.",
                "What is the type of the value just before the square brackets, and where did it come from?",
            ).to_dict()
        if "is not iterable" in message:
            return Explanation(
                "A loop or unpacking was given a single value",
                f"On {where}: {message}.",
                "`for`, `in`, `sum`, `sorted` and unpacking all need a collection they can step through. "
                "A single number or None is not a collection.",
                "What did you intend to loop over, and what does that expression actually evaluate to?",
            ).to_dict()
        if "unhashable type" in message:
            return Explanation(
                "A mutable value was used where a fixed one is required",
                f"On {where}: {message}.",
                "Dictionary keys and set members must be hashable, which in practice means immutable: strings, "
                "numbers and tuples qualify; lists, dicts and sets do not.",
                "Which value is being used as a key or set member, and could a tuple stand in for it?",
            ).to_dict()
        if "'NoneType'" in message:
            return Explanation(
                "A None turned up where a value was needed",
                f"On {where}: {message}.",
                "`None` is what a function returns when it reaches its end without a `return` statement, and "
                "what methods that change an object in place (such as `list.sort()` or `list.append()`) return.",
                "Which expression on that line is None, and which function was supposed to give it a value?",
            ).to_dict()
        return Explanation(
            "A value had the wrong type for this operation",
            f"On {where}: {message}.",
            "Operations are defined for particular types. When Python says a type does not support something, "
            "the value is not what you assumed it was.",
            "Inspect the Variables panel. What is the actual type of each value on that line?",
        ).to_dict()

    if kind == "ValueError":
        if "invalid literal for int()" in message or "could not convert string to float" in message:
            return Explanation(
                "Text could not be converted to a number",
                f"On {where}: {message}.",
                "`int()` and `float()` accept only clean numeric text. Real data arrives with currency symbols, "
                "thousands separators, percent signs, stray spaces and placeholders such as 'n/a'. Cleaning "
                "comes before converting, and missing values need a decision, not a guess.",
                "Exactly which characters in that text are not part of a number?",
            ).to_dict()
        if "values to unpack" in message:
            return Explanation(
                "Unpacking did not match the number of values",
                f"On {where}: {message}.",
                "`a, b = something` requires `something` to contain exactly as many items as there are names "
                "on the left.",
                "How many items does the right-hand side actually contain? Print it and count.",
            ).to_dict()
        return Explanation(
            "A value was the right type but not acceptable",
            f"On {where}: {message}.",
            "ValueError means the kind of value was fine but this particular value makes no sense for the "
            "operation. Well-written functions raise it deliberately to reject bad inputs early.",
            "Which input is out of the acceptable range, and where did it come from?",
        ).to_dict()

    if kind == "IndexError":
        return Explanation(
            "An index beyond the end of a sequence",
            f"On {where} your code asked for a position that does not exist: {message}.",
            "A sequence of length n has positions 0 to n-1. Position n is one past the end, and an empty "
            "sequence has no positions at all. Off-by-one errors in loops over prices are the classic cause.",
            "How long is the sequence at that moment, and what index is being requested?",
        ).to_dict()

    if kind == "KeyError":
        key = message.strip()
        return Explanation(
            "A key that is not in the dictionary",
            f"On {where} your code looked up {key}, which the dictionary does not contain.",
            "`d[key]` insists that the key exists. Keys must match exactly, including capitalisation and stray "
            "spaces. When absence is a normal case (a ticker with no price today), `key in d` or `d.get(key)` "
            "lets you handle it deliberately.",
            "Which keys does the dictionary actually contain? Is this key missing, or spelled differently?",
        ).to_dict()

    if kind == "AttributeError":
        if "'NoneType' object has no attribute" in message:
            return Explanation(
                "A method was called on None",
                f"On {where}: {message}.",
                "The value before the dot is None. That usually means a function returned nothing, or a method "
                "that changes an object in place (`sort`, `append`, `update`) was used as if it returned the "
                "result.",
                "Which expression before the dot is None, and which call was supposed to produce a value?",
            ).to_dict()
        return Explanation(
            "That kind of object has no such attribute or method",
            f"On {where}: {message}.",
            "The methods available after the dot depend on the type of the value. A list has `append`; a string "
            "has `upper`; a float has neither. A misspelt method name produces the same error.",
            "What type is the value before the dot, and does that type really have this method?",
        ).to_dict()

    if kind in ("ModuleNotFoundError", "ImportError"):
        return Explanation(
            "That library is not available on your workstation",
            f"{message}.",
            "The firm's workstation has a controlled set of installed libraries, and new ones are unlocked as "
            "your work requires them. This mirrors real environments, where what is installed is a deliberate, "
            "reviewed decision.",
            "Can this be solved with the libraries listed in the workstation's Libraries panel?",
        ).to_dict()

    if kind == "RecursionError":
        return Explanation(
            "A function kept calling itself",
            f"The recursion in `{error.get('function') or 'your function'}` never reached a stopping case.",
            "A recursive function needs a base case that returns without recursing, and every recursive call "
            "must move closer to it.",
            "Which input reaches the base case, and does each call get nearer to that input?",
        ).to_dict()

    if kind == "TimeLimitExceeded":
        return Explanation(
            "Your code ran out of time",
            f"{message}",
            "Code that does not finish is usually a loop whose exit condition never becomes true, or work that "
            "grows much faster than the data (a loop inside a loop over the same large list).",
            "What must change inside the loop for it to end? Is that change actually happening on every pass?",
        ).to_dict()

    if kind == "MemoryLimitExceeded":
        return Explanation(
            "Your code ran out of memory",
            f"{message}",
            "Memory runs out when a collection grows without bound, or when a full copy of a large dataset is "
            "made at every step.",
            "Which collection keeps growing, and does it need to hold everything at once?",
        ).to_dict()

    if kind == "PermissionError":
        return Explanation(
            "The sandbox blocked that operation",
            f"{message}",
            "Your code runs in an isolated workspace: no network, no other programs, and files only inside the "
            "workspace folder. Production research environments are locked down in the same way to protect "
            "client data.",
            "Can you do this with the files and libraries already in your workspace?",
        ).to_dict()

    if kind == "FileNotFoundError":
        return Explanation(
            "That file does not exist",
            f"On {where}: {message}.",
            "Relative paths are resolved from the workspace folder. File names are case-sensitive, and the "
            "extension is part of the name.",
            "Which files are in your workspace, and what is this one called exactly?",
        ).to_dict()

    if kind == "AssertionError":
        return Explanation(
            "An assertion failed",
            f"On {where} a condition that the code asserts to be true was false. {message}".strip(),
            "`assert` states something that must hold for the rest of the code to make sense. When it fails, "
            "one of your assumptions about the data is wrong.",
            "Which assumption does that assertion encode, and what are the actual values?",
        ).to_dict()

    if kind == "OverflowError":
        return Explanation(
            "A number became too large for a float",
            f"On {where}: {message}.",
            "Floats have a largest representable value (about 1.8e308). Compounding at a rate entered as a "
            "percentage instead of a decimal (12 rather than 0.12) gets there surprisingly quickly.",
            "Are your rates expressed as decimals, and is the exponent what you intended?",
        ).to_dict()

    line_note = f" The line reads: `{text}`." if text else ""
    return Explanation(
        f"{kind or 'An error'} was raised",
        f"On {where}: {message}.{line_note}",
        "Read a traceback from the bottom up: the last line names the error, and the line above it shows "
        "where in your code it happened.",
        "What were the values of the variables on that line when it failed? The Variables panel shows them.",
    ).to_dict()
