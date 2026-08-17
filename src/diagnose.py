"""
Interactive diagnostic and calibration tool for Okay Ceil.
Measures real-time microphone levels, background noise, live scores, and provides tuning suggestions.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path
import numpy as np

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import src.config as cfg
from src.audio import MicrophoneStream, list_audio_devices
from src.detector import OkayCeilDetector


def main() -> None:
    print("\n==================================================")
    print("      OKAY CEIL - LIVE AUDIO DIAGNOSTICS          ")
    print("==================================================")
    print(f" Model File:           {cfg.MODEL_PATH.name}")
    print(f" Sensitivity Threshold:{cfg.THRESHOLD:.2f}")
    print(f" Current Gain:         {cfg.GAIN:.1f}x")
    print(f" Microphone Index:     {'Default' if cfg.AUDIO_DEVICE_INDEX is None else cfg.AUDIO_DEVICE_INDEX}")
    print("--------------------------------------------------")
    print(" 1. Speak normally into your mic to test volume.")
    print(" 2. Say 'Okay Ceil' to observe confidence scores.")
    print(" 3. Press Ctrl+C when finished.")
    print("==================================================\n")

    if not cfg.MODEL_PATH.is_file():
        print(f"[ERROR] Model file not found at: {cfg.MODEL_PATH}\n", file=sys.stderr)
        sys.exit(1)

    peak_score = 0.0
    peak_rms = 0.0
    detected_count = 0
    last_print = 0.0

    def diag_callback(score: float = 0.0, rms: float = 0.0) -> None:
        nonlocal detected_count
        detected_count += 1
        print(f"\n\n🔥 [TRIGGERED #{detected_count}] Detected 'Okay Ceil'! (Score: {score:.2f}, Speech Volume RMS: {int(rms)})\n")

    detector = OkayCeilDetector(
        model_path=cfg.MODEL_PATH,
        threshold=cfg.THRESHOLD,
        min_speech_rms=cfg.MIN_SPEECH_RMS,
        cooldown_s=cfg.COOLDOWN_S,
        callback=diag_callback,
    )

    mic_stream = MicrophoneStream(
        device_index=cfg.AUDIO_DEVICE_INDEX,
        sample_rate=cfg.SAMPLE_RATE,
        frame_samples=cfg.FRAME_SAMPLES,
        gain=cfg.GAIN,
    )

    try:
        mic_stream.start()
        print("Microphone active! Watching levels...\n")

        for chunk in mic_stream.chunks():
            detector.process_chunk(chunk)
            rms = detector.last_rms
            score = detector.last_score

            if rms > peak_rms:
                peak_rms = rms
            if score > peak_score:
                peak_score = score

            now = time.time()
            if now - last_print >= 0.05:
                last_print = now

                # 15-char Volume Bar
                v_len = min(15, int(rms / 100))
                v_bar = "█" * v_len + "░" * (15 - v_len)

                # 15-char Score Bar
                s_len = min(15, int(score * 15))
                s_bar = "=" * s_len + "-" * (15 - s_len)

                hint = ""
                if rms < 15:
                    hint = "[Quiet/Silent]"
                elif rms < 80:
                    hint = "[Low Speech]"
                elif rms < 400:
                    hint = "[Good Speech]"
                else:
                    hint = "[Loud Audio]"

                sys.stdout.write(
                    f"\rVol: [{v_bar}] ({int(rms):4d} RMS) {hint:14s} | Score: [{s_bar}] {score:0.2f} (Peak: {peak_score:0.2f})"
                )
                sys.stdout.flush()

    except KeyboardInterrupt:
        print("\n\n--------------------------------------------------")
        print("                 DIAGNOSTIC SUMMARY               ")
        print("--------------------------------------------------")
        print(f" Peak Audio Volume:    {int(peak_rms)} RMS")
        print(f" Peak Detection Score: {peak_score:.3f}")
        print(f" Total Detections:     {detected_count}")
        print("--------------------------------------------------")

        if peak_rms < 30:
            print("💡 TIP: Microphone input was very low.")
            print("   - Check Windows microphone volume settings, or")
            print("   - Run with: run.bat --gain 2.0")
        elif detected_count > 0:
            print("✅ Audio input and wake word detection are working great!")
        elif peak_score > 0 and peak_score < cfg.THRESHOLD:
            suggested = max(0.35, round(peak_score - 0.05, 2))
            print(f"💡 TIP: Your highest score was {peak_score:.2f} (below threshold {cfg.THRESHOLD}).")
            print(f"   - Try running with: run.bat --threshold {suggested}")
        print("==================================================\n")

    finally:
        mic_stream.stop()
        detector.close()


if __name__ == "__main__":
    main()
