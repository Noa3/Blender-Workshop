extends RefCounted
## Compare RGB8 native pixels; neither the images nor the mask are rescaled.

static func measure(image: Image, reference: Image = null) -> Dictionary:
	var data := image.get_data()
	var other := reference.get_data() if reference else PackedByteArray()
	var bg := [data[0], data[1], data[2]] # Empty stage: top-left background sample.
	var width := image.get_width()
	var low := Vector2i(width, image.get_height())
	var high := Vector2i(-1, -1)
	var moderate := 0
	var strong := 0
	for y in image.get_height():
		for x in width:
			var i := 3 * (y * width + x)
			var d: int
			if reference:
				d = maxi(absi(data[i] - other[i]), maxi(absi(data[i+1] - other[i+1]), absi(data[i+2] - other[i+2])))
			else:
				d = maxi(absi(data[i] - bg[0]), maxi(absi(data[i+1] - bg[1]), absi(data[i+2] - bg[2])))
			if d >= 24:
				moderate += 1
				var p := Vector2i(x, y)
				low = low.min(p)
				high = high.max(p)
			if d >= 64:
				strong += 1
	var box := [0, 0, 0, 0] if moderate == 0 else [low.x, low.y, high.x-low.x+1, high.y-low.y+1]
	return {"pixels_24": moderate, "pixels_64": strong, "box_xywh_at_24": box}
