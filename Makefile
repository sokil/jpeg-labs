white:
	magick -sampling-factor 2x1 -size 320x240 xc:white -quality 100 -define jpeg:optimize-coding=true -define jpeg:restart-interval=1 img/original/write_320x240_rst1_sf422.jpeg
	magick -sampling-factor 2x1 -size 320x240 xc:white -quality 100 -define jpeg:optimize-coding=true -define jpeg:restart-interval=5 img/original/write_320x240_rst5_sf422.jpeg

black:
	magick -sampling-factor 2x1 -size 320x240 xc:black -quality 100 -define jpeg:optimize-coding=true -define jpeg:restart-interval=1 img/original/black_320x240_rst1_sf422.jpeg
	magick -sampling-factor 2x1 -size 320x240 xc:black -quality 100 -define jpeg:optimize-coding=true -define jpeg:restart-interval=5 img/original/black_320x240_rst5_sf422.jpeg
