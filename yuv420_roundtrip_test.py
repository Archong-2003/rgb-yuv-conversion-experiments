#!/usr/bin/env python3
"""Measure artifacts caused by repeated RGB888 <-> YUV420 (I420) conversion."""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

import cv2
import numpy as np


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run repeated RGB888 <-> YUV420 conversions and save diagnostics."
    )
    parser.add_argument(
        "--input",
        type=Path,
        help="Optional input image. When omitted, a high-frequency RGB test chart is generated.",
    )
    parser.add_argument("--rounds", type=int, default=4, choices=range(1, 11))
    parser.add_argument("--output-dir", type=Path, default=Path("outputs/yuv420_roundtrip"))
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    return parser.parse_args()


def put_text(
    image: np.ndarray,
    text: str,
    origin: tuple[int, int],
    color: tuple[int, int, int],
    scale: float,
    thickness: int = 1,
) -> None:
    # OpenCV writes the supplied tuple directly; the array itself remains RGB.
    cv2.putText(
        image,
        text,
        origin,
        cv2.FONT_HERSHEY_SIMPLEX,
        scale,
        color,
        thickness,
        cv2.LINE_AA,
    )


def generate_chart(width: int, height: int) -> np.ndarray:
    if width % 2 or height % 2:
        raise ValueError("YUV420 requires even image dimensions")
    if width < 640 or height < 480:
        raise ValueError("Generated chart requires at least 640x480")

    rgb = np.full((height, width, 3), 22, dtype=np.uint8)

    colors = [
        (255, 0, 0),
        (0, 255, 0),
        (0, 0, 255),
        (255, 255, 0),
        (255, 0, 255),
        (0, 255, 255),
        (255, 255, 255),
    ]

    # Saturated 1 px vertical and horizontal lines stress 4:2:0 chroma sampling.
    for x in range(0, width, 2):
        rgb[:, x, :] = colors[(x // 2) % 6]
    for y in range(0, height // 5, 2):
        rgb[y, :, :] = colors[(y // 2 + 2) % 6]

    y0 = height // 5
    block_h = height // 5
    cell = 2
    for y in range(y0, y0 + block_h):
        for x in range(width):
            index = ((x // cell) + (y // cell)) & 1
            rgb[y, x] = (255, 0, 255) if index else (0, 255, 0)

    text_top = y0 + block_h
    rgb[text_top:, :, :] = 12
    samples = [
        "RGB888 / YUV420: 1px COLOR EDGES  AaBb 0123456789",
        "RED cyan GREEN magenta BLUE yellow WHITE fine text",
        "Chroma test: R|G|B|C|M|Y  4:4:4 -> 4:2:0 -> 4:4:4",
        "Small saturated glyphs expose color bleed and edge blur.",
    ]
    scales = [0.38, 0.45, 0.55, 0.70]
    y = text_top + 28
    row = 0
    while y < height - 90:
        color = colors[row % len(colors)]
        put_text(rgb, samples[row % len(samples)], (12, y), color, scales[row % 4], 1)
        y += 24 + (row % 4) * 5
        row += 1

    # Add tiny alternating colored glyphs in the right half.
    alphabet = "RGB-CMY 0123456789 AaEeMmWw"
    x_start = width // 2
    for row, y in enumerate(range(text_top + 12, height - 80, 14)):
        for col, char in enumerate(alphabet):
            put_text(
                rgb,
                char,
                (x_start + col * 11, y),
                colors[(row + col) % 6],
                0.30,
                1,
            )

    # Neutral and saturated patches make channel overflow/clipping easy to count.
    patch_y = height - 72
    patch_w = width // 16
    patch_colors = [
        (0, 0, 0),
        (16, 16, 16),
        (235, 235, 235),
        (255, 255, 255),
        *colors[:6],
    ]
    for i, color in enumerate(patch_colors):
        x0 = i * patch_w
        rgb[patch_y:, x0 : x0 + patch_w] = color

    return np.ascontiguousarray(rgb)


def load_rgb(path: Path) -> np.ndarray:
    bgr = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError(f"Cannot read input image: {path}")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    height, width = rgb.shape[:2]
    if width % 2 or height % 2:
        rgb = rgb[: height - height % 2, : width - width % 2]
        print(f"Input cropped to even dimensions: {rgb.shape[1]}x{rgb.shape[0]}")
    return rgb


def save_rgb(path: Path, rgb: np.ndarray) -> None:
    # PNG is lossless. Decoding this file yields exactly 8 bits per RGB channel.
    if not cv2.imwrite(str(path), cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)):
        raise OSError(f"Failed to write {path}")


def roundtrip_i420(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    yuv420 = cv2.cvtColor(rgb, cv2.COLOR_RGB2YUV_I420)
    restored = cv2.cvtColor(yuv420, cv2.COLOR_YUV2RGB_I420)
    return yuv420, restored


def psnr(reference: np.ndarray, candidate: np.ndarray) -> float:
    mse = np.mean((reference.astype(np.float32) - candidate.astype(np.float32)) ** 2)
    return math.inf if mse == 0 else 10.0 * math.log10((255.0**2) / mse)


def metrics(reference: np.ndarray, candidate: np.ndarray, round_index: int) -> dict[str, object]:
    delta = candidate.astype(np.int16) - reference.astype(np.int16)
    abs_delta = np.abs(delta)
    return {
        "round": round_index,
        "psnr_db": psnr(reference, candidate),
        "mean_abs_error": float(abs_delta.mean()),
        "max_abs_error": int(abs_delta.max()),
        "changed_pixels_pct": float(np.any(delta != 0, axis=2).mean() * 100.0),
        "clipped_0_values": int(np.count_nonzero(candidate == 0)),
        "clipped_255_values": int(np.count_nonzero(candidate == 255)),
        "r_mean_signed_error": float(delta[..., 0].mean()),
        "g_mean_signed_error": float(delta[..., 1].mean()),
        "b_mean_signed_error": float(delta[..., 2].mean()),
    }


def make_diagnostics(reference: np.ndarray, result: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    delta = result.astype(np.int16) - reference.astype(np.int16)
    # Gray means no signed error; red/blue show positive/negative channel error.
    signed = np.clip(delta * 4 + 128, 0, 255).astype(np.uint8)
    magnitude = np.max(np.abs(delta), axis=2).astype(np.uint8)
    heatmap = cv2.applyColorMap(np.clip(magnitude * 4, 0, 255), cv2.COLORMAP_TURBO)
    heatmap = cv2.cvtColor(heatmap, cv2.COLOR_BGR2RGB)
    return signed, heatmap


def main() -> None:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    source = load_rgb(args.input) if args.input else generate_chart(args.width, args.height)
    save_rgb(args.output_dir / "round_0_rgb888.png", source)

    current = source.copy()
    rows: list[dict[str, object]] = []
    for round_index in range(1, args.rounds + 1):
        yuv420, current = roundtrip_i420(current)
        (args.output_dir / f"round_{round_index}_i420.yuv").write_bytes(yuv420.tobytes())
        save_rgb(args.output_dir / f"round_{round_index}_rgb888.png", current)
        row = metrics(source, current, round_index)
        rows.append(row)
        print(
            f"round {round_index}: PSNR={row['psnr_db']:.3f} dB, "
            f"MAE={row['mean_abs_error']:.3f}, max={row['max_abs_error']}, "
            f"changed={row['changed_pixels_pct']:.2f}%"
        )

    signed, heatmap = make_diagnostics(source, current)
    save_rgb(args.output_dir / "final_signed_diff_x4.png", signed)
    save_rgb(args.output_dir / "final_error_heatmap_x4.png", heatmap)

    with (args.output_dir / "metrics.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Results written to: {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
