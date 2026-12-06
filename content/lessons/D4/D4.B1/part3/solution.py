import numpy as np

def client_map_decision(nearest_distances, previous_labels, new_labels, distance_limit, disagreement_limit):
    distances = np.asarray(nearest_distances, dtype=float)
    before = np.asarray(previous_labels); after = np.asarray(new_labels)
    if distances.ndim != 1 or before.shape != distances.shape or after.shape != distances.shape or not len(distances):
        raise ValueError("all vectors must be non-empty and aligned")
    if not np.isfinite(distances).all() or (distances < 0).any() or distance_limit < 0 or not 0 <= disagreement_limit <= 1:
        raise ValueError("distances and limits are invalid")
    changed = before != after
    change_rate = float(changed.mean()); far = distances > distance_limit
    review = far | (changed & (change_rate > disagreement_limit))
    reasons = ["distance" if far[i] else ("membership_change" if review[i] else "stable") for i in range(len(distances))]
    action = "review" if review.any() else ("monitor" if changed.any() else "retain_map")
    return {"review_rows": np.flatnonzero(review).tolist(), "reasons": reasons,
            "change_rate": change_rate, "action": action,
            "limitations": "The client-book map is descriptive triage, not suitability, expected-return or client-intent evidence."}
