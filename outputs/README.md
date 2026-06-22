# outputs 目录说明

本目录保存 RGB888 与 YUV 像素格式转换实验的输出结果。当前结果分为三组：

```text
outputs/
├─ 01_roundtrip_baseline/
├─ 02_conversion_path_compare/
└─ 03_homography_conversion_path_compare/
```

## 01_roundtrip_baseline

该目录保存第一次基础实验结果，用于比较 RGB888 与不同 YUV 格式之间的多轮往返转换误差。

```text
01_roundtrip_baseline/
├─ i420_roundtrip/
└─ yuy2_roundtrip/
```

### i420_roundtrip

RGB888 与 YUV420 I420 之间的多轮转换结果：

```text
RGB888 -> I420 -> RGB888
```

主要文件：

- `round_0_rgb888.png`：原始 RGB888 测试图。
- `round_N_i420.yuv`：第 N 轮转换得到的原始 I420 数据。
- `round_N_rgb888.png`：第 N 轮从 I420 恢复得到的 RGB888 图像。
- `final_signed_diff_x4.png`：第 4 轮结果相对原图的 RGB 有符号误差图，误差放大 4 倍显示。
- `final_error_heatmap_x4.png`：第 4 轮结果相对原图的误差热力图。
- `metrics.csv`：每轮结果相对原图的 PSNR、MAE 等指标。

### yuy2_roundtrip

RGB888 与 YUV422 YUY2 之间的多轮转换结果：

```text
RGB888 -> YUY2 -> RGB888
```

主要文件：

- `round_0_rgb888.png`：原始 RGB888 测试图，与 I420 实验使用同一输入图。
- `round_N_yuy2.yuv`：第 N 轮转换得到的原始 YUY2 数据。
- `round_N_rgb888.png`：第 N 轮从 YUY2 恢复得到的 RGB888 图像。
- `final_signed_diff_x4.png`：第 4 轮结果相对原图的 RGB 有符号误差图，误差放大 4 倍显示。
- `final_error_heatmap_x4.png`：第 4 轮结果相对原图的误差热力图。
- `metrics.csv`：每轮结果相对原图的 PSNR、MAE 等指标。

## 02_conversion_path_compare

该目录保存补充实验结果，用于比较不同 RGB/YUV 转换路径以及不同上采样插值方法造成的误差。

```text
02_conversion_path_compare/
├─ conversion_metrics.csv
├─ rgb_yuv420_rgb_bicubic/
├─ rgb_yuv420_rgb_bilinear/
├─ rgb_yuv420_yuv422_rgb_bicubic/
├─ rgb_yuv420_yuv422_rgb_bilinear/
├─ rgb_yuv422_rgb_yuv422_rgb_bicubic/
└─ rgb_yuv422_rgb_yuv422_rgb_bilinear/
```

### conversion_metrics.csv

补充实验的汇总指标文件。该文件用于横向比较 6 条转换路径的 PSNR、MAE 等指标。

### rgb_yuv420_rgb_bilinear / rgb_yuv420_rgb_bicubic

比较以下路径：

```text
RGB888 -> YUV420 -> RGB888
```

其中：

- `bilinear`：使用双线性插值恢复色度分量。
- `bicubic`：使用双三次插值恢复色度分量。

### rgb_yuv420_yuv422_rgb_bilinear / rgb_yuv420_yuv422_rgb_bicubic

比较以下路径：

```text
RGB888 -> YUV420 -> YUV422 -> RGB888
```

用于观察先降到 YUV420，再转换到 YUV422，最后恢复 RGB888 时的累计影响。

### rgb_yuv422_rgb_yuv422_rgb_bilinear / rgb_yuv422_rgb_yuv422_rgb_bicubic

比较以下路径：

```text
RGB888 -> YUV422 -> RGB888 -> YUV422 -> RGB888
```

用于观察 YUV422 往返转换经过 RGB 中间态后的累计误差。

## 03_homography_conversion_path_compare

该目录保存加入 homography 旋转变换后的补充实验结果。实验仍比较 `02_conversion_path_compare` 中的三类 RGB/YUV 转换路径和两种上采样插值方法，但会在指定上采样阶段之前，对 Y、U、V 三个平面分别按各自尺寸执行 homography 旋转变换。

```text
03_homography_conversion_path_compare/
├─ config.txt
├─ conversion_metrics.csv
├─ rgb_yuv420_rgb_bicubic/
├─ rgb_yuv420_rgb_bilinear/
├─ rgb_yuv420_yuv422_rgb_bicubic/
├─ rgb_yuv420_yuv422_rgb_bilinear/
├─ rgb_yuv422_rgb_yuv422_rgb_bicubic/
└─ rgb_yuv422_rgb_yuv422_rgb_bilinear/
```

### config.txt

记录本组实验的 homography 配置参数：

- `homography_enabled`：是否启用 homography。
- `homography_angle_degrees`：旋转角度，默认 10 度。
- `homography_border`：边界填充方式，默认 `replicate`。
- `homography_applies_to`：变换作用的平面，本实验为 `y,u,v`。
- `homography_transform`：变换类型，本实验为 `rotation`。

### conversion_metrics.csv

加入 homography 后的汇总指标文件。除原有转换路径、插值方式、PSNR、MAE 外，还包含以下配置列：

- `homography_enabled`
- `homography_angle_degrees`
- `homography_border`
- `homography_applied_stage`

同时包含两组误差指标：

- `mae_unaligned` / `psnr_unaligned_db`：最终 RGB888 直接与原始 RGB888 比较，包含几何错位造成的误差。
- `mae_aligned` / `psnr_aligned_db`：最终 RGB888 经过逆 homography 旋转回原角度后，再与原始 RGB888 比较，更适合用于比较 homography 前后的转换质量。

为了兼容原有表格，`mae` 和 `psnr_db` 记录对齐后的指标，即与 `mae_aligned`、`psnr_aligned_db` 一致。

### 中间文件

启用 homography 后，各实验目录会额外保存变换后的 YUV 中间文件：

- `step_1_yuv420_planar_homography.yuv`
- `step_1_yuv422_planar_homography.yuv`
- `final_rgb888_aligned.png`
- `step_2_rgb888_after_yuv422_aligned.png`

这些文件用于对比 homography 变换前后的 YUV 数据。第二种转换路径只在第一次 `YUV422 -> RGB888` 上采样前执行 homography；第三种转换路径只在 `YUV420 -> YUV422` 前执行 homography，后续 `YUV422 -> RGB888` 不再执行变换。

## 命名约定

- `rgb`：RGB888 图像。
- `yuv420`：YUV420 格式。
- `yuv422`：YUV422 格式。
- `roundtrip`：多轮往返转换实验。
- `bilinear`：双线性插值。
- `bicubic`：双三次插值。
- `homography`：对 Y、U、V 平面执行的几何变换。

## 注意事项

重新运行实验时，请根据实验组选择对应的输出目录。基础路径对比实验建议写入 `02_conversion_path_compare`，启用 homography 的实验默认写入 `03_homography_conversion_path_compare`。
