import asyncio


async def roll_call(desks, ask, timeout):
    """Ask every desk for its exposure at once.

    Returns desk -> exposure in millions, in the order of desks, with None for a desk that did not
    answer within `timeout` seconds.
    """
    desks = list(desks)

    async def one(desk):
        try:
            return await asyncio.wait_for(ask(desk), timeout)   # cancels the request if it overruns
        except TimeoutError:
            return None

    answers = await asyncio.gather(*(one(desk) for desk in desks))
    return dict(zip(desks, answers))
