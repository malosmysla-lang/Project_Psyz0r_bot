"""Transport aliases for the original human-training room; LAB is excluded."""
TRAINING_PORTS = frozenset(("27961", "28031", "28032"))


def is_training_port(value):
    return str(value) in TRAINING_PORTS
