Read JPEG info:

```
jpegtran -outfile /dev/null -verbose test-image.jpeg
```

Define restart markers:

```
magick test-image.jpeg -define jpeg:restart-interval=1 test-image-restart1.jpeg
magick test-image.jpeg -define jpeg:restart-interval=2 test-image-restart2.jpeg
magick test-image.jpeg -define jpeg:restart-interval=3 test-image-restart3.jpeg
magick test-image.jpeg -define jpeg:restart-interval=4 test-image-restart4.jpeg
```

Create header file with JPEG

```
xxd -i test-image.jpeg > test-image.h
```

Create test with mcu block 8x8 picels:

```
magick -size 320x240 xc:white -quality 100 -define jpeg:optimize-coding=true -define jpeg:restart-interval=1 test-image.jpeg
```