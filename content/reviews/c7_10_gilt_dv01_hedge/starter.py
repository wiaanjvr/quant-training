def hedge_face(position_dv01, hedge_dv01_per_100):
    """Face of the hedge to sell so that the DV01s cancel."""
    ...


def residual_dv01(position_dv01, hedge_dv01_per_100, face_sold):
    """The position's DV01 after selling face_sold of the hedge."""
    ...
