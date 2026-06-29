# RGB888 / YUV420 / YUV422 Conversion Experiments

[English](README.md) | [中文](README.zh-CN.md)

This repository contains controlled experiments for comparing RGB888, YUV420,
and YUV422 conversion paths. The tests focus on chroma subsampling loss,
upsampling interpolation, repeated conversion artifacts, and the interaction
between YUV sampling and homography-based geometric resampling.

The main report is:

```text
RGB888 与 YUV420_YUV422 多轮转换对比实验报告.md
```

## What This Project Tests

The experiments use a deterministic 1920x1080 RGB888 test chart with saturated
1-pixel lines, 2x2 color checkerboards, small colored text, grayscale patches,
and saturated color blocks. These patterns intentionally stress chroma
subsampling and make color bleed, edge blur, and interpolation artifacts easy to
observe.

The project currently covers three groups of experiments:

1. Repeated RGB888 <-> YUV420/YUV422 round-trip conversion.
2. Three RGB/YUV conversion paths with bilinear and bicubic chroma upsampling.
3. The same conversion paths with a rotation homography applied to Y, U, and V
   planes, using scaled plane homography matrices.

## Repository Layout

```text
rgb888_yuv/
├─ inputs/
│  └─ round_0_rgb888.png
├─ outputs/
│  ├─ 01_roundtrip_baseline/
│  ├─ 02_conversion_path_compare/
│  ├─ 03_homography_conversion_path_compare/
│  ├─ 04_homography_scaled_plane_compare/
│  └─ README.md
├─ assets/
│  ├─ 20260616-152834.mp4
│  ├─ Fig1.png
│  ├─ Fig2.jpg
│  └─ Fig3.png
├─ rgb_yuv_conversion_compare.py
├─ RGB888 与 YUV420_YUV422 多轮转换对比实验报告.md
├─ README.zh-CN.md
└─ README.md
```

`outputs/03_homography_conversion_path_compare` is kept as an earlier
homography result set. The current report uses
`outputs/04_homography_scaled_plane_compare`, where the homography matrix is
generated in full-resolution image coordinates and then mapped to each Y/U/V
sampling plane.

## Environment

Use Python with NumPy and OpenCV. One working setup is:

```bash
conda create -n rgb888_yuv420 -c conda-forge python=3.11 numpy opencv -y
conda activate rgb888_yuv420
```

## Run Experiments

All commands below assume Git Bash.

Run them from the repository root.

Run the conversion path comparison without homography:

```bash
python ./rgb_yuv_conversion_compare.py \
  --input ./inputs/round_0_rgb888.png \
  --output-dir ./outputs/02_conversion_path_compare \
  --method all \
  --interpolation all
```

Run the current homography experiment. When `--output-dir ./outputs` is used,
the script writes homography results to `outputs/04_homography_scaled_plane_compare`:

```bash
python ./rgb_yuv_conversion_compare.py \
  --input ./inputs/round_0_rgb888.png \
  --output-dir ./outputs \
  --method all \
  --interpolation all \
  --enable-homography \
  --homography-angle 10 \
  --homography-border replicate
```

Run one method and one interpolation only:

```bash
python ./rgb_yuv_conversion_compare.py \
  --input ./inputs/round_0_rgb888.png \
  --output-dir ./outputs/custom_run \
  --method rgb_yuv420_rgb \
  --interpolation bicubic
```

## Conversion Paths

The comparison script supports three paths:

```text
RGB888 -> YUV420 -> RGB888
RGB888 -> YUV422 -> RGB888 -> YUV422 -> RGB888
RGB888 -> YUV420 -> YUV422 -> RGB888
```

The third path ends at YUV422 conceptually, but the script converts the final
YUV422 image back to RGB888 so that PSNR and MAE can be computed against the
same RGB reference image.

## Metrics

The main metrics are:

- `mae`: mean absolute RGB error.
- `psnr_db`: RGB PSNR in dB.

For homography runs, the CSV files also include:

- `mae_unaligned` / `psnr_unaligned_db`: compare the final RGB image directly
  with the original image. These values include geometric misalignment.
- `mae_aligned` / `psnr_aligned_db`: apply inverse homography to the final RGB
  image first, then compare with the original image. These values are better
  suited for comparing conversion quality after geometric resampling.

For compatibility, `mae` and `psnr_db` in homography runs are the aligned
metrics.

## Main Findings

- RGB888 -> YUV -> RGB888 conversion is not fully reversible.
- YUV422 generally preserves high-frequency color detail better than YUV420
  because it keeps full vertical chroma resolution.
- In this high-frequency test chart, nearest-neighbor chroma replication can
  produce lower pixel-wise error than smoother interpolation because it avoids
  mixing adjacent saturated chroma samples.
- Bicubic interpolation performs better than bilinear interpolation in the
  explicit interpolation experiments, but both can spread high-frequency color
  edges.
- Once an image has been reduced to YUV420, converting it later to YUV422 cannot
  recover the vertical chroma information already lost.
- Homography resampling introduces additional interpolation and boundary errors;
  inverse alignment reduces geometric mismatch but cannot restore lost
  high-frequency detail.

## Report Media

The GitHub version stores report images and the demo video under `assets/`, and
the report uses relative paths to reference them:

```text
assets/
├─ 20260616-152834.mp4
├─ Fig1.png
├─ Fig2.jpg
└─ Fig3.png
```
