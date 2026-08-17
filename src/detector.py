"""
Wake-word detection engine wrapper using OpenWakeWord with temporal RMS gating.
"""

from __future__ import annotations

import collections
import logging
import time
from pathlib import Path
from collections.abc import Callable
import numpy as np

import openwakeword

from src.config import (
    MODEL_PATH,
    THRESHOLD,
    MIN_SPEECH_RMS,
    COOLDOWN_S,
)

logger = logging.getLogger(__name__)


def on_wake_word_detected(score: float = 0.0, rms: float = 0.0) -> None:
    """Default callback triggered when 'Okay Ceil' is detected."""
    timestamp = time.strftime("%H:%M:%S")
    print(f"\n[{timestamp}] 🎉 WAKE WORD DETECTED: 'Okay Ceil' (Score: {score:.2f}, Speech Volume RMS: {int(rms)})\n")


class OkayCeilDetector:
    """
    OpenWakeWord engine for 'Okay Ceil' with sliding-window speech energy validation.
    """

    def __init__(
        self,
        model_path: str | Path = MODEL_PATH,
        threshold: float = THRESHOLD,
        min_speech_rms: float = MIN_SPEECH_RMS,
        cooldown_s: float = COOLDOWN_S,
        callback: Callable[..., None] = on_wake_word_detected,
    ) -> None:
        self.model_path = Path(model_path)
        self.threshold = float(threshold)
        self.min_speech_rms = float(min_speech_rms)
        self.cooldown_s = float(cooldown_s)
        self.callback = callback
        
        self._model: openwakeword.Model | None = None
        self._model_key: str = "okay_ceil"
        self._last_detection = 0.0
        self._recent_rms_history: collections.deque[float] = collections.deque(maxlen=15) # ~1.2s history
        
        self.last_score: float = 0.0
        self.last_rms: float = 0.0
        self.peak_score: float = 0.0
        self.total_detections: int = 0

        self._validate_model_file()
        self._init_detector()

    def _validate_model_file(self) -> None:
        if not self.model_path.is_file():
            raise FileNotFoundError(
                f"\nERROR: Wake-word model not found at: {self.model_path}\n"
                f"Please place your trained ONNX model at models/okay_ceil.onnx"
            )

    def _init_detector(self) -> None:
        try:
            logger.info("Loading OpenWakeWord model: %s", self.model_path.name)
            self._model = openwakeword.Model(
                wakeword_models=[str(self.model_path)],
                inference_framework="onnx",
            )
            # Retrieve model key name
            keys = list(self._model.models.keys())
            if keys:
                self._model_key = keys[0]
            logger.info("WakeDetector loaded successfully (model_key=%s, threshold=%.2f)", self._model_key, self.threshold)
        except Exception as e:
            raise RuntimeError(f"Failed to initialize OpenWakeWord engine: {e}") from e

    def process_chunk(self, chunk: np.ndarray | bytes) -> bool:
        """
        Process an audio chunk (1280 samples int16, 80ms) and evaluate detection.
        """
        if self._model is None:
            raise RuntimeError("Detector is closed or not initialized.")

        if isinstance(chunk, bytes):
            pcm = np.frombuffer(chunk, dtype=np.int16)
        else:
            pcm = np.asarray(chunk, dtype=np.int16)

        # Calculate current chunk RMS and record in sliding window
        rms = float(np.sqrt(np.mean(pcm.astype(np.float32) ** 2))) if pcm.size else 0.0
        self.last_rms = rms
        self._recent_rms_history.append(rms)

        # Run OpenWakeWord inference
        preds = self._model.predict(pcm)
        score = float(preds.get(self._model_key, 0.0))
        self.last_score = score

        if score > self.peak_score:
            self.peak_score = score

        # Check sliding energy: was there genuine human speech within the last ~1.2s?
        max_recent_rms = max(self._recent_rms_history) if self._recent_rms_history else rms
        now = time.time()

        detected = False
        if score >= self.threshold and max_recent_rms >= self.min_speech_rms:
            if now - self._last_detection >= self.cooldown_s:
                self._last_detection = now
                detected = True
                self.total_detections += 1
                try:
                    self.callback(score=score, rms=max_recent_rms)
                except TypeError:
                    try:
                        self.callback(score, max_recent_rms)
                    except TypeError:
                        self.callback()

        return detected

    def reset_cooldown(self) -> None:
        self._last_detection = 0.0

    def close(self) -> None:
        self._model = None
        logger.info("WakeDetector shut down cleanly.")

    def __enter__(self) -> OkayCeilDetector:
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
