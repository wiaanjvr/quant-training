def hedge_face(position_dv01, hedge_dv01_per_100):
    """Face of the hedge to sell so that the DV01s cancel."""
    return 100 * position_dv01 / hedge_dv01_per_100


def residual_dv01(position_dv01, hedge_dv01_per_100, face_sold):
    """The position's DV01 after selling face_sold of the hedge."""
    return position_dv01 - face_sold / 100 * hedge_dv01_per_100


print(round(hedge_face(3420, 0.0427)), round(residual_dv01(3420, 0.0427, 7_000_000), 2))
