"""The verified part of the channel uses two base-26 blocks of four letters."""


def pack(first: int, second: int) -> int:
    """pre: 0 <= first < 456976 and 0 <= second < 456976
    post: __return__ == first * 456976 + second
    post: 0 <= __return__ < 208827064576
    """
    return first * 456976 + second


def project(arm: int, first: int, second: int) -> int:
    """pre: 0 <= arm <= 2 and 0 <= first < 456976 and 0 <= second < 456976
    post: __return__ == (first * 456976 + second if arm == 0 else first if arm == 1 else second)
    """
    if arm == 0:
        return pack(first, second)
    if arm == 1:
        return first
    return second
