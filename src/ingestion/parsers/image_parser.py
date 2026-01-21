"""
Image parser with OCR capability.
Extracts text from images using Tesseract OCR.
"""
from typing import Dict, Any
from pathlib import Path
from loguru import logger

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    logger.warning("Pillow not available")

try:
    import pytesseract
    PYTESSERACT_AVAILABLE = True
except ImportError:
    PYTESSERACT_AVAILABLE = False
    logger.warning("pytesseract not available")


class ImageParser:
    """Parser for image files with OCR."""
    
    def __init__(self):
        """Initialize image parser."""
        if not PIL_AVAILABLE:
            raise RuntimeError("Pillow is not installed. Install with: pip install Pillow")
        
        if not PYTESSERACT_AVAILABLE:
            logger.warning("pytesseract not installed. OCR will not work.")
    
    def parse(self, file_path: str) -> Dict[str, Any]:
        """Parse image file and extract text using OCR.
        
        Args:
            file_path: Path to image file
            
        Returns:
            Dictionary with extracted text and metadata
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        if file_path.suffix.lower() not in ['.png', '.jpg', '.jpeg', '.bmp', '.tiff']:
            raise ValueError(f"Not a supported image file: {file_path}")
        
        try:
            return self._parse_image(file_path)
        except Exception as e:
            logger.error(f"Failed to parse image {file_path}: {e}")
            raise
    
    def _parse_image(self, file_path: Path) -> Dict[str, Any]:
        """Parse image file with OCR.
        
        Args:
            file_path: Path to image
            
        Returns:
            Parsed content and metadata
        """
        # Open image
        image = Image.open(file_path)
        
        # Extract metadata
        metadata = {
            'source': file_path.name,
            'file_type': file_path.suffix,
            'file_path': str(file_path),
            'image_size': image.size,
            'image_mode': image.mode,
        }
        
        # Extract EXIF data if available
        try:
            exif_data = image._getexif()
            if exif_data:
                metadata['has_exif'] = True
        except:
            pass
        
        # Perform OCR if available
        text = ""
        if PYTESSERACT_AVAILABLE:
            try:
                text = pytesseract.image_to_string(image)
                metadata['ocr_performed'] = True
            except Exception as e:
                logger.warning(f"OCR failed for {file_path}: {e}")
                metadata['ocr_performed'] = False
                metadata['ocr_error'] = str(e)
        else:
            logger.warning("Tesseract OCR not available. Please install tesseract-ocr on your system.")
            text = f"[Image: {file_path.name}]\nOCR not available. Install tesseract-ocr to extract text from images."
            metadata['ocr_performed'] = False
        
        return {
            'text': text.strip() if text else "",
            'metadata': metadata
        }


def parse_image_file(file_path: str) -> Dict[str, Any]:
    """Convenience function to parse image file.
    
    Args:
        file_path: Path to image file
        
    Returns:
        Parsed content and metadata
    """
    parser = ImageParser()
    return parser.parse(file_path)
