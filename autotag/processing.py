import sys
sys.path.append(r'C:\Users\Admin\Documents\flowmono')


import  numpy as np
from PIL import Image
from autotag.src.ocr_text import gemini_get_bounding
from autotag.src.scaling import normalize_and_scale_boxes, should_normalize

from autotag.utils import (img_from_bytes,
                           visualize,
                           split_pdf_to_page_bytes)

        
from pdf2image import  convert_from_bytes	

def process(*, arg: Image.Image,
            plot: bool = False)-> tuple[list[dict], int, int]:
    
    
    img_bytes: bytes = img_from_bytes(img = arg)[0]
    img: np.ndarray = img_from_bytes(img = arg)[1]
    
    # get gemini bounding box
    boxes = gemini_get_bounding(img_bytes)
    
    shape = img.shape 
    print(f'Height: {shape[0]}\nWidth : {shape[1]}')
    
    norm = normalize_and_scale_boxes(boxes, shape) if should_normalize(boxes, shape, threshold=0.6) else boxes
    
    if plot:
    
        copy = img.copy()
        visualize(box = norm, img = copy)
    
    return norm, shape[0], shape[1]
    
    

from autotag.dpi import pdf_bytes_analyzer


async def all_process(pdf_bytes: bytes): 
    
    _, avgs = pdf_bytes_analyzer.analyze_pdf_bytes(pdf_bytes)

    pages = split_pdf_to_page_bytes(pdf_bytes)
    
    
    all_info: list[dict] = []  
    for dpi, page in zip(avgs, pages):
        print(dpi)
        img = convert_from_bytes(page, dpi=dpi, poppler_path=r'C:\Users\Admin\Documents\poppler-24.08.0\Library\bin')[0]
  
        bounding_box, height, width = process(arg = img, plot = True)
        all_info.append({
                            'pageDimension': {'width': width, 'height': height},
                            'controls': bounding_box
                        })

    return all_info


# if __name__ == '__main__':
#     import asyncio
#     path: str = r'C:\Users\Admin\Downloads\SAMPLE Document unsigned.pdf'
    
#     with open(path, 'rb') as f:
#         pdf_bytes = f.read()
#     print(asyncio.run(all_process(pdf_bytes)))


    
    