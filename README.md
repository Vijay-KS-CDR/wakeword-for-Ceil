# Okay Ceil Wake-Word Detector

A responsive, production-grade custom wake-word detection application configured for the phrase **"Okay Ceil"**.

---

## 📋 Table of Contents
1. [Project Overview](#project-overview)
2. [Project Structure](#project-structure)
3. [Quick Start](#quick-start)
4. [Live Visual Meter & CLI Options](#live-visual-meter--cli-options)
5. [Audio Diagnostics & Calibration](#audio-diagnostics--calibration)
6. [Configuration & Tuning](#configuration--tuning)
7. [Extending the Callback](#extending-the-callback)
8. [Troubleshooting](#troubleshooting)

---

## 🎯 Project Overview

- **Wake Word Phrase**: `"Okay Ceil"`
- **Engine**: OpenWakeWord ONNX Runtime backend
- **Model**: `models/okay_ceil.onnx` (9-frame Temporal CNN head)
- **Audio Specification**: 16,000 Hz, 1-channel Mono, 16-bit PCM, 20ms frames (320 samples / 640 bytes).
- **Features**: Live terminal VU & confidence meter, software gain multiplier, audio device switcher, and interactive diagnostics.

---

## 📁 Project Structure

```
wakeword/
│
├── venv/                       # Local Python virtual environment
│
├── models/
│   └── okay_ceil.onnx          # Trained ONNX model file
│
├── src/
│   ├── __init__.py
│   ├── main.py                 # Main entry point & continuous listening loop
│   ├── detector.py             # WakeDetector wrapper & callback dispatcher
│   ├── audio.py                # 16kHz 16-bit mono microphone capture & gain handler
│   ├── diagnose.py             # Real-time microphone VU & score calibration tool
│   └── config.py               # Central settings & tuning parameters
│
├── requirements.txt            # Project dependencies
├── setup.bat                   # 1-click Windows environment installer
├── run.bat                     # 1-click execution script (supports CLI args)
├── diagnose.bat                # 1-click interactive audio diagnostic tool
└── README.md                   # Complete documentation
```

---

## 🚀 Quick Start

### 1. Run Setup (if not already done)
```powershell
.\setup.bat
```

### 2. Start Detection
```powershell
.\run.bat
```
Or directly using Python in the activated virtual environment:
```powershell
.\venv\Scripts\Activate.ps1
python src/main.py
```

### 3. Speak the Wake Word
Speak into your microphone:
> *"Okay Ceil"*

The live terminal status bar will show your volume and score, flashing a detection notification upon trigger:
```
[● Listening ] Vol: [████░░░░░░░░] ( 240) | Score: [=====-------] 0.52 (Peak: 0.58)
[23:15:02] 🎉 WAKE WORD DETECTED: 'Okay Ceil' (Score: 0.58, Volume RMS: 240)
```

---

## 🎛️ Live Visual Meter & CLI Options

You can pass arguments directly to `run.bat` or `python src/main.py`:

```powershell
# List all available microphone input devices
.\run.bat --list-devices

# Run with custom sensitivity threshold (e.g. 0.40 for higher sensitivity)
.\run.bat --threshold 0.40

# Boost quiet microphones with 1.5x or 2.0x digital gain
.\run.bat --gain 1.5

# Select a specific microphone by index (e.g. index 5)
.\run.bat --device 5

# Disable terminal VU meter
.\run.bat --no-meter
```

### All CLI Options:
| Flag | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--threshold` | `-t` | `0.45` | Detection probability threshold (0.30 - 0.70) |
| `--gain` | `-g` | `1.0` | Software microphone gain multiplier (e.g. `1.5` or `2.0`) |
| `--rms-floor` | `-r` | `10.0` | Minimum speech energy floor (prevents digital noise) |
| `--device` | `-d` | `None` | Audio input device index |
| `--confirm-count` | `-c` | `1` | Number of consecutive positive windows |
| `--cooldown` | | `1.5` | Cooldown seconds after detection |
| `--list-devices` | `-l` | | List all audio devices and exit |
| `--diagnose` | | | Run live microphone diagnostic tool |
| `--no-meter` | | `False` | Disable live terminal status bar |

---

## 🔍 Audio Diagnostics & Calibration

If you want to test whether your microphone volume is adequate or calibrate your threshold:

```powershell
.\diagnose.bat
```
Or:
```powershell
python src/main.py --diagnose
```

This displays live volume levels, speech hints (`[Quiet]`, `[Good Speech]`, `[Loud Audio]`), and model confidence scores in real time. Upon exit (`Ctrl+C`), it provides personalized tuning recommendations.

---

## ⚙️ Configuration & Tuning

All default parameters can be tuned in [`src/config.py`](file:///d:/wakeword/src/config.py):

| Parameter | Default | Description |
| :--- | :--- | :--- |
| `THRESHOLD` | `0.45` | Probability threshold. Lower (e.g. `0.35 - 0.40`) for higher sensitivity; higher (e.g. `0.55 - 0.65`) to prevent false triggers. |
| `RMS_FLOOR` | `10.0` | Speech energy floor. Set to `10.0` so normal and soft speech is never discarded. |
| `GAIN` | `1.0` | Software audio gain multiplier. Increase to `1.5` - `2.0` if microphone is quiet. |
| `CONFIRM_COUNT` | `1` | Multi-window confirmation count (`1` for instant trigger). |
| `COOLDOWN_S` | `1.5` | Minimum seconds after detection before next trigger. |
| `SHOW_LIVE_METER` | `True` | Show live terminal VU meter. |

---

## 🧩 Extending the Callback

When `"Okay Ceil"` is detected, `on_wake_word_detected` in [`src/detector.py`](file:///d:/wakeword/src/detector.py) is called:

```python
def on_wake_word_detected(score: float = 0.0, rms: float = 0.0) -> None:
    timestamp = time.strftime("%H:%M:%S")
    print(f"\n[{timestamp}] 🎉 WAKE WORD DETECTED: 'Okay Ceil' (Score: {score:.2f}, Volume RMS: {int(rms)})\n")
    
    # Example integrations:
    # 1. Trigger Speech-to-Text / Voice Command:
    #    start_recording_user_prompt()
    # 2. Query LLM / AI Assistant:
    #    assistant.listen_and_respond()
    # 3. Home Assistant Webhook:
    #    requests.post("http://homeassistant.local:8123/api/webhook/wake")
```
