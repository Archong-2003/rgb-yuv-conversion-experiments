#!/usr/bin/env python3
"""Compare RGB888/YUV420/YUV422 conversion paths with controlled upsampling."""

from __future__ import annotations

import argparse
import csv
import math
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


INTERPOLATIONS = {
    "bilinear": cv2.INTER_LINEAR,
    "bicubic": cv2.INTER_CUBIC,
}


@dataclass(frozen=True)
class Yuv420:
    y: np.ndarray
    u: np.ndarray
    v: np.ndarray


@dataclass(frozen=True)
class Yuv422:
    y: np.ndarray
    u: np.ndarray
    v: np.ndarray


@dataclass(frozen=True)
class Experiment:
    name: str
    label: str


EXPERIMENTS = {
    "rgb_yuv420_rgb": Experiment(
        name="rgb_yuv420_rgb",
        label="RGB888 -> YUV420 -> RGB888",
    ),
    "rgb_yuv422_rgb_yuv422_rgb": Experiment(
        name="rgb_yuv422_rgb_yuv422_rgb",
        label="RGB888 -> YUV422 -> RGB888 -> YUV422 -> RGB888",
    ),
    "rgb_yuv420_yuv422_rgb": Experiment(
        name="rgb_yuv420_yuv422_rgb",
        label="RGB888 -> YUV420 -> YUV422 -> RGB888",
    ),
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Compare three RGB888/YUV conversion paths using bilinear or bicubic "
            "chroma upsampling."
        )
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("inputs/round_0_rgb888.png"),
        help="Input RGB888 image. Defaults to inputs/round_0_rgb888.png.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("outputs"),
        help="Directory that will contain one subdirectory per experiment.",
    )
    parser.add_argument(
        "--method",
        choices=("all", *EXPERIMENTS.keys()),
        default="all",
        help="Conversion path to run. Defaults to all paths.",
    )
    parser.add_argument(
        "--interpolation",
        choices=("all", *INTERPOLATIONS.keys()),
        default="all",
        help="Chroma upsampling interpolation. Defaults to both bilinear and bicubic.",
    )
    return parser.parse_args()


def selected_methods(name: str) -> list[Experiment]:
    if name == "all":
        return list(EXPERIMENTS.values())
    return [EXPERIMENTS[name]]


def selected_interpolations(name: str) -> list[str]:
    if name == "all":
        return list(INTERPOLATIONS.keys())
    return [name]


def ensure_even_dimensions(rgb: np.ndarray) -> np.ndarray:
    height, width = rgb.shape[:2]
    cropped_height = height - height % 2
    cropped_width = width - width % 2
    if cropped_height != height or cropped_width != width:
        rgb = rgb[:cropped_height, :cropped_width]
        print(f"Input cropped to even dimensions: {cropped_width}x{cropped_height}")
    return np.ascontiguousarray(rgb)


def load_rgb(path: Path) -> np.ndarray:
    bgr = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError(f"Cannot read input image: {path}")
    return ensure_even_dimensions(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))


def save_rgb(path: Path, rgb: np.ndarray) -> None:
    if not cv2.imwrite(str(path), cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)):
        raise OSError(f"Failed to write {path}")


