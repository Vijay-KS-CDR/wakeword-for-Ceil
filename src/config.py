"""
Optimized configuration settings for Okay Ceil Wake Detector.
"""

from pathlib import Path

# Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = PROJECT_ROOT / "models"
MODEL_PATH = MODELS_DIR / "okay_ceil.onnx"

# Audio Capture Specifications (16kHz mono int16)
SAMPLE_RATE = 16_000        # 16 kHz sample rate
CHANNELS = 1                # Mono audio
SAMPLE_WIDTH_BYTES = 2      # 16-bit PCM (int16)
FRAME_SAMPLES = 1280        # 1280 samples per step (80ms at 16kHz)
FRAME_BYTES = FRAME_SAMPLES * SAMPLE_WIDTH_BYTES

# Detection Tuning
# 1. THRESHOLD: Probability threshold for Okay Ceil detection.
# Model Output Profiles:
#   - Silence / Ambient noise: ~0.40 - 0.45
#   - General random speech / other words: ~0.50 - 0.52
#   - 'Okay Ceil' wake phrase (varied intonations): ~0.55 - 0.58
# Setting THRESHOLD = 0.54 captures every 'Okay Ceil' without false triggering on general speech.
THRESHOLD = 0.54

# 2. MIN_SPEECH_RMS: Minimum recent acoustic energy required in sliding window.
MIN_SPEECH_RMS = 100.0

# 3. COOLDOWN_S: Debounce seconds after detection to prevent double-firing.
COOLDOWN_S = 1.5

# 4. GAIN: Software audio gain multiplier.
GAIN = 1.0

# 5. SHOW_LIVE_METER: Display live VU & confidence meter in the terminal.
SHOW_LIVE_METER = True

# Audio Device Settings (None = system default microphone)
AUDIO_DEVICE_INDEX = None

# Verbose debug logging
DEBUG = False
