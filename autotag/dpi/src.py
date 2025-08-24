import subprocess, re, os
from typing import Optional
from pydantic import BaseModel
from collections import defaultdict
from PyPDF2 import PdfReader
from io import BytesIO


class ImageInfo(BaseModel):
    page: int
    image_num: int
    image_type: str
    width: int
    height: int
    color: str
    components: int
    bits_per_component: int
    encoding: str
    interpolation: str
    object_id: int
    x_dpi: Optional[int]
    y_dpi: Optional[int]
    size_kb: Optional[float] = None


class PDFImageAnalyzer:
    def __init__(self):
        self.check_pdfimages_available()
    
    def check_pdfimages_available(self):
        """Check if pdfimages command is available"""
        try:
            subprocess.run(['pdfimages', '-v'], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            raise RuntimeError("pdfimages command not found. Please install poppler-utils.")
    
    
    
    def _extract_image_info(self, pdf_path: str) -> list[ImageInfo]:
        """Extract image information using pdfimages"""
        try:
            result = subprocess.run(
                ['pdfimages', '-list', pdf_path], 
                capture_output=True, 
                text=True, 
                check=True
            )
            
            return self._parse_pdfimages_output(result.stdout)
            
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Error running pdfimages: {e}")
    
    def _parse_pdfimages_output(self, output: str) -> list[ImageInfo]:
        """Parse the output from pdfimages -list command"""
        images = []
        lines = output.strip().split('\n')
        
        # Find the header line and data start
        data_start = 0
        for i, line in enumerate(lines):
            if 'page' in line.lower() and 'x-ppi' in line.lower():
                data_start = i + 2  # Skip header and separator line
                break
        
        # Parse each image line
        for line in lines[data_start:]:
            if line.strip() and not line.startswith('-'):
                image_info = self._parse_image_line(line)
                if image_info:
                    images.append(image_info)
        
        return images
    
    def _parse_image_line(self, line: str) -> ImageInfo:
        
        """Parse a single line of pdfimages output"""
        try:
            # Split by whitespace and handle varying column widths
            parts = re.split(r'\s+', line.strip())
            
            if len(parts) < 12:
                return None
            
            # Extract values with error handling
            page = int(parts[0])
            image_num = int(parts[1])
            image_type = parts[2]
            width = int(parts[3])
            height = int(parts[4])
            color = parts[5]
            components = int(parts[6])
            bits_per_component = int(parts[7])
            encoding = parts[8]
            interpolation = parts[9]
            object_id = int(parts[10])
            
            # Handle DPI values (might be '-' for undefined)
            x_dpi = int(parts[11]) if parts[11] != '-' else None
            y_dpi = int(parts[12]) if len(parts) > 12 and parts[12] != '-' else x_dpi
            
            return ImageInfo(
                page=page,
                image_num=image_num,
                image_type=image_type,
                width=width,
                height=height,
                color=color,
                components=components,
                bits_per_component=bits_per_component,
                encoding=encoding,
                interpolation=interpolation,
                object_id=object_id,
                x_dpi=x_dpi,
                y_dpi=y_dpi
            )
            
        except (ValueError, IndexError) as e:
            print(f"Error parsing line: {line} - {e}")
            return 
    
    
    def get_pdf_page_count(self, arg: str|bytes) -> int:
        
        """Get the total number of pages in the PDF """
        
        
        try:
            if isinstance(arg, str):
                reader = PdfReader(arg)
            else:
                reader = PdfReader(BytesIO(arg))
                
            return len(reader.pages)
        except Exception:
            return 0


    def get_arrays(self, pdf_path: str):
        
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        images = self._extract_image_info(pdf_path)
        total_pages: int = self.get_pdf_page_count(pdf_path)
        
        dpi_by_page = defaultdict(list)

        for img in images:
            avg_dpi = (img.x_dpi + img.y_dpi) / 2
            dpi_by_page[f'page {img.page}'].append(avg_dpi)


        dpi_summary = {}
        for page_num in range(1, total_pages + 1):
            page_key = f'page {page_num}'
            if page_key in dpi_by_page:
                
                dpis = dpi_by_page[page_key]
                dpi_summary[page_key] = [min(dpis), max(dpis)]
            else:

                dpi_summary[page_key] = [150, 150]

        # Calculate averages for all pages
        averages = [
                    (avg if avg >= 150 else ((avg * 2) * 2 if avg * 2 < 100 else avg * 2))
                    for i in dpi_summary.values()
                    for avg in [sum(i) / len(i)]
                ]
        
        return dpi_summary, averages
    
    
import tempfile
import os

class PDFBytesAnalyzer(PDFImageAnalyzer):
    
    def __init__(self):
        super().__init__()  

    def analyze_pdf_bytes(self, pdf_bytes: bytes)-> tuple[dict, list[float]]:
        """
        Analyze PDF bytes and extract detailed image DPI information
        
        Args:
            pdf_bytes: PDF file content as bytes
            
        Returns:
        Tuple of (dpi_summary, averages)
        """
        
        # Create a temporary file
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as temp_file:
            temp_file.write(pdf_bytes)
            temp_path = temp_file.name
        
        try:
            return self.get_arrays(temp_path)
        
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)


analyzer = PDFBytesAnalyzer()