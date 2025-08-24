#very inefficient
#crazy usage of the gemini api as well

import cv2
import numpy as np
from PIL import Image
import pytesseract
from dataclasses import dataclass
from typing import List, Dict
import json
import logging


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from clients import Gemini


@dataclass
class FieldCandidate:
    """Represents a potential form field detected in the document"""
    x: int
    y: int
    width: int
    height: int
    field_type: str
    confidence: float
    nearby_text: str
    context: str
    visual_cues: list[str]


from pydantic import BaseModel , Field

class DetectedField(BaseModel):
    """Final field recommendation after AI analysis"""
    field_type: str
    bounding_box:list[int]= Field(examples= [100, 150, 600, 650], min_length=4, max_length= 4)
    confidence: int
    
    
    
from google.genai import types

def build_response_schema():
    return types.Schema(
        type="array",
        items=types.Schema(
            type="object",
            properties={
                "type": types.Schema(
                    type="string",
                    enum=["Text", "Date", "Signature"]
                ),
                "box_2d": types.Schema(
                    type="array",
                    items=types.Schema(type="integer"),
                    min_items=4,
                    max_items=4
                ),
                "confidence": types.Schema(
                    type="integer"
                )
            },
            required=["type", "box_2d", "confidence"]
        )
    )
    




from helper.image_mod import thresh_image

