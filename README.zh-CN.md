# RGB888 / YUV420 / YUV422 转换实验

[English](README.md) | [中文](README.zh-CN.md)

本仓库包含一组 RGB888、YUV420、YUV422 像素格式转换实验，用于比较色度降采样、上采样插值、多轮往返转换、以及 Homography 几何重采样对图像质量的影响。

主报告文件：

```text
RGB888 与 YUV420_YUV422 多轮转换对比实验报告.md
```

## 实验内容

实验使用一张确定性的 1920x1080 RGB888 测试图，图中包含单像素彩色线、2x2 彩色棋盘格、彩色细小文字、灰度块和高饱和色块。这些内容会放大色度降采样带来的颜色串扰、边缘模糊和插值误差。

当前实验分为三类：

1. RGB888 与 YUV420/YUV422 的多轮往返转换。
2. 三条 RGB/YUV 转换路径，并比较双线性插值和双三次插值。
3. 在 Y、U、V 平面加入旋转 Homography，并使用按采样比例映射后的平面矩阵进行比较。

## 目录结构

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

## 环境

需要 Python、NumPy 和 OpenCV。可使用 Conda 环境：

```bash
conda create -n rgb888_yuv420 -c conda-forge python=3.11 numpy opencv -y
conda activate rgb888_yuv420
```

## 运行实验

以下命令默认使用 Git Bash：


运行不带 Homography 的转换路径对比：

```bash
python ./rgb_yuv_conversion_compare.py \
  --input ./inputs/round_0_rgb888.png \
  --output-dir ./outputs/02_conversion_path_compare \
  --method all \
  --interpolation all
```

运行当前 Homography 实验。使用 `--output-dir ./outputs` 时，脚本会将结果写入 `outputs/04_homography_scaled_plane_compare`：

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

只运行某一条路径和某一种插值：

```bash
python ./rgb_yuv_conversion_compare.py \
  --input ./inputs/round_0_rgb888.png \
  --output-dir ./outputs/custom_run \
  --method rgb_yuv420_rgb \
  --interpolation bicubic
```

## 转换路径

脚本支持三条转换路径：

```text
RGB888 -> YUV420 -> RGB888
RGB888 -> YUV422 -> RGB888 -> YUV422 -> RGB888
RGB888 -> YUV420 -> YUV422 -> RGB888
```

第三条路径概念上的终点是 YUV422，但为了统一使用 RGB 图像上的 PSNR 和 MAE，脚本最后会将 YUV422 再转换为 RGB888，并与原始 RGB888 图像比较。

## 指标

主要指标：

- `mae`：RGB 平均绝对误差。
- `psnr_db`：RGB PSNR，单位 dB。

Homography 实验还包含：

- `mae_unaligned` / `psnr_unaligned_db`：最终 RGB 图像直接与原图比较，包含几何错位误差。
- `mae_aligned` / `psnr_aligned_db`：最终 RGB 图像先经过逆 Homography 对齐，再与原图比较，更适合衡量几何重采样后的转换质量。

为了兼容原表格，Homography 实验中的 `mae` 和 `psnr_db` 等于对齐后的指标。

## 主要结论

- RGB888 -> YUV -> RGB888 转换不是完全可逆的。
- YUV422 通常比 YUV420 更能保留高频颜色细节，因为它保留了完整的垂直色度分辨率。
- 在当前高频测试图和逐像素 PSNR/MAE 口径下，最近邻色度复制可能比更平滑的插值方式误差更小，因为它不会混合相邻高饱和色度样本。
- 显式插值实验中，双三次插值优于双线性插值，但两者都可能扩散高频彩色边缘。
- 图像一旦先降采样到 YUV420，后续再转为 YUV422 不能恢复已经丢失的垂直色度信息。
- Homography 重采样会引入额外插值和边界误差；反向对齐可以减少几何错位影响，但无法恢复已经损失的高频细节。

## 报告媒体文件

GitHub 版本已将图片和演示视频保存到仓库内的 `assets/` 目录，并在报告中使用相对路径引用：

```text
assets/
├─ 20260616-152834.mp4
├─ Fig1.png
├─ Fig2.jpg
└─ Fig3.png
```