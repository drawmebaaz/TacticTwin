"""Ordered bounded frame prefetcher: overlap OpenCV decode with model inference.

Only the producer thread calls VideoCapture.read; frames stay in exact video
order and no frame is skipped. Three 720p frames consume about 8 MB RAM.
Disable with `prefetch=0` to diagnose problematic codecs on Windows.
"""
from __future__ import annotations

import queue
import threading

_END = object()


class VideoFrameReader:
    def __init__(self, capture, max_frames=None, prefetch=0, prepare=None):
        self.capture = capture
        self.prepare = prepare
        self.limit = int(max_frames) if max_frames else None
        self.prefetch = max(0, int(prefetch))
        self.count = 0
        self._closed = threading.Event()
        self._exception = None
        self._queue = queue.Queue(maxsize=self.prefetch) if self.prefetch else None
        self._thread = None
        if self._queue is not None:
            self._thread = threading.Thread(target=self._produce, name='football-decode', daemon=True)
            self._thread.start()

    def _put(self, item):
        while not self._closed.is_set():
            try:
                self._queue.put(item, timeout=0.1)
                return
            except queue.Full:
                continue

    def _produce(self):
        n = 0
        try:
            while not self._closed.is_set() and (self.limit is None or n < self.limit):
                ok, frame = self.capture.read()
                if not ok:
                    break
                self._put(self.prepare(frame) if self.prepare else frame)
                n += 1
        except Exception as exc:
            self._exception = exc
        finally:
            self._put(_END)

    def __iter__(self):
        return self

    def __next__(self):
        if self.limit is not None and self.count >= self.limit:
            raise StopIteration
        if self._queue is None:
            ok, frame = self.capture.read()
            if not ok:
                raise StopIteration
            if self.prepare:
                frame = self.prepare(frame)
        else:
            frame = self._queue.get()
            if frame is _END:
                if self._exception is not None:
                    raise RuntimeError('Background video decode or preparation failed') from self._exception
                raise StopIteration
        self.count += 1
        return frame

    def close(self):
        self._closed.set()
        if self._thread is not None:
            self._thread.join(timeout=2)
        # Caller retains ownership of VideoCapture and releases it after close.
