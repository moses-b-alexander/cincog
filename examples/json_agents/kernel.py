"""Per-cell transition for one legal transfer on a nine-cell board."""


def cell_after(count: int, index: int, source: int, dest: int) -> int:
    """pre: count >= 0 and 0 <= index < 9
    pre: (source == -1 and dest == -1) or (0 <= source < 9 and 0 <= dest < 9 and source != dest)
    pre: index != source or count > 0
    post: __return__ == (count - 1 if index == source else count + 1 if index == dest else count)
    post: __return__ >= 0
    """
    if index == source:
        return count - 1
    if index == dest:
        return count + 1
    return count
