from pathlib import Path

import vh.formatting
import vh.returns
from vh.formatting import as_percent
from vh.returns import total_return


def performance_line(client, start_value, end_value, income=0.0):
    """One line for the month-end note: '<client>: <total return as a percentage>'."""
    return f"{client}: {as_percent(total_return(start_value, end_value, income))}"


def describe_module(module):
    """One line about a module object: '<name> (<file name>): <public names>'."""
    file_name = Path(module.__file__).name
    public_names = [name for name in dir(module) if not name.startswith("_")]
    return f"{module.__name__} ({file_name}): {', '.join(public_names)}"


if __name__ == "__main__":
    # This block runs when the file is run directly. It is skipped when the file is imported.
    print(performance_line("Okafor Family Trust", 4_200_000.0, 4_452_000.0, 42_000.0))
    print(describe_module(vh.returns))
    print(describe_module(vh.formatting))
