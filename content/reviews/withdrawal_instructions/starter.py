def clean_instruction(row):
    """One withdrawal instruction, cleaned and typed. Raises ValueError(reason) if it is unusable."""
    ...


def split_instructions(rows):
    """Sort instructions into (ready, held): clean records, and (position, reason) for each failure."""
    ...
