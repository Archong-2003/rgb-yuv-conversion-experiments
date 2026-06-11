#!/usr/bin/env python3
"""Measure artifacts caused by repeated RGB888 <-> subsampled YUV conversion."""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

import cv2
import numpy as np


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run repeated RGB888 <-> YUV420/YUV422 conversions."
    )
    parser.add_argument(
        "--input",
        type=Path,
        help="Optional input image. When omitted, a high-frequency RGB test chart is generated.",
    )
    parser.add_argument("--rounds", type=int, default=4, choices=range(1, 11))
    parser.add_argument(
        "--format",
        choices=("i420", "yuy2"),
        default="i420",
        help="Intermediate format: planar YUV420 I420 or packed YUV422 YUY2.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Output directory. Defaults to outputs/<format>_roundtrip.",
    )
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
        raise ValueError("The generated comparison chart requires even dimensions")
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
        "RGB888 / YUV: 1px COLOR EDGES  AaBb 0123456789",
        "RED cyan GREEN magenta BLUE yellow WHITE fine text",
        "Chroma test: R|G|B|C|M|Y  RGB -> YUV -> RGB",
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


def load_rgb(path: Path, pixel_format: str) -> np.ndarray:
    bgr = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError(f"Cannot read input image: {path}")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    height, width = rgb.shape[:2]
    cropped_width = width - width % 2
    cropped_height = height - height % 2 if pixel_format == "i420" else height
    if cropped_width != width or cropped_height != height:
        rgb = rgb[:cropped_height, :cropped_width]
        print(f"Input cropped to even dimensions: {rgb.shape[1]}x{rgb.shape[0]}")
    return rgb


def save_rgb(path: Path, rgb: np.ndarray) -> None:
    # PNG is lossless. Decoding this file yields exactly 8 bits per RGB channel.
    if not cv2.imwrite(str(path), cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)):
        raise OSError(f"Failed to write {path}")


def roundtrip_yuv(
    rgb: np.ndarray, pixel_format: str
) -> tuple[np.ndarray, np.ndarray]:
    if pixel_format == "i420":
        yuv = cv2.cvtColor(rgb, cv2.COLOR_RGB2YUV_I420)
        restored = cv2.cvtColor(yuv, cv2.COLOR_YUV2RGB_I420)
        return yuv, restored

    encode_code = getattr(cv2, "COLOR_RGB2YUV_YUY2", None)
    decode_code = getattr(cv2, "COLOR_YUV2RGB_YUY2", None)
    if encode_code is None or decode_code is None:
        raise RuntimeError(
            "This OpenCV build does not support RGB <-> YUY2 conversion. "
            "Upgrade OpenCV from conda-forge."
        )
    yuv = cv2.cvtColor(rgb, encode_code)
    restored = cv2.cvtColor(yuv, decode_code)
    return yuv, restored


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
    output_dir = args.output_dir or Path(f"outputs/{args.format}_roundtrip")
    output_dir.mkdir(parents=True, exist_ok=True)

    source = (
        load_rgb(args.input, args.format)
        if args.input
        else generate_chart(args.width, args.height)
    )
    save_rgb(output_dir / "round_0_rgb888.png", source)

    current = source.copy()
    rows: list[dict[str, object]] = []
    for round_index in range(1, args.rounds + 1):
        yuv, current = roundtrip_yuv(current, args.format)
        (output_dir / f"round_{round_index}_{args.format}.yuv").write_bytes(
            yuv.tobytes()
        )
        save_rgb(output_dir / f"round_{round_index}_rgb888.png", current)
        row = metrics(source, current, round_index)
        rows.append(row)
        print(
            f"round {round_index}: PSNR={row['psnr_db']:.3f} dB, "
            f"MAE={row['mean_abs_error']:.3f}, max={row['max_abs_error']}, "
            f"changed={row['changed_pixels_pct']:.2f}%"
        )

    signed, heatmap = make_diagnostics(source, current)
    save_rgb(output_dir / "final_signed_diff_x4.png", signed)
    save_rgb(output_dir / "final_error_heatmap_x4.png", heatmap)

    with (output_dir / "metrics.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Pixel format: {args.format}")
    print(f"Results written to: {output_dir.resolve()}")


if __name__ == "__main__":
    main()
