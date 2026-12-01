import sys
from importlib import metadata


def install_list(modules):
    """Pinned requirement lines ('name==version') for the third-party packages behind a list of imported module names."""
    packages = {name.split(".")[0] for name in modules}
    lines = []
    for package in sorted(packages):
        if package not in sys.stdlib_module_names:
            try:
                installed = metadata.version(package)
            except metadata.PackageNotFoundError as error:
                raise ValueError(f"{package} is not installed here, so it cannot be pinned") from error
            lines.append(f"{package}=={installed}")
    return lines
