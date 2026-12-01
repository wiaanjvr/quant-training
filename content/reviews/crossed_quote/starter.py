from pydantic import BaseModel


class Quote(BaseModel):
    """A two-sided quote: `bid` and `ask` are prices per share."""

    ...
