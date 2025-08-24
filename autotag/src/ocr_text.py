import cv2, numpy as np, pytesseract, os, json
from google.genai import types

import sys
sys.path.append(r'C:\Users\Admin\Documents\flowmono')

from helper.image_mod import thresh_image
from autotag.utils import build_response_schema


from parsing import parse # You'd have to use your own parser here

from clients import Gemini


client = Gemini().client


def bounding_box_per_text(arg: bytes):
    
    pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
    os.environ['TESSDATA_PREFIX'] = r"C:\Program Files\Tesseract-OCR\tessdata"
    
    # create image back from its bytes
    nparr = np.frombuffer(arg, np.uint8)
    img1_ = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    image = thresh_image(img1_)


    ocr_data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)

    texts = []
    for i in range(len(ocr_data['text'])):
        if int(ocr_data['conf'][i]) > 60:  # confidence threshold
            text = ocr_data['text'][i]
            if text not in [' ', '  ', '.', '']:
                x, y, w, h = (ocr_data['left'][i], ocr_data['top'][i], 
                            ocr_data['width'][i], ocr_data['height'][i])
                texts.append({"Detected": text, 'box_2d': [y, x, y+h, x+w]})
            
    return str(texts)



def gemini_get_bounding(img: bytes)-> list[dict]:
    
# our converted pdf page to image will always be a jpeg format

    extracted = bounding_box_per_text(img)
    sys_prompt = parse(r'C:\Users\Admin\Documents\flowmono\prompts\autoidentifier.txt')
    
    img_part = types.Part.from_bytes(data=img, mime_type="image/jpeg")
    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=[
            img_part,
            extracted,
            # sys_prompt
            f'{sys_prompt}. Here is the OCR of the texts: {extracted}'
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema= build_response_schema(),
            temperature=0.2,
            top_p= 0.9
        )
    )

    return json.loads(response.text)