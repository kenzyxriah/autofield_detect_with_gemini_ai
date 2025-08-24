import matplotlib.pyplot as plt, cv2

def visualize(box, img):
    for item in box:
        box = item["box_2d"]
        field_type = item["type"]
    
        x1, y1 = box[1], box[0]
        x2, y2 = box[3], box[2]
        
        color = (0, 255, 0)  # Green box
        text_color = (255, 0, 0)  # Black text
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.5
        thickness = 1

        cv2.rectangle(img, (x1, y1), (x2, y2), color=color, thickness=2)


        text_size = cv2.getTextSize(field_type, font, font_scale, thickness)[0]
        text_x = x1
        text_y = y1 - 5 if y1 - 5 > 10 else y1 + text_size[1] + 5

        cv2.putText(img, field_type, (text_x, text_y), font, font_scale, text_color, thickness, cv2.LINE_AA)


    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    plt.figure(figsize=(12, 10))
    plt.imshow(img_rgb)
    