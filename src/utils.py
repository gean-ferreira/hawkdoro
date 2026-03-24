def format_time(seconds: int) -> str:
    """Format a duration in seconds as MM:SS, clamped to zero."""
    m, s = divmod(max(0, seconds), 60)
    return f"{m:02d}:{s:02d}"
