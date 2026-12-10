"""Bounded read-only cursor over trusted native pickup/clock lines, off game thread."""
from collections import deque
from pathlib import Path
import os
import re
import threading
import time

PICKUP = re.compile(r'^PSYZ_CLOCK_PICKUP t=(\d+) entity=(\d+) class=(\w+) picker=(\d+) nextthink=(\d+) source=engine_nextthink$')
CLOCK = re.compile(r'^PSYZ_(?:V2_[A-Z_]+|CLOCK_PICKUP)\b[^\r\n]*?\bt=(\d+)\b')
MAJORS = frozenset(('item_armor_body', 'item_health_mega'))
MAX_READ = 131072


class NativeCursor:
    def __init__(self, path):
        self.path = Path(path)
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.reset_requested = True
        self.pickups = deque(maxlen=4096)
        self.latest_ms = None
        self.coverage_since = None
        self.updated_wall = 0.0
        self.status = 'waiting'
        self.thread = threading.Thread(target=self._worker, name='psyz-ff-native-cursor', daemon=True)
        self.thread.start()

    def reset(self):
        with self.lock:
            self.reset_requested = True
            self.pickups.clear()
            self.latest_ms = self.coverage_since = None
            self.updated_wall = 0.0
            self.status = 'reset_pending'

    def close(self):
        self.stop_event.set()

    def snapshot(self):
        with self.lock:
            return {'latest_ms': self.latest_ms, 'coverage_since': self.coverage_since,
                    'updated_wall': self.updated_wall, 'status': self.status,
                    'pickups': tuple(self.pickups)}

    def _line(self, line):
        match = CLOCK.match(line)
        if not match:
            return
        now = int(match[1])
        if self.latest_ms is not None and now < self.latest_ms:
            self.pickups.clear()
            self.coverage_since = now
        if self.coverage_since is None:
            self.coverage_since = now
        self.latest_ms = now
        self.updated_wall = time.monotonic()
        self.status = 'live'
        match = PICKUP.fullmatch(line)
        if match and match[3] in MAJORS:
            self.pickups.append((now, int(match[4]), match[3]))
        while self.pickups and self.pickups[0][0] < now - 120000:
            self.pickups.popleft()

    def _worker(self):
        position = None
        identity = None
        partial = b''
        while not self.stop_event.wait(.2):
            try:
                st = self.path.stat()
                current = (st.st_dev, st.st_ino)
                with self.lock:
                    reset = self.reset_requested
                    self.reset_requested = False
                if reset or identity != current or position is None or st.st_size < position:
                    position, identity, partial = st.st_size, current, b''
                    with self.lock:
                        self.pickups.clear()
                        self.latest_ms = self.coverage_since = None
                        self.updated_wall = 0.0
                        self.status = 'awaiting_native_clock'
                    continue
                if st.st_size - position > MAX_READ:
                    # Missing bytes mean missing pickups: discard coverage, do not
                    # infer that the bot took nothing in an unobserved window.
                    position, partial = st.st_size, b''
                    with self.lock:
                        self.pickups.clear()
                        self.latest_ms = self.coverage_since = None
                        self.status = 'backlog_gap'
                    continue
                with self.path.open('rb') as stream:
                    stream.seek(position)
                    data = stream.read(MAX_READ)
                    position = stream.tell()
                if not data:
                    continue
                lines = (partial + data).split(b'\n')
                partial = lines.pop()
                if len(partial) > 8192:
                    partial = b''
                    with self.lock:
                        self.coverage_since = None
                        self.pickups.clear()
                        self.status = 'overlong_line_gap'
                with self.lock:
                    for line in lines:
                        self._line(line.rstrip(b'\r').decode('ascii', 'replace'))
            except OSError:
                with self.lock:
                    self.status = 'read_error'
                    self.latest_ms = self.coverage_since = None
                    self.pickups.clear()
