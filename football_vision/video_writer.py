"""Single-pass annotated H.264 encoder for browser playback, with OpenCV fallback.

Using FFmpeg as the encoder avoids the previous full-video mp4v -> H.264
transcoding pass. This changes compression, not the frames given to YOLO.
"""
from __future__ import annotations
import shutil
import subprocess
from pathlib import Path
import cv2


def ffmpeg_binary():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, RuntimeError, OSError):
        return shutil.which('ffmpeg')


class VideoSink:
    def __init__(self, output, fps, width, height, browser_ready=False, preset='ultrafast', crf=22):
        self.path=Path(output)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.process=None
        self.writer=None
        self.browser_ready=False
        self.bytes_per_frame=int(width)*int(height)*3
        binary=ffmpeg_binary() if browser_ready else None
        if binary:
            command=[binary,'-hide_banner','-loglevel','error','-nostdin','-y',
                     '-f','rawvideo','-pix_fmt','bgr24','-s',f'{width}x{height}',
                     '-r',str(float(fps)),'-i','pipe:0',
                     '-an','-c:v','libx264','-preset',preset,'-crf',str(int(crf)),
                     '-pix_fmt','yuv420p','-movflags','+faststart',str(self.path)]
            try:
                # DEVNULL instead of PIPE prevents rare blocked encoders with full stderr.
                self.process=subprocess.Popen(command,stdin=subprocess.PIPE,
                                              stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                self.browser_ready=True
            except OSError:
                self.process=None
        if self.process is None:
            self.writer=cv2.VideoWriter(str(self.path),cv2.VideoWriter_fourcc(*'mp4v'),
                                        float(fps),(int(width),int(height)))
            if not self.writer.isOpened():
                raise RuntimeError('Cannot open video encoder. Install FFmpeg or OpenCV MP4 support.')

    def write(self, frame):
        if self.process:
            if frame.nbytes!=self.bytes_per_frame:
                raise ValueError('Encoder frame dimensions changed')
            try:
                # The C-contiguous OpenCV frame can be passed as a buffer.
                # Avoid another full-frame Python bytes allocation every frame.
                if not frame.flags.c_contiguous:
                    frame = frame.copy(order='C')
                self.process.stdin.write(memoryview(frame).cast('B'))
            except (OSError, BrokenPipeError) as exc:
                raise RuntimeError('FFmpeg H.264 encoder stopped unexpectedly') from exc
        else:
            self.writer.write(frame)

    def release(self):
        if self.writer is not None:
            self.writer.release()
            self.writer=None
        if self.process is not None:
            try:
                if self.process.stdin:
                    self.process.stdin.close()
                code=self.process.wait(timeout=60)
                if code:
                    raise RuntimeError(f'H.264 encoder failed (code {code}); check your FFmpeg installation')
            except subprocess.TimeoutExpired as exc:
                self.process.kill();self.process.wait()
                raise RuntimeError('H.264 encoder did not exit') from exc
            finally:
                self.process=None


class AsyncVideoSink:
    """Bounded, ordered encoder worker; overlaps CPU/GPU analysis with video I/O.

    The writer owns the same actual VideoSink (and encoding settings) as the
    synchronous pipeline. Frames are immutable independent draw() outputs.
    Blocking queue puts provide backpressure instead of unbounded memory use.
    """

    def __init__(self, sink, max_pending=2):
        import queue
        import threading

        if not 1 <= max_pending <= 8:
            raise ValueError('Encoder queue must be in [1,8]')
        self.sink = sink
        self.browser_ready = sink.browser_ready
        self._queue = queue.Queue(maxsize=max_pending)
        self._stop = object()
        self._error = None
        self._closed = False
        self._thread = threading.Thread(target=self._worker, daemon=True, name='football-encode')
        self._thread.start()

    def _worker(self):
        while True:
            item = self._queue.get()
            try:
                if item is self._stop:
                    return
                if self._error is None:
                    try:
                        self.sink.write(item)
                    except Exception as exc:
                        self._error = exc
            finally:
                self._queue.task_done()

    def _put(self, item):
        import queue
        while True:
            if self._error is not None:
                raise RuntimeError('Background video encoding failed') from self._error
            try:
                self._queue.put(item, timeout=0.1)
                return
            except queue.Full:
                if not self._thread.is_alive():
                    raise RuntimeError('Background encoder unexpectedly terminated')

    def write(self, frame):
        if self._closed:
            raise RuntimeError('Cannot write to a closed video sink')
        self._put(frame)

    def release(self):
        if self._closed:
            return
        self._closed = True
        try:
            # Even if encoding failed, release the sink and terminate the
            # worker.  Never hang on a full bounded queue after an error.
            while self._thread.is_alive():
                try:
                    self._queue.put(self._stop, timeout=0.1)
                    break
                except Exception:
                    if self._error is not None:
                        continue
            self._thread.join(timeout=120)
            if self._thread.is_alive():
                raise RuntimeError('Background encoder did not drain the queue')
        finally:
            try:
                self.sink.release()
            finally:
                if self._error is not None:
                    raise RuntimeError('Background encoder failed') from self._error
