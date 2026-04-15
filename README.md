# JPEG Labs

## Sampling Factor

| Subsampling | MCU size | `-sampling-factor` |
| ----------- | -------- | ------------------ |
| 4:4:4       | 8×8      | `1x1`              |
| 4:2:2       | 16×8     | `2x1`              |
| 4:2:0       | 16×16    | `2x2`              |

For 4:2:0:

* 4 → reference: 4 luma (Y) samples (brightness)
* 2 → chroma (Cb, Cr) sampled at half resolution horizontally
* 0 → chroma also reduced vertically (effectively half vertically)

[![](docs/subsampling.png)](https://en.wikipedia.org/wiki/Chroma_subsampling)
https://en.wikipedia.org/wiki/Chroma_subsampling

## Tools

### Read JPEG info

```
jpegtran -outfile /dev/null -verbose test-image.jpeg
```

### Define restart markers

```
magick test-image.jpeg -define jpeg:restart-interval=1 test-image-restart1.jpeg
magick test-image.jpeg -define jpeg:restart-interval=2 test-image-restart2.jpeg
magick test-image.jpeg -define jpeg:restart-interval=3 test-image-restart3.jpeg
magick test-image.jpeg -define jpeg:restart-interval=4 test-image-restart4.jpeg
```

### Create a header file with JPEG

```
xxd -i test-image.jpeg > test-image.h
```

### Create test images:

MCU block 8x8 pixels:
```
magick -sampling-factor 1x1 320x240 xc:white -quality 100 -define jpeg:optimize-coding=true -define jpeg:restart-interval=1 img.jpeg
```

MCU block 16x8 pixels:
```
magick -sampling-factor 2x1  -size 320x240 xc:white -quality 100 -define jpeg:optimize-coding=true -define jpeg:restart-interval=1 img.jpeg
```

MCU block 16x16 pixels:
```
magick -sampling-factor 2x2  -size 320x240 xc:white -quality 100 -define jpeg:optimize-coding=true -define jpeg:restart-interval=1 img.jpeg
```
