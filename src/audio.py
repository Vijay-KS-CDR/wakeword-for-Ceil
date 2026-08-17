"""
Audio input capture module for OpenWakeWord / ViolaWake.
Streams 16kHz, 16-bit mono PCM in 1280-sample chunks (80ms).
"""

from __future__ import annotations

import logging
import queue
from typing import Generator
import numpy as np
import sounddevice as sd

from src.config import (
    AUDIO_DEVICE_INDEX,
    FRAME_SAMPLES,
    SAMPLE_RATE,
    CHANNELS,
    GAIN,
)

logger = logging.getLogger(__name__)


def list_audio_devices() -> list[dict]:
    """Query and return all available audio input devices."""
    devices = sd.query_devices()
    default_input = sd.default.device[0]
    input_devices = []

    for idx, dev in enumerate(devices):
        if dev.get("max_input_channels", 0) > 0:
            is_default = (idx == default_input)
            hostapi = sd.query_hostapis(dev.get("hostapi", 0))["name"]
            input_devices.append({
                "index": idx,
                "name": dev.get("name", "Unknown"),
                "channels": dev.get("max_input_channels", 1),
                "samplerate": dev.get("default_samplerate", 16000),
                "hostapi": hostapi,
                "is_default": is_default,
            })
    return input_devices


class MicrophoneStream:
    """Captures microphone audio and yields 80ms (1280 samples) 16kHz mono int16 PCM arrays."""

    def __init__(
        self,
        device_index: int | None = AUDIO_DEVICE_INDEX,
        sample_rate: int = SAMPLE_RATE,
        frame_samples: int = FRAME_SAMPLES,
        channels: int = CHANNELS,
        gain: float = GAIN,
    ) -> None:
        self.device_index = device_index
        self.sample_rate = sample_rate
        self.frame_samples = frame_samples
        self.channels = channels
        self.gain = max(0.1, float(gain))
        self._audio_queue: queue.Queue[np.ndarray] = queue.Queue(maxsize=50)
        self._stream: sd.InputStream | None = None
        self._running = False
        self.last_rms: float = 0.0

    def _audio_callback(
        self,
        indata: np.ndarray,
        frames: int,
        time_info: dict,
        status: sd.CallbackFlags,
    ) -> None:
        if status:
            logger.warning("Audio stream warning: %s", status)
        if not self._running:
            return

        # Downmix multi-channel to mono
        if indata.ndim > 1 and indata.shape[1] > 1:
            pcm_float = np.mean(indata, axis=1).astype(np.float32)
        else:
            pcm_float = indata.flatten().astype(np.float32)

        # Apply digital gain if configured
        if self.gain != 1.0:
            pcm_float = pcm_float * self.gain

        pcm_int16 = np.clip(pcm_float, -32768.0, 32767.0).astype(np.int16)
        self.last_rms = float(np.sqrt(np.mean(pcm_int16.astype(np.float32) ** 2))) if pcm_int16.size else 0.0

        try:
            self._audio_queue.put_nowait(pcm_int16)
        except queue.Full:
            try:
                self._audio_queue.get_nowait()
            except queue.Empty:
                pass
            self._audio_queue.put_nowait(pcm_int16)

    def start(self) -> None:
        """Start microphone capture."""
        if self._running:
            return

        try:
            channels_to_open = self.channels
            if self.device_index is not None:
                dev_info = sd.query_devices(self.device_index, "input")
                channels_to_open = min(channels_to_open, dev_info.get("max_input_channels", 1))

            self._stream = sd.InputStream(
                samplerate=self.sample_rate,
                blocksize=self.frame_samples,
                device=self.device_index,
                channels=channels_to_open,
                dtype=np.int16,
                callback=self._audio_callback,
            )
            self._stream.start()
            self._running = True
            logger.info(
                "Microphone stream started (Device: %s, %d Hz, %d samples/block, Gain: %.1fx)",
                self.device_index if self.device_index is not None else "Default",
                self.sample_rate,
                self.frame_samples,
                self.gain,
            )
        except Exception as e:
            self._running = False
            self._stream = None
            raise RuntimeError(f"Failed to open microphone: {e}") from e

    def read_chunk(self, timeout: float = 0.5) -> np.ndarray | None:
        """Read a single audio chunk from the queue."""
        if not self._running:
            return None
        try:
            return self._audio_queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def chunks(self) -> Generator[np.ndarray, None, None]:
        """Generator yielding audio chunks continuously."""
        while self._running:
            chunk = self.read_chunk(timeout=0.2)
            if chunk is not None:
                yield chunk

    def stop(self) -> None:
        """Stop and close the stream."""
        self._running = False
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception as e:
                logger.debug("Error while stopping stream: %s", e)
            finally:
                self._stream = None

        while not self._audio_queue.empty():
            try:
                self._audio_queue.get_nowait()
            except queue.Empty:
                break
        logger.info("Microphone stream stopped")

    @property
    def is_running(self) -> bool:
        return self._running

    def __enter__(self) -> MicrophoneStream:
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.stop()
