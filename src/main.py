"""
Main entry point for Okay Ceil Wake Word Detection.
Continuous listening loop with real-time VU audio feedback and CLI options.
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import src.config as cfg
from src.audio import MicrophoneStream, list_audio_devices
from src.detector import OkayCeilDetector, on_wake_word_detected

logger = logging.getLogger(__name__)


def setup_logging(debug: bool = False) -> None:
    level = logging.DEBUG if debug else logging.WARNING
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def print_banner(
    threshold: float,
    min_speech_rms: float,
    cooldown_s: float,
    device_index: int | None,
    gain: float,
    meter_enabled: bool,
) -> None:
    device_label = f"Device Index {device_index}" if device_index is not None else "Default Microphone"
    print("\n==================================================")
    print("           OKAY CEIL WAKE DETECTOR                ")
    print("==================================================")
    print(f" Model File:           {cfg.MODEL_PATH.name}")
    print(f" Detection Threshold:  {threshold:.2f}")
    print(f" Speech Energy Floor:  {min_speech_rms:.1f} RMS")
    print(f" Audio Gain:           {gain:.1f}x")
    print(f" Cooldown:             {cooldown_s:.1f}s")
    print(f" Input Microphone:     {device_label}")
    print(f" Live Feedback Meter:  {'Enabled' if meter_enabled else 'Disabled'}")
    print("--------------------------------------------------")
    print(" Say 'Okay Ceil' clearly to trigger detection.")
    print(" Press Ctrl+C at any time to exit.")
    print("==================================================\n")


def run_detector(
    threshold: float = cfg.THRESHOLD,
    min_speech_rms: float = cfg.MIN_SPEECH_RMS,
    cooldown_s: float = cfg.COOLDOWN_S,
    device_index: int | None = cfg.AUDIO_DEVICE_INDEX,
    gain: float = cfg.GAIN,
    show_meter: bool = cfg.SHOW_LIVE_METER,
) -> None:
    if not cfg.MODEL_PATH.is_file():
        print(
            f"\n[ERROR] Model file not found at: {cfg.MODEL_PATH}\n"
            f"Please ensure 'okay_ceil.onnx' is placed in the 'models' directory.\n",
            file=sys.stderr,
        )
        sys.exit(1)

    print_banner(threshold, min_speech_rms, cooldown_s, device_index, gain, show_meter)

    detector: OkayCeilDetector | None = None
    mic_stream: MicrophoneStream | None = None
    last_meter_update = 0.0

    try:
        detector = OkayCeilDetector(
            model_path=cfg.MODEL_PATH,
            threshold=threshold,
            min_speech_rms=min_speech_rms,
            cooldown_s=cooldown_s,
            callback=on_wake_word_detected,
        )

        mic_stream = MicrophoneStream(
            device_index=device_index,
            sample_rate=cfg.SAMPLE_RATE,
            frame_samples=cfg.FRAME_SAMPLES,
            gain=gain,
        )
        mic_stream.start()

        for chunk in mic_stream.chunks():
            detected = detector.process_chunk(chunk)

            # Update live meter (~20 fps)
            if show_meter:
                now = time.time()
                if now - last_meter_update >= 0.05:
                    last_meter_update = now
                    rms = detector.last_rms
                    score = detector.last_score
                    peak = detector.peak_score

                    # Volume bar (0 to 1500 RMS)
                    v_blocks = min(12, int(rms / 120))
                    v_bar = "█" * v_blocks + "░" * (12 - v_blocks)

                    # Score bar (0.0 to 1.0)
                    s_blocks = min(12, int(score * 12))
                    s_bar = "=" * s_blocks + "-" * (12 - s_blocks)

                    status = "✨ DETECTED!" if detected else "● Listening"
                    line = f"\r[{status:12s}] Vol: [{v_bar}] ({int(rms):4d}) | Score: [{s_bar}] {score:.2f} (Peak: {peak:.2f})"
                    sys.stdout.write(line)
                    sys.stdout.flush()

    except KeyboardInterrupt:
        print("\n\nShutting down Okay Ceil detector gracefully...")
    except Exception as e:
        print(f"\n[ERROR] {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        if mic_stream is not None:
            mic_stream.stop()
        if detector is not None:
            detector.close()
        print("Application terminated cleanly.")


def handle_list_devices() -> None:
    devices = list_audio_devices()
    print("\nAvailable Audio Input Devices:")
    print("----------------------------------------------------------------------")
    print(f"{'Index':<6} {'Name':<40} {'Channels':<10} {'Host API':<15}")
    print("----------------------------------------------------------------------")
    for d in devices:
        default_tag = " (Default)" if d["is_default"] else ""
        print(f"{d['index']:<6} {d['name'][:38] + default_tag:<40} {d['channels']:<10} {d['hostapi']:<15}")
    print("----------------------------------------------------------------------")
    print("To use a specific device, run with:  run.bat --device <index>\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Okay Ceil Wake Word Detection Engine")
    parser.add_argument("-t", "--threshold", type=float, default=cfg.THRESHOLD, help=f"Score threshold (default: {cfg.THRESHOLD})")
    parser.add_argument("-r", "--speech-rms", type=float, default=cfg.MIN_SPEECH_RMS, help=f"Minimum speech RMS energy floor (default: {cfg.MIN_SPEECH_RMS})")
    parser.add_argument("-d", "--device", type=int, default=cfg.AUDIO_DEVICE_INDEX, help="Audio input device index")
    parser.add_argument("-g", "--gain", type=float, default=cfg.GAIN, help=f"Software microphone gain multiplier (default: {cfg.GAIN})")
    parser.add_argument("--cooldown", type=float, default=cfg.COOLDOWN_S, help=f"Cooldown seconds after trigger (default: {cfg.COOLDOWN_S})")
    parser.add_argument("--no-meter", action="store_true", help="Disable the live terminal audio & score meter")
    parser.add_argument("-l", "--list-devices", action="store_true", help="List all available audio input devices and exit")
    parser.add_argument("--diagnose", action="store_true", help="Run interactive audio diagnostic tool")
    parser.add_argument("--debug", action="store_true", help="Enable verbose debug logging")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    setup_logging(args.debug)

    if args.list_devices:
        handle_list_devices()
        return

    if args.diagnose:
        from src.diagnose import main as run_diagnose
        run_diagnose()
        return

    run_detector(
        threshold=args.threshold,
        min_speech_rms=args.speech_rms,
        cooldown_s=args.cooldown,
        device_index=args.device,
        gain=args.gain,
        show_meter=not args.no_meter,
    )


if __name__ == "__main__":
    main()
