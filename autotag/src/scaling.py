
def normalize_and_scale_boxes(boxes: list[dict], item_shape: tuple[int,int]):
    h, w = item_shape[:2]
    pixel_boxes = []
    for box in boxes:
        y_min, x_min, y_max, x_max = box["box_2d"]
        
        print(rf'y_min: {y_min}\x_min : {x_min}\ny_max: {y_max}\nx_max: {x_max}')
        
        # Normalize from 0-1000 scale to 0-1
        y_min_norm = y_min / 1000
        y_max_norm = y_max / 1000
        x_min_norm = x_min / 1000
        x_max_norm = x_max / 1000

        # Scale to pixel coordinates
        y_min_px = int(y_min_norm * h)
        y_max_px = int(y_max_norm * h)
        x_min_px = int(x_min_norm * w)
        x_max_px = int(x_max_norm * w)

        pixel_boxes.append({
            "type": box["type"],
            "box_2d": [y_min_px, x_min_px, y_max_px, x_max_px]
        })

    return pixel_boxes


def should_normalize(boxes: list[dict], item_shape: tuple[int,int], threshold=0.6):
    
    h, w = item_shape[:2]

    def is_box_valid(box):
        y_min, x_min, y_max, _ = box["box_2d"]  # ignore x_max

        box_height = y_max - y_min
        if box_height <= 0:
            return False

        # Clip y bounds
        y1_clip = max(0, y_min)
        y2_clip = min(h, y_max)
        height_inside = y2_clip - y1_clip
        height_ratio = height_inside / box_height

        # For x1, just make sure it's inside the image
        x1_valid = 0 <= x_min <= w

        return height_ratio >= threshold and x1_valid

    count_valid = sum(is_box_valid(box) for box in boxes)
    ratio = count_valid / len(boxes) if boxes else 0
    
    print('Normalizing' if ratio < threshold else 'Staying Normal Scale')
    return ratio < threshold