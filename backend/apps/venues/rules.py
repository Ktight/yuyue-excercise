SUPPORTED_VENUE_STATUSES = frozenset({"active", "disabled"})


def is_supported_venue_status(status: str) -> bool:
    return status in SUPPORTED_VENUE_STATUSES
