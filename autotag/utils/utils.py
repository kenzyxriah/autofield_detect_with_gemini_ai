import cv2, numpy as np

from PIL import Image
from io import BytesIO

def pil_to_bytes(pil_img: Image.Image, format: str = "JPEG") -> bytes:
    buffer = BytesIO()
    pil_img.save(buffer, format=format)
    return buffer.getvalue()

def img_from_bytes(img: Image.Image):
    img_bytes = pil_to_bytes(img, format="JPEG")
    nparr = np.frombuffer(img_bytes, np.uint8)
    imgi = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    imgi = cv2.cvtColor(imgi, cv2.COLOR_BGR2RGB)
    
    return img_bytes, imgi

from PyPDF2 import PdfReader, PdfWriter
from io import BytesIO

def split_pdf_to_page_bytes(pdf_bytes: bytes) -> list[bytes]:
    reader = PdfReader(BytesIO(pdf_bytes))
    output_pages = []

    for page in reader.pages:
        writer = PdfWriter()
        writer.add_page(page)

        buf = BytesIO()
        writer.write(buf)
        output_pages.append(buf.getvalue())

    return output_pages