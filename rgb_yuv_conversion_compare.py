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

BORDER_MODES = {
    "constant": cv2.BORDER_CONSTANT,
    "reflect": cv2.BORDER_REFLECT,
    "replicate": cv2.BORDER_REPLICATE,
    "wrap": cv2.BORDER_WRAP,
}

HOMOGRAPHY_OUTPUT_DIR = "04_homography_scaled_plane_compare"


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


@dataclass(frozen=True)
class HomographyConfig:
    enabled: bool
    angle_degrees: float
    border: str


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
    parser.add_argument(
        "--enable-homography",
        action="store_true",
        help=(
            "Apply a rotation homography to Y, U, and V planes before the configured "
            "upsampling stage."
        ),
    )
    parser.add_argument(
        "--homography-angle",
        type=float,
        default=10.0,
        help="Rotation angle in degrees for the homography. Defaults to 10.",
    )
    parser.add_argument(
        "--homography-border",
        choices=tuple(BORDER_MODES),
        default="replicate",
        help="Border mode used by cv2.warpPerspective. Defaults to replicate.",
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


def rotation_homography(width: int, height: int, angle_degrees: float) -> np.ndarray:
    center = ((width - 1) / 2.0, (height - 1) / 2.0)
    affine = cv2.getRotationMatrix2D(center, angle_degrees, 1.0)
    return np.vstack([affine, [0.0, 0.0, 1.0]]).astype(np.float32)


def homography_for_sampled_plane(
    full_width: int,
    full_height: int,
    plane_width: int,
    plane_height: int,
    angle_degrees: float,
) -> np.ndarray:
    full_matrix = rotation_homography(full_width, full_height, angle_degrees)
    scale_to_full = np.array(
        [
            [full_width / plane_width, 0.0, 0.0],
            [0.0, full_height / plane_height, 0.0],
            [0.0, 0.0, 1.0],
        ],
        dtype=np.float32,
    )
    return np.linalg.inv(scale_to_full) @ full_matrix @ scale_to_full


def apply_homography_plane(
    plane: np.ndarray,
    matrix: np.ndarray,
    border: str,
) -> np.ndarray:
    height, width = plane.shape
    transformed = cv2.warpPerspective(
        plane,
        matrix,
        (width, height),
        flags=cv2.INTER_LINEAR,
        borderMode=BORDER_MODES[border],
        borderValue=0,
    )
    return np.clip(np.rint(transformed), 0, 255).astype(np.uint8)


def apply_homography_rgb(rgb: np.ndarray, config: HomographyConfig, inverse: bool = False) -> np.ndarray:
    height, width = rgb.shape[:2]
    angle = -config.angle_degrees if inverse else config.angle_degrees
    matrix = rotation_homography(width, height, angle)
    transformed = cv2.warpPerspective(
        rgb,
        matrix,
        (width, height),
        flags=cv2.INTER_LINEAR,
        borderMode=BORDER_MODES[config.border],
        borderValue=0,
    )
    return np.clip(np.rint(transformed), 0, 255).astype(np.uint8)


def apply_homography_yuv420(yuv: Yuv420, config: HomographyConfig) -> Yuv420:
    if not config.enabled:
        return yuv
    full_height, full_width = yuv.y.shape
    y_matrix = homography_for_sampled_plane(
        full_width,
        full_height,
        full_width,
        full_height,
        config.angle_degrees,
    )
    uv_height, uv_width = yuv.u.shape
    uv_matrix = homography_for_sampled_plane(
        full_width,
        full_height,
        uv_width,
        uv_height,
        config.angle_degrees,
    )
    return Yuv420(
        y=apply_homography_plane(yuv.y, y_matrix, config.border),
        u=apply_homography_plane(yuv.u, uv_matrix, config.border),
        v=apply_homography_plane(yuv.v, uv_matrix, config.border),
    )


def apply_homography_yuv422(yuv: Yuv422, config: HomographyConfig) -> Yuv422:
    if not config.enabled:
        return yuv
    full_height, full_width = yuv.y.shape
    y_matrix = homography_for_sampled_plane(
        full_width,
        full_height,
        full_width,
        full_height,
        config.angle_degrees,
    )
    uv_height, uv_width = yuv.u.shape
    uv_matrix = homography_for_sampled_plane(
        full_width,
        full_height,
        uv_width,
        uv_height,
        config.angle_degrees,
    )
    return Yuv422(
        y=apply_homography_plane(yuv.y, y_matrix, config.border),
        u=apply_homography_plane(yuv.u, uv_matrix, config.border),
        v=apply_homography_plane(yuv.v, uv_matrix, config.border),
    )


def write_yuv420(path: Path, yuv: Yuv420) -> None:
    path.write_bytes(b"".join((yuv.y.tobytes(), yuv.u.tobytes(), yuv.v.tobytes())))


def write_yuv422(path: Path, yuv: Yuv422) -> None:
    path.write_bytes(b"".join((yuv.y.tobytes(), yuv.u.tobytes(), yuv.v.tobytes())))


def psnr(reference: np.ndarray, candidate: np.ndarray) -> float:
    mse = np.mean((reference.astype(np.float32) - candidate.astype(np.float32)) ** 2)
    return math.inf if mse == 0 else 10.0 * math.log10((255.0**2) / mse)


def mae(reference: np.ndarray, candidate: np.ndarray) -> float:
    abs_delta = np.abs(candidate.astype(np.int16) - reference.astype(np.int16))
    return float(abs_delta.mean())


def make_metrics(
    reference: np.ndarray,
    candidate: np.ndarray,
    aligned_candidate: np.ndarray | None,
    method: Experiment,
    interpolation: str,
    stage: str,
    homography: HomographyConfig,
    homography_applied_stage: str,
) -> dict[str, object]:
    aligned = aligned_candidate if aligned_candidate is not None else candidate
    mae_unaligned = mae(reference, candidate)
    psnr_unaligned = psnr(reference, candidate)
    mae_aligned = mae(reference, aligned)
    psnr_aligned = psnr(reference, aligned)
    return {
        "method": method.name,
        "path": method.label,
        "stage": stage,
        "interpolation": interpolation,
        "homography_enabled": homography.enabled,
        "homography_angle_degrees": homography.angle_degrees if homography.enabled else "",
        "homography_border": homography.border if homography.enabled else "",
        "homography_applied_stage": homography_applied_stage if homography.enabled else "",
        "mae": mae_aligned,
        "psnr_db": psnr_aligned,
        "mae_unaligned": mae_unaligned,
        "psnr_unaligned_db": psnr_unaligned,
        "mae_aligned": mae_aligned,
        "psnr_aligned_db": psnr_aligned,
    }


def run_experiment(
    source: np.ndarray,
    method: Experiment,
    interpolation_name: str,
    output_root: Path,
    homography: HomographyConfig,
) -> list[dict[str, object]]:
    upsample = INTERPOLATIONS[interpolation_name]
    output_dir = output_root / f"{method.name}_{interpolation_name}"
    output_dir.mkdir(parents=True, exist_ok=True)
    save_rgb(output_dir / "round_0_rgb888.png", source)
    rows: list[dict[str, object]] = []

    if method.name == "rgb_yuv420_rgb":
        yuv420 = rgb_to_yuv420(source)
        write_yuv420(output_dir / "step_1_yuv420_planar.yuv", yuv420)
        if homography.enabled:
            yuv420 = apply_homography_yuv420(yuv420, homography)
            write_yuv420(output_dir / "step_1_yuv420_planar_homography.yuv", yuv420)
        result = yuv420_to_rgb(yuv420, upsample)
        aligned_result = apply_homography_rgb(result, homography, inverse=True) if homography.enabled else None
        if aligned_result is not None:
            save_rgb(output_dir / "final_rgb888_aligned.png", aligned_result)
        rows.append(
            make_metrics(
                source,
                result,
                aligned_result,
                method,
                interpolation_name,
                "final_rgb888",
                homography,
                "before_yuv420_to_rgb",
            )
        )

    elif method.name == "rgb_yuv422_rgb_yuv422_rgb":
        yuv422 = rgb_to_yuv422(source)
        write_yuv422(output_dir / "step_1_yuv422_planar.yuv", yuv422)
        if homography.enabled:
            yuv422 = apply_homography_yuv422(yuv422, homography)
            write_yuv422(output_dir / "step_1_yuv422_planar_homography.yuv", yuv422)
        rgb_after_yuv422 = yuv422_to_rgb(yuv422, upsample)
        save_rgb(output_dir / "step_2_rgb888_after_yuv422.png", rgb_after_yuv422)
        rgb_after_yuv422_aligned = (
            apply_homography_rgb(rgb_after_yuv422, homography, inverse=True)
            if homography.enabled
            else None
        )
        if rgb_after_yuv422_aligned is not None:
            save_rgb(
                output_dir / "step_2_rgb888_after_yuv422_aligned.png",
                rgb_after_yuv422_aligned,
            )
        rows.append(
            make_metrics(
                source,
                rgb_after_yuv422,
                rgb_after_yuv422_aligned,
                method,
                interpolation_name,
                "after_first_yuv422_to_rgb",
                homography,
                "before_first_yuv422_to_rgb",
            )
        )
        yuv422 = rgb_to_yuv422(rgb_after_yuv422)
        write_yuv422(output_dir / "step_3_yuv422_planar.yuv", yuv422)
        result = yuv422_to_rgb(yuv422, upsample)
        aligned_result = apply_homography_rgb(result, homography, inverse=True) if homography.enabled else None
        if aligned_result is not None:
            save_rgb(output_dir / "final_rgb888_aligned.png", aligned_result)
        rows.append(
            make_metrics(
                source,
                result,
                aligned_result,
                method,
                interpolation_name,
                "after_second_yuv422_to_rgb",
                homography,
                "before_first_yuv422_to_rgb",
            )
        )

    elif method.name == "rgb_yuv420_yuv422_rgb":
        yuv420 = rgb_to_yuv420(source)
        write_yuv420(output_dir / "step_1_yuv420_planar.yuv", yuv420)
        if homography.enabled:
            yuv420 = apply_homography_yuv420(yuv420, homography)
            write_yuv420(output_dir / "step_1_yuv420_planar_homography.yuv", yuv420)
        yuv422 = yuv420_to_yuv422(yuv420, upsample)
        write_yuv422(output_dir / "step_2_yuv422_planar.yuv", yuv422)
        result = yuv422_to_rgb(yuv422, upsample)
        aligned_result = apply_homography_rgb(result, homography, inverse=True) if homography.enabled else None
        if aligned_result is not None:
            save_rgb(output_dir / "final_rgb888_aligned.png", aligned_result)
        rows.append(
            make_metrics(
                source,
                result,
                aligned_result,
                method,
                interpolation_name,
                "final_rgb888",
                homography,
                "before_yuv420_to_yuv422",
            )
        )

    else:
        raise ValueError(f"Unsupported method: {method.name}")

    save_rgb(output_dir / "final_rgb888.png", result)
    with (output_dir / "metrics.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def effective_output_dir(output_dir: Path, homography: HomographyConfig) -> Path:
    if homography.enabled and output_dir.name == "outputs":
        return output_dir / HOMOGRAPHY_OUTPUT_DIR
    return output_dir


def write_config(path: Path, homography: HomographyConfig) -> None:
    lines = [
        f"homography_enabled={str(homography.enabled).lower()}",
        f"homography_angle_degrees={homography.angle_degrees if homography.enabled else ''}",
        f"homography_border={homography.border if homography.enabled else ''}",
        "homography_applies_to=y,u,v" if homography.enabled else "homography_applies_to=",
        "homography_transform=rotation" if homography.enabled else "homography_transform=",
        (
            "homography_plane_mapping=scaled_from_full_resolution"
            if homography.enabled
            else "homography_plane_mapping="
        ),
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()
    homography = HomographyConfig(
        enabled=args.enable_homography,
        angle_degrees=args.homography_angle,
        border=args.homography_border,
    )
    source = load_rgb(args.input)
    output_root = effective_output_dir(args.output_dir, homography)
    output_root.mkdir(parents=True, exist_ok=True)
    if homography.enabled:
        write_config(output_root / "config.txt", homography)

    rows: list[dict[str, object]] = []
    for method in selected_methods(args.method):
        for interpolation in selected_interpolations(args.interpolation):
            experiment_rows = run_experiment(
                source,
                method,
                interpolation,
                output_root,
                homography,
            )
            rows.extend(experiment_rows)
            for row in experiment_rows:
                print(
                    f"{method.name}/{interpolation}/{row['stage']}: "
                    f"MAE={row['mae']:.6f}, PSNR={row['psnr_db']:.6f} dB"
                )

    summary_path = output_root / "conversion_metrics.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Input image: {args.input.resolve()}")
    print(f"Results written to: {output_root.resolve()}")
    print(f"Summary metrics: {summary_path.resolve()}")


if __name__ == "__main__":
    main()