class FormFieldDetector:
    def __init__(self):
        self.client = Gemini().client
        
    def detect_visual_field_candidates(self, image: Image.Image) -> List[FieldCandidate]:
        """
        Detect potential form fields based on visual cues like lines, boxes, and whitespace
        """
        candidates = []
        

        img_array = np.array(image)
        # if len(img_array.shape) == 3:
        # gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        
        
        gray = thresh_image(img_array)

        # Detect horizontal lines (common in forms)
        horizontal_candidates = self._detect_horizontal_lines(gray)
        candidates.extend(horizontal_candidates)
        
        # Detect rectangular boxes
        box_candidates = self._detect_boxes(gray)
        candidates.extend(box_candidates)
        
        # Detect whitespace areas that might be fields
        whitespace_candidates = self._detect_whitespace_fields(gray)
        candidates.extend(whitespace_candidates)
        
        return candidates

    def _detect_horizontal_lines(self, gray_image: np.ndarray) -> List[FieldCandidate]:
        """Detect horizontal lines that might indicate text input fields"""
        candidates = []
        
        # Create horizontal kernel
        horizontal_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (40, 1))
        
        # Apply morphological operations
        detected_lines = cv2.morphologyEx(gray_image, cv2.MORPH_OPEN, horizontal_kernel, iterations=2)
        
        # Find contours
        contours, _ = cv2.findContours(detected_lines, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            
            # Filter based on size (typical form field dimensions)
            if 50 < w < 600 and 2 < h < 30:
                candidate = FieldCandidate(
                    x=x, y=y, width=w, height=h,
                    field_type='unknown',
                    confidence=0.6,
                    nearby_text='',
                    context='',
                    visual_cues=['horizontal_line']
                )
                candidates.append(candidate)
        
        return candidates

    def _detect_boxes(self, gray_image: np.ndarray) -> List[FieldCandidate]:
        """Detect rectangular boxes that might be form fields"""
        candidates = []
        
        # Edge detection
        edges = cv2.Canny(gray_image, 50, 150, apertureSize=3)
        
        # Find contours
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for contour in contours:
            # Approximate contour to polygon
            epsilon = 0.02 * cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, epsilon, True)
            
            # Check if it's roughly rectangular (4 corners)
            if len(approx) >= 4:
                x, y, w, h = cv2.boundingRect(contour)
                
                # Filter based on size
                if 20 < w < 400 and 15 < h < 100:
                    # Determine if it's more likely a checkbox or text field
                    aspect_ratio = w / h
                    if aspect_ratio < 2:  # Square-ish = checkbox
                        field_type = 'checkbox'
                        visual_cues = ['rectangular_box', 'checkbox_candidate']
                    else:  # Wide = text field
                        field_type = 'text'
                        visual_cues = ['rectangular_box', 'text_field_candidate']
                    
                    candidate = FieldCandidate(
                        x=x, y=y, width=w, height=h,
                        field_type=field_type,
                        confidence=0.7,
                        nearby_text='',
                        context='',
                        visual_cues=visual_cues
                    )
                    candidates.append(candidate)
        
        return candidates

    def _detect_whitespace_fields(self, gray_image: np.ndarray) -> List[FieldCandidate]:
        """Detect areas with significant whitespace that might be intended for input"""
        candidates = []
        
        # Invert image to make whitespace prominent
        inverted = cv2.bitwise_not(gray_image)
        
        # Apply morphological operations to connect whitespace
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        dilated = cv2.dilate(inverted, kernel, iterations=2)
        
        # Find contours
        contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            
            # Filter for reasonable field sizes
            if 100 < w < 500 and 20 < h < 80:
                candidate = FieldCandidate(
                    x=x, y=y, width=w, height=h,
                    field_type='unknown',
                    confidence=0.4,
                    nearby_text='',
                    context='',
                    visual_cues=['whitespace_area']
                )
                candidates.append(candidate)
        
        return candidates

    def extract_text_with_coordinates(self, image: Image.Image) -> list[dict]:
        """
        Extract text along with coordinate information using pytesseract
        """
        
        import os
        
        pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
        os.environ['TESSDATA_PREFIX'] = r"C:\Program Files\Tesseract-OCR\tessdata"
        
        # Get detailed OCR data
        data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
        
        text_elements = []
        for i in range(len(data['text'])):
            if int(data['conf'][i]) > 30:  # Confidence threshold, maybe 60 even
                if data['text'][i] not in [' ', '  ', '.', '']:
                    text_elements.append({
                        'text': data['text'][i].strip(),
                        'x': data['left'][i],
                        'y': data['top'][i],
                        'width': data['width'][i],
                        'height': data['height'][i],
                        'confidence': data['conf'][i]
                    })
        
        return [elem for elem in text_elements if elem['text']]
        

    def find_nearby_text(self, candidate: FieldCandidate, text_elements: list[dict], 
                        radius: int = 100) -> str:
        
        """Find text near a field candidate"""
        nearby_texts = []
        
        for text_elem in text_elements:
            # Calculate distance from field candidate
            text_center_x = text_elem['x'] + text_elem['width'] // 2
            text_center_y = text_elem['y'] + text_elem['height'] // 2
            field_center_x = candidate.x + candidate.width // 2
            field_center_y = candidate.y + candidate.height // 2
            
            distance = np.sqrt((text_center_x - field_center_x)**2 + 
                             (text_center_y - field_center_y)**2)
            
            if distance <= radius:
                nearby_texts.append((text_elem['text'], distance))
        
        # Sort by distance and return closest texts
        nearby_texts.sort(key=lambda x: x[1])
        return ' '.join([text for text, _ in nearby_texts[:5]])


    def classify_field_with_ai(self, candidates: list[FieldCandidate]) -> list[DetectedField]:
        batch_size = 50  # Start smaller - 100 is likely too many tokens
        all_fields = []
        
        try:
            
            for i in range(0, len(candidates), batch_size):
                size = min(len(candidates) - i, batch_size)
                
                batch = candidates[i:i + size]
                
                candidate_data = []
                for idx, candidate in enumerate(batch):
                    candidate_data.append({
                        "candidate_id": idx,
                        "visual_cues": candidate.visual_cues,
                        "nearby_text": candidate.nearby_text,
                        "context": candidate.context,
                        "dimensions": f"{candidate.width}x{candidate.height}",
                        "coordinates": {"x": candidate.x, "y": candidate.y},
                        "current_guess": candidate.field_type
                    })
                
                prompt = f"""
                Analyze these {len(batch)} form field candidates and classify each one.
                
                Candidates data:
                {json.dumps(candidate_data, indent=2)}
                
                For each candidate, determine:
                1. Most likely field type
                2. Appropriate field name  
                3. Confidence level (0-100)
                4. Additional properties
                
                Return results in the same order as the candidates.
                """
                
                response = self.client.models.generate_content(
                    model="gemini-2.0-flash",
                    contents= prompt,
                    config=types.GenerateContentConfig(
                        system_instruction="You are a form field analysis expert. Return valid JSON array with one result per candidate.",
                        response_mime_type="application/json",
                        response_schema=build_response_schema(),
                        temperature=0.3
                    )
                )
                
                batch_results = json.loads(response.text)
                
             
                for idx, result in enumerate(batch_results):
                    candidate = batch[idx]
                    detected_field = DetectedField(
                                field_type= result['type'],
                                bounding_box =result['box_2d'],
                                confidence=result['confidence']
                                )
                    all_fields.append(detected_field)
        
            return all_fields
        
        except Exception as e:
            logger.error(f"AI classification failed: {e}")
            raise e
        
        
    def process_document(self, image: Image.Image) -> list[DetectedField]:
        """
        Main processing pipeline: detect candidates and classify them
        """
        logger.info("Starting document processing...")
        
        # Step 1: Extract text with coordinates
        text_elements = self.extract_text_with_coordinates(image)
        logger.info(f"Extracted {len(text_elements)} text elements")
        
        # Step 2: Detect visual field candidates
        candidates = self.detect_visual_field_candidates(image)
        logger.info(f"Found {len(candidates)} field candidates")
        
        # Step 3: Enrich candidates with nearby text
        for candidate in candidates:
            candidate.nearby_text = self.find_nearby_text(candidate, text_elements)
            candidate.context = self._build_context(candidate, text_elements)
        
        # Step 4: Classify fields using AI
        
        detected_fields: list[DetectedField] = self.classify_field_with_ai(candidates)
        
        appropriate_fields = [f for f in detected_fields if f.confidence > 40]

    
        logger.info(f"Final result: {len(appropriate_fields)} fields detected")
        return appropriate_fields

    def _build_context(self, candidate: FieldCandidate, text_elements: List[Dict]) -> str:
        """Build broader context around the field"""
        # Get text from a larger area around the field
        extended_text = self.find_nearby_text(candidate, text_elements, radius=200)
        return extended_text


# Example usage and integration with your existing code
class FormProcessor:
    def __init__(self):
        self.detector = FormFieldDetector()
    
    def process_pdf_form(self, pdf_path_or_bytes) -> List[DetectedField]:
        """
        Process a PDF form and return detected fields
        Integrates with your existing pdf_to_image and text extraction functions
        """
        
        from parsing._convert_ import pdf_to_image
        images = pdf_to_image(pdf_path_or_bytes)
        
        all_fields = []
        for i, image in enumerate(images):
            logger.info(f"Processing page {i + 1}")
            
            # Detect fields on this page
            fields = self.detector.process_document(image)

            all_fields.extend(fields)
        
        return all_fields

# Example usage
if __name__ == "__main__":
    # Initialize with your DeepSeek API key
    processor = FormProcessor()
    
    # Process a PDF form
    pdf_path = r"C:\Users\Admin\Downloads\SAMPLE Document unsigned.pdf"
    detected_fields = processor.process_pdf_form(pdf_path)
    
    # Print results
    for field in detected_fields:
        print(f"Type: {field.field_type}")
        print(f"Coordinates: {field.bounding_box}")
        print(f"Confidence: {field.confidence}")
        print("-" * 50)