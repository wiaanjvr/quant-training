# Explore: binary Kelly and the mandate's caps. Nothing here is graded.
import math

probability = 0.50
upside = 0.10
downside = 0.10
kelly_scale = 1.0
max_position = 0.15

raw_kelly = probability / downside - (1 - probability) / upside
full_kelly = max(0.0, raw_kelly)
recommended = min(max_position, kelly_scale * full_kelly)

growth = (
    probability * math.log1p(recommended * upside)
    + (1 - probability) * math.log1p(-recommended * downside)
)

print(f"full Kelly before caps: {raw_kelly:.4f}")
print(f"recommended position: {recommended:.4f}")
print(f"expected log growth per trial: {growth:.6f}")
