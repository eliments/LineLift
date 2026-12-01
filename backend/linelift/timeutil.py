def time_label(moment):
    """9:00 AM style label for a datetime."""
    return moment.strftime("%I:%M %p").lstrip("0")
