"""Фоновые задачи: не больше одного потока на канал."""

import threading

from PySide6.QtCore import QObject, QThread, Signal

from app.core.errors import Cancelled, SiteError


class Task(QThread):
    progress = Signal(int)

    def __init__(self, channel, function, on_success, on_error, on_progress):
        super().__init__()
        self.channel = channel
        self.function = function
        self.on_success = on_success
        self.on_error = on_error
        self.on_progress = on_progress
        self.cancel_event = threading.Event()
        self.value = None
        self.error = None

    def check_cancel(self):
        if self.cancel_event.is_set():
            raise Cancelled

    def run(self):
        try:
            self.value = self.function(self)
        except Cancelled:
            self.cancel_event.set()
        except SiteError as exc:
            self.error = str(exc)
        except Exception as exc:  # любая ошибка должна дойти до интерфейса
            self.error = f"{type(exc).__name__}: {exc}"


class TaskRunner(QObject):
    """Новая задача в занятом канале отменяет старую и ждёт её выхода.

    Результат отменённой задачи не доставляется.
    """

    idle = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.running = {}
        self.pending = {}

    def busy(self, channel=None):
        if channel is None:
            return bool(self.running)
        return channel in self.running

    def start(self, channel, function, on_success, on_error, on_progress=None):
        task = Task(channel, function, on_success, on_error, on_progress)
        if channel in self.running:
            self.running[channel].cancel_event.set()
            self.pending[channel] = task
        else:
            self._launch(task)

    def cancel(self, channel):
        self.pending.pop(channel, None)
        if channel in self.running:
            self.running[channel].cancel_event.set()

    def cancel_all(self):
        for channel in list(self.running):
            self.cancel(channel)

    def _launch(self, task):
        self.running[task.channel] = task
        # Связанные методы: слоты выполняются в GUI-потоке.
        task.progress.connect(self._progress)
        task.finished.connect(self._finished)
        task.start()

    def _progress(self, value):
        task = self.sender()
        if task.on_progress and not task.cancel_event.is_set():
            task.on_progress(value)

    def _finished(self):
        task = self.sender()
        task.wait()
        del self.running[task.channel]

        if task.channel in self.pending:
            self._launch(self.pending.pop(task.channel))

        if not task.cancel_event.is_set():
            if task.error is None:
                task.on_success(task.value)
            else:
                task.on_error(task.error)

        if not self.running:
            self.idle.emit()