def rgb_to_yuv444(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    yuv = cv2.cvtColor(rgb, cv2.COLOR_RGB2YUV)
    return yuv[..., 0], yuv[..., 1], yuv[..., 2]


def yuv444_to_rgb(y: np.ndarray, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    yuv = cv2.merge((y, u, v))
    return cv2.cvtColor(yuv, cv2.COLOR_YUV2RGB)


def resize_plane(
    plane: np.ndarray,
    width: int,
    height: int,
    interpolation: int,
) -> np.ndarray:
    resized = cv2.resize(plane, (width, height), interpolation=interpolation)
    return np.clip(np.rint(resized), 0, 255).astype(np.uint8)


def rgb_to_yuv420(rgb: np.ndarray) -> Yuv420:
    y, u, v = rgb_to_yuv444(rgb)
    height, width = y.shape
    return Yuv420(
        y=y,
        u=resize_plane(u, width // 2, height // 2, cv2.INTER_AREA),
        v=resize_plane(v, width // 2, height // 2, cv2.INTER_AREA),
    )


def rgb_to_yuv422(rgb: np.ndarray) -> Yuv422:
    y, u, v = rgb_to_yuv444(rgb)
    height, width = y.shape
    return Yuv422(
        y=y,
        u=resize_plane(u, width // 2, height, cv2.INTER_AREA),
        v=resize_plane(v, width // 2, height, cv2.INTER_AREA),
    )


def yuv420_to_rgb(yuv: Yuv420, upsample: int) -> np.ndarray:
    height, width = yuv.y.shape
    u = resize_plane(yuv.u, width, height, upsample)
    v = resize_plane(yuv.v, width, height, upsample)
    return yuv444_to_rgb(yuv.y, u, v)


def yuv422_to_rgb(yuv: Yuv422, upsample: int) -> np.ndarray:
    height, width = yuv.y.shape
    u = resize_plane(yuv.u, width, height, upsample)
    v = resize_plane(yuv.v, width, height, upsample)
    return yuv444_to_rgb(yuv.y, u, v)


def yuv420_to_yuv422(yuv: Yuv420, upsample: int) -> Yuv422:
    height, width = yuv.y.shape
    return Yuv422(
        y=yuv.y,
        u=resize_plane(yuv.u, width // 2, height, upsample),
        v=resize_plane(yuv.v, width // 2, height, upsample),
    )


def write_yuv420(path: Path, yuv: Yuv420) -> None:
    path.write_bytes(b"".join((yuv.y.tobytes(), yuv.u.tobytes(), yuv.v.tobytes())))


def write_yuv422(path: Path, yuv: Yuv422) -> None:
    path.write_bytes(b"".join((yuv.y.tobytes(), yuv.u.tobytes(), yuv.v.tobytes())))


def psnr(reference: np.ndarray, candidate: np.ndarray) -> float:
    mse = np.mean((reference.astype(np.float32) - candidate.astype(np.float32)) ** 2)
    return math.inf if mse == 0 else 10.0 * math.log10((255.0**2) / mse)


def make_metrics(
    reference: np.ndarray,
    candidate: np.ndarray,
    method: Experiment,
    interpolation: str,
    stage: str,
) -> dict[str, object]:
    abs_delta = np.abs(candidate.astype(np.int16) - reference.astype(np.int16))
    return {
        "method": method.name,
        "path": method.label,
        "stage": stage,
        "interpolation": interpolation,
        "mae": float(abs_delta.mean()),
        "psnr_db": psnr(reference, candidate),
    }


def run_experiment(
    source: np.ndarray,
    method: Experiment,
    interpolation_name: str,
    output_root: Path,
) -> list[dict[str, object]]:
    upsample = INTERPOLATIONS[interpolation_name]
    output_dir = output_root / f"{method.name}_{interpolation_name}"
    output_dir.mkdir(parents=True, exist_ok=True)
    save_rgb(output_dir / "round_0_rgb888.png", source)
    rows: list[dict[str, object]] = []

    if method.name == "rgb_yuv420_rgb":
        yuv420 = rgb_to_yuv420(source)
        write_yuv420(output_dir / "step_1_yuv420_planar.yuv", yuv420)
        result = yuv420_to_rgb(yuv420, upsample)
        rows.append(make_metrics(source, result, method, interpolation_name, "final_rgb888"))

    elif method.name == "rgb_yuv422_rgb_yuv422_rgb":
        yuv422 = rgb_to_yuv422(source)
        write_yuv422(output_dir / "step_1_yuv422_planar.yuv", yuv422)
        rgb_after_yuv422 = yuv422_to_rgb(yuv422, upsample)
        save_rgb(output_dir / "step_2_rgb888_after_yuv422.png", rgb_after_yuv422)
        rows.append(
            make_metrics(
                source,
                rgb_after_yuv422,
                method,
                interpolation_name,
                "after_first_yuv422_to_rgb",
            )
        )
        yuv422 = rgb_to_yuv422(rgb_after_yuv422)
        write_yuv422(output_dir / "step_3_yuv422_planar.yuv", yuv422)
        result = yuv422_to_rgb(yuv422, upsample)
        rows.append(
            make_metrics(
                source,
                result,
                method,
                interpolation_name,
                "after_second_yuv422_to_rgb",
            )
        )

    elif method.name == "rgb_yuv420_yuv422_rgb":
        yuv420 = rgb_to_yuv420(source)
        write_yuv420(output_dir / "step_1_yuv420_planar.yuv", yuv420)
        yuv422 = yuv420_to_yuv422(yuv420, upsample)
        write_yuv422(output_dir / "step_2_yuv422_planar.yuv", yuv422)
        result = yuv422_to_rgb(yuv422, upsample)
        rows.append(make_metrics(source, result, method, interpolation_name, "final_rgb888"))

    else:
        raise ValueError(f"Unsupported method: {method.name}")

    save_rgb(output_dir / "final_rgb888.png", result)
    with (output_dir / "metrics.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main() -> None:
    args = parse_args()
    source = load_rgb(args.input)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, object]] = []
    for method in selected_methods(args.method):
        for interpolation in selected_interpolations(args.interpolation):
            experiment_rows = run_experiment(source, method, interpolation, args.output_dir)
            rows.extend(experiment_rows)
            for row in experiment_rows:
                print(
                    f"{method.name}/{interpolation}/{row['stage']}: "
                    f"MAE={row['mae']:.6f}, PSNR={row['psnr_db']:.6f} dB"
                )

    summary_path = args.output_dir / "conversion_metrics.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Input image: {args.input.resolve()}")
    print(f"Results written to: {args.output_dir.resolve()}")
    print(f"Summary metrics: {summary_path.resolve()}")


if __name__ == "__main__":
    main()
