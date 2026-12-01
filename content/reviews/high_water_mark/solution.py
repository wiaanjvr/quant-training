def watermark_tracker(initial_mark):
    """Return a function(value) giving the gain above the high-water mark, which it then raises."""
    mark = initial_mark

    def gain_above_mark(value):
        nonlocal mark
        if value <= mark:
            return 0.0
        gain = value - mark
        mark = value
        return gain

    return gain_above_mark
