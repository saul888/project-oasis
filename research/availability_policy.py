"""A pre-probe choice between two complete OASIS grasp controllers."""

THRESHOLD = 4 / 7


def route(availability, side):
    """Forecast is a probability. Neither realized visibility nor task sign is known."""
    if side not in (-1, 1) or not 0 <= availability <= 1:
        raise ValueError("invalid camera forecast")
    if availability < THRESHOLD:
        return "read"
    return "nominal" if side == -1 else "opposite"
