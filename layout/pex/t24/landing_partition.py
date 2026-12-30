"""Area rule for the landing's substrate term; needs only the KLayout Region operators."""


def exposed_region(pad, others_adjacent, pad_net_adjacent):
    """Landing area whose substrate term the deck keeps.

    The deck deducts crossover area only between distinct nets, so wiring on the
    PAD net above or below the landing removes nothing.
    """
    out = pad
    for other, same_net in zip(others_adjacent, pad_net_adjacent, strict=True):
        out = out - (other - same_net)
    return out
