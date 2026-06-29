# outputs 目录说明

本目录保存 RGB888 与 YUV 像素格式转换实验的输出结果。当前结果分为四组：

```text
outputs/
├─ 01_roundtrip_baseline/
├─ 02_conversion_path_compare/
├─ 03_homography_conversion_path_compare/
└─ 04_homography_scaled_plane_compare/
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

## 04_homography_scaled_plane_compare

该目录保存修正后的 homography 实验结果。它与 `03_homography_conversion_path_compare` 使用相同的转换路径、插值方式、旋转角度和边界模式，但 homography 矩阵的生成方式不同。

`03_homography_conversion_path_compare` 中，Y、U、V 平面分别按照各自尺寸直接生成旋转矩阵；对于 YUV422 这类 U/V 横向半分辨率、纵向全分辨率的采样网格，这会导致色度平面和亮度平面的几何对应关系不一致。

`04_homography_scaled_plane_compare` 中，先在完整 Y 平面坐标系中生成 homography，再按照各平面的采样比例映射到 U/V 平面：

```text
H_plane = S^-1 * H_full * S
```

其中 `S` 表示从 U/V 采样坐标映射到完整图像坐标的缩放矩阵。这样可以让 Y、U、V 平面共享同一个物理图像空间中的几何变换。

```text
04_homography_scaled_plane_compare/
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

除 `03_homography_conversion_path_compare` 中已有字段外，本组实验额外记录：

- `homography_plane_mapping=scaled_from_full_resolution`：表示 U/V 平面的 homography 矩阵由完整分辨率矩阵按采样比例换算得到。

### conversion_metrics.csv

修正后 homography 的汇总指标文件。该文件用于与 `03_homography_conversion_path_compare/conversion_metrics.csv` 对比，观察采样平面矩阵修正后 YUV420/YUV422 路径指标的变化。

修正后，YUV422 第一次恢复结果重新体现出比 YUV420 更好的色度保真能力。例如：

```text
YUV420 bilinear: PSNR=10.1177, MAE=49.4462
YUV422 bilinear first: PSNR=11.0277, MAE=42.5811

YUV420 bicubic: PSNR=10.2094, MAE=48.3570
YUV422 bicubic first: PSNR=11.1938, MAE=41.1424
```

## 命名约定

- `rgb`：RGB888 图像。
- `yuv420`：YUV420 格式。
- `yuv422`：YUV422 格式。
- `roundtrip`：多轮往返转换实验。
- `bilinear`：双线性插值。
- `bicubic`：双三次插值。
- `homography`：对 Y、U、V 平面执行的几何变换。

## 注意事项

重新运行实验时，请根据实验组选择对应的输出目录。基础路径对比实验建议写入 `02_conversion_path_compare`。当前脚本已将启用 homography 的默认输出目录改为 `04_homography_scaled_plane_compare`；`03_homography_conversion_path_compare` 保留为修正前的对照结果。
