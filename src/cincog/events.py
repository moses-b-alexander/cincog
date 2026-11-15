"""Append-only event records with cheap transactional copies and detached reads."""
from collections.abc import Sequence
import json

from .core import canonical


class EventLog(Sequence):
    def __init__(self, events=()):
        self._records = []
        self._kinds = {}
        for event in events:
            self.append(event)

    def append(self, event):
        encoded = canonical(event)
        self._kinds.setdefault(event["kind"], []).append(len(self._records))
        self._records.append(encoded)

    def __len__(self):
        return len(self._records)

    def __getitem__(self, index):
        if isinstance(index, slice):
            return [json.loads(record) for record in self._records[index]]
        return json.loads(self._records[index])

    def of_kind(self, kind):
        return [self[index] for index in self._kinds.get(kind, ())]

    def count_kind(self, kind):
        return len(self._kinds.get(kind, ()))

    def __deepcopy__(self, memo):
        result = type(self)()
        # Encoded records are immutable; only append indices/lists need copying.
        result._records = self._records.copy()
        result._kinds = {kind: indices.copy() for kind, indices in self._kinds.items()}
        memo[id(self)] = result
        return result
