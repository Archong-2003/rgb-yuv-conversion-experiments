# RGB888 / YUV420 repeated round-trip test

This experiment checks color bleed, edge blur, clipping, and accumulated
rounding error after repeated RGB888 -> YUV420 (I420) -> RGB888 conversions.

The default source is a deterministic RGB888 test chart containing saturated
1-pixel lines, 2-pixel checkerboards, small colored text, and color patches.
Those patterns deliberately place large chroma changes inside each 2x2 YUV420
sampling area.

Run:

```powershell
python .\yuv420_roundtrip_test.py --rounds 4
```

To use a downloaded public-dataset image instead:

```powershell
python .\yuv420_roundtrip_test.py --input .\path\image.png --rounds 4
```

Outputs are written to `outputs/yuv420_roundtrip`:

- `round_0_rgb888.png`: lossless RGB888 source
- `round_N_i420.yuv`: raw planar YUV420 at each round
- `round_N_rgb888.png`: RGB888 restored at each round
- `final_signed_diff_x4.png`: signed RGB error, amplified 4x
- `final_error_heatmap_x4.png`: maximum channel error, amplified 4x
- `metrics.csv`: PSNR, absolute error, changed pixels, clipping, and channel bias

Compare `round_0_rgb888.png` with `round_4_rgb888.png` at 100% zoom. The most
visible artifacts should occur around saturated 1-pixel edges and tiny colored
text. This is expected chroma loss from 4:2:0 subsampling, not RGB888 overflow.
The clipping counters in `metrics.csv` help distinguish actual 0/255 clipping
from ordinary chroma bleed.
