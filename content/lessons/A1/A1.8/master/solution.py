import sys
from importlib import metadata


def parse_requirements(path):
    """Read a requirements file: a dict of package name (lower case) -> pinned version (text)."""
    pins = {}
    with open(path, encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.split("#")[0].strip()
            if line != "":
                parts = [part.strip() for part in line.split("==")]
                if len(parts) != 2 or parts[0] == "" or parts[1] == "":
                    raise ValueError(f"not an exact pin (expected name==version): {line}")
                name = parts[0].lower()
                if name in pins:
                    raise ValueError(f"{name} is pinned more than once: {line}")
                pins[name] = parts[1]
    return pins


def in_virtual_environment():
    """True if this Python is running inside a virtual environment."""
    return sys.prefix != sys.base_prefix


def installed_version(name):
    """The installed version of a package as text, or None if it is not installed here."""
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def check_environment(path):
    """Compare the pins in a requirements file with this environment: a list of problems, in file order."""
    problems = []
    for name, required in parse_requirements(path).items():
        installed = installed_version(name)
        if installed is None:
            problems.append(f"{name}: requires {required}, not installed")
        elif installed != required:
            problems.append(f"{name}: requires {required}, found {installed}")
    return problems


if __name__ == "__main__":
    print("In a virtual environment:", in_virtual_environment())
    print(parse_requirements("requirements.txt"))
    for problem in check_environment("requirements.txt"):
        print(problem)
