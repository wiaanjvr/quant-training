def real_return(nominal_return, inflation):
    """Growth in purchasing power, as a decimal, given a nominal return and inflation."""
    return (1 + nominal_return) / (1 + inflation) - 1
