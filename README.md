# RGB888 / YUV420 and YUV422 repeated round-trip test

This experiment checks color bleed, edge blur, clipping, and accumulated
rounding error after repeated conversions between RGB888 and either:

- `i420`: planar YUV420, with one U/V pair for each 2x2 pixel area
- `yuy2`: packed YUV422, with one U/V pair for each two horizontal pixels

The default source is a deterministic RGB888 test chart containing saturated
1-pixel lines, 2-pixel checkerboards, small colored text, and color patches.
The same chart is used for both formats so their results can be compared.

## Environment

```powershell
conda create -n rgb_yuv -c conda-forge python=3.11 numpy opencv -y
conda activate rgb_yuv
```

The installed OpenCV build must provide `COLOR_RGB2YUV_YUY2` to run the YUY2
test. The program prints a clear error if that conversion is unavailable.

## Run

YUV420 I420 (the default):

```powershell
python .\yuv420_roundtrip_test.py --format i420 --rounds 4
```

YUV422 YUY2:

```powershell
python .\yuv420_roundtrip_test.py --format yuy2 --rounds 4
```

To use a downloaded public-dataset image instead:

```powershell
python .\yuv420_roundtrip_test.py `
  --format yuy2 `
  --input .\path\image.png `
  --rounds 4
```

By default, results are written to separate directories:

```text
outputs/i420_roundtrip
outputs/yuy2_roundtrip
```

Use `--output-dir` to override the directory:

```powershell
python .\yuv420_roundtrip_test.py `
  --format i420 `
  --output-dir .\outputs\custom_i420
```

## Output files

- `round_0_rgb888.png`: lossless RGB888 source
- `round_N_i420.yuv`: raw planar YUV420 I420 data
- `round_N_yuy2.yuv`: raw packed YUV422 YUY2 data (`Y0 U Y1 V`)
- `round_N_rgb888.png`: RGB888 restored at each round
- `final_signed_diff_x4.png`: signed RGB error, amplified 4x
- `final_error_heatmap_x4.png`: maximum channel error, amplified 4x
- `metrics.csv`: PSNR, absolute error, changed pixels, clipping, and channel bias

For a 1920x1080 image, the expected raw file sizes are:

```text
I420 = 1920 x 1080 x 1.5 = 3,110,400 bytes
YUY2 = 1920 x 1080 x 2.0 = 4,147,200 bytes
```

I420 requires even width and height. YUY2 requires an even width. The generated
test chart uses even dimensions for direct comparison between both formats.

## Interpretation

Compare `round_0_rgb888.png` with `round_4_rgb888.png` at 100% zoom. The most
visible artifacts should occur around saturated 1-pixel edges and tiny colored
text. I420 subsamples chroma horizontally and vertically, while YUY2 only
subsamples it horizontally. YUY2 should therefore preserve more vertical color
detail, although neither format can preserve arbitrary per-pixel chroma.

These artifacts are chroma loss and color bleed, not RGB888 integer overflow.
The clipping counters in `metrics.csv` report output values at 0 and 255, but
they include values that were already 0 or 255 in the source image.

The previous I420 result directory `outputs/yuv420_roundtrip` is migrated to
`outputs/i420_roundtrip` to match the current default naming scheme.
