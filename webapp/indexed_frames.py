"""Lazy access to large tracking JSONL files for the local web viewer.

Index byte offsets without creating thousands of Frame/Player Python objects at
first page load. The last 128 viewed frames are cached for scrubbing and repeated
what-if requests. The 3,500-frame UI safety limit is unchanged.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

from tactictwin.schema import frame_from_dict

_MATCH = re.compile(rb'"match_id"\s*:\s*"([^"\\]+)"')


class IndexedFrames:
    def __init__(self, path, max_frames=3500):
        self.path = Path(path)
        self.offsets = []
        counts = Counter()
        with self.path.open('rb') as file:
            for _ in range(max_frames):
                offset = file.tell()
                line = file.readline()
                if not line:
                    break
                if not line.strip():
                    continue
                self.offsets.append(offset)
                match = _MATCH.search(line)
                # Normal data uses normal JSON string IDs; exotic quoted IDs
                # still load correctly via the slow fallback.
                if match:
                    counts[match.group(1).decode('utf-8')] += 1
                else:
                    counts[json.loads(line)['match_id']] += 1
        self.matches = dict(counts)

    @lru_cache(maxsize=128)
    def _read(self, index):
        with self.path.open('rb') as file:
            file.seek(self.offsets[index])
            return frame_from_dict(json.loads(file.readline()))

    def __len__(self):
        return len(self.offsets)

    def __getitem__(self, index):
        if isinstance(index, slice):
            return [self[i] for i in range(*index.indices(len(self)))]
        if not isinstance(index, int):
            raise TypeError('Frame index must be an integer')
        if index < 0:
            index += len(self)
        if not 0 <= index < len(self):
            raise IndexError(index)
        return self._read(index)

    def __iter__(self):
        for i in range(len(self)):
            yield self[i]
