import logging
import sys
from datetime import datetime
import os
from pathlib import Path
import uvicorn
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import cv2
import numpy as np
import pytesseract
import re
from typing import List, Dict, Any, Optional
import io
from PIL import Image
import json
import os
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# Configure logging at the top
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('backend.log')
    ]
)

# Create logger
logger = logging.getLogger(__name__)

# Set specific loggers to DEBUG level
logging.getLogger("uvicorn.error").setLevel(logging.INFO)
logging.getLogger("uvicorn.access").setLevel(logging.INFO)

# Load environment variables
load_dotenv()

# Import our new modules
from llm_analysis import GrafanaAnalysisLLM, MarkdownReportGenerator, WidgetData
from multi_widget_detector import MultiWidgetDetector, ExtractedWidget, WidgetRegion
from excel_export import ExcelReportGenerator, _normalize_category
from email_notification import EmailNotificationService, EmailRecipient
from structured_data_processor import StructuredDataProcessor, StructuredWidget, StructuredDataResult
from dataclasses import asdict

app = FastAPI(title="Grafana Screenshot OCR & LLM Analysis API", version="2.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React app origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create reports directory
REPORTS_DIR = Path("./reports")
REPORTS_DIR.mkdir(exist_ok=True)

class GrafanaOCR:
    """
    OCR processor for Grafana widgets with improved text recognition
    """
    
    def __init__(self, confidence_threshold=30):
        """Initialize with OCR confidence threshold"""
        self.confidence_threshold = confidence_threshold
        self.ocr_tool = pytesseract.pytesseract
        self.ocr_tool.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
        
    def extract_text_with_confidence(self, image: np.ndarray) -> str:
        """Extract text from image with confidence filtering"""
        # Use multiple OCR configurations to improve recognition
        configs = [
            '--psm 11 --oem 3',  # Sparse text with OSD
            '--psm 6 --oem 3',   # Assume a single uniform block of text
            '--psm 4 --oem 3'    # Assume a single column of text
        ]
        
        results = []
        for config in configs:
            try:
                ocr_data = pytesseract.image_to_data(
                    image, 
                    config=config, 
                    output_type=pytesseract.Output.DICT
                )
                
                # Filter by confidence and build text
                text_parts = []
                for i in range(len(ocr_data['text'])):
                    conf = int(ocr_data['conf'][i])
                    text = ocr_data['text'][i].strip()
                    
                    if conf >= self.confidence_threshold and text:
                        text_parts.append(text)
                
                if text_parts:
                    results.append(" ".join(text_parts))
            except Exception:
                continue
                
        # Use the result with the most text
        if results:
            return max(results, key=len)
        return ""
    
    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """Enhanced preprocessing to improve OCR accuracy"""
        # Resize if image is too small
        h, w = image.shape[:2]
        if h < 300 or w < 300:
            scale = max(1, 300/h, 300/w)
            image = cv2.resize(image, (0, 0), fx=scale, fy=scale)
        
        # Convert to grayscale
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        # Apply adaptive thresholding
        thresh = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY, 11, 2
        )
        
        # Denoise
        denoised = cv2.fastNlMeansDenoising(thresh, None, 10, 7, 21)
        
        # Try inverting the image to handle light text on dark backgrounds
        if self._should_invert(gray):
            denoised = cv2.bitwise_not(denoised)
            
        return denoised
    
    def _should_invert(self, gray_img):
        """Check if image likely has light text on dark background"""
        # Calculate average brightness
        avg_brightness = np.mean(gray_img)
        return avg_brightness < 127  # Dark background
    
    def extract_widget_title(self, ocr_text: str) -> str:
        """Extract widget title from OCR text using improved algorithm"""
        # Look for common title patterns
        if not ocr_text:
            return "Unknown Widget"
            
        # Try to find a title at the start of the text
        lines = ocr_text.split('\n')
        if lines and len(lines[0]) > 2 and len(lines[0]) < 50:
            # Check if first line doesn't contain numbers with units
            if not re.search(r'\d+\s*[%GMKBmbpsgtc/]', lines[0]):
                return lines[0].strip()
        
        # Look for typical widget title formats
        title_patterns = [
            r'([A-Z][A-Za-z\s]{2,25}):',  # Title followed by colon
            r'([A-Z][A-Za-z\s]{2,25}) \d',  # Title followed by number
            r'([A-Z][A-Za-z\s/]{2,25}) \(',  # Title followed by parenthesis
            r'([A-Z][A-Za-z\s-]{2,30})$'  # Title at end of line
        ]
        
        for pattern in title_patterns:
            match = re.search(pattern, ocr_text)
            if match:
                return match.group(1).strip()
        
        # If no pattern matches, return first non-empty line under 50 chars
        for line in lines:
            line = line.strip()
            if line and len(line) < 50:
                return line
                
        return "Unknown Widget"
    
    def process_screenshot(self, image_bytes: bytes, category: str) -> Dict[str, Any]:
        """Process a single screenshot and extract widget information"""
        try:
            # Convert bytes to image
            image = Image.open(io.BytesIO(image_bytes))
            image_np = np.array(image)
            
            # Preprocess image
            processed = self.preprocess_image(image_np)
            
            # Extract text
            raw_text = self.extract_text_with_confidence(processed)
            
            # Extract structured information
            widget_title = self.extract_widget_title(raw_text)
            numeric_values = self.extract_numeric_values(raw_text)
            trend = self.detect_trends(raw_text)
            spike_time = self.extract_time_info(raw_text)
            
            return {
                "widget_name": widget_title,
                "category": category,
                "min": numeric_values.get("min", ""),
                "max": numeric_values.get("max", ""),
                "current": numeric_values.get("current", ""),
                "trend": trend,
                "spike_time": spike_time,
                "comments": "",
                "raw_text": raw_text,  # Include for debugging
                "extracted_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error processing screenshot: {e}")
            return {
                "widget_name": "Error",
                "category": category,
                "min": "",
                "max": "",
                "current": "",
                "trend": "Unknown",
                "spike_time": "",
                "comments": f"Processing error: {str(e)}",
                "raw_text": "",
                "extracted_at": datetime.now().isoformat()
            }

# Initialize processors
ocr_processor = GrafanaOCR()
multi_widget_detector = MultiWidgetDetector(use_google_vision=True, use_vision_llm=True)
llm_analyzer = GrafanaAnalysisLLM()
report_generator = MarkdownReportGenerator()
excel_generator = ExcelReportGenerator()
email_service = EmailNotificationService()

@app.post("/upload/")
async def upload_screenshots(
    infra_screenshot: UploadFile = File(...),
    system_screenshot: UploadFile = File(None),
    date: str = Form(...),
    enable_llm_analysis: bool = Form(True),
    enable_multi_widget: bool = Form(True),
    background_tasks: BackgroundTasks = None
):
    logger.info("="*60)
    logger.info("UPLOAD ENDPOINT CALLED")
    logger.info("="*60)
    logger.info(f"Date: {date}")
    logger.info(f"LLM Analysis: {enable_llm_analysis}")
    logger.info(f"Multi-widget: {enable_multi_widget}")
    logger.info(f"Infra file: {infra_screenshot.filename}")
    logger.info(f"System file: {system_screenshot.filename if system_screenshot else 'None'}")
    try:
        # Process infrastructure screenshot
        infra_content = await infra_screenshot.read()
        infra_img = cv2.imdecode(np.frombuffer(infra_content, np.uint8), cv2.IMREAD_COLOR)
        # Process system screenshot if provided
        system_img = None
        if system_screenshot:
            system_content = await system_screenshot.read()
            system_img = cv2.imdecode(np.frombuffer(system_content, np.uint8), cv2.IMREAD_COLOR)
        # Extract widget data
        all_widgets = []
        processing_results = {}
        if enable_multi_widget:
            detector = MultiWidgetDetector({
                "min_widget_area": 1500,  # Lowered from 2000 to detect smaller widgets
                "min_aspect_ratio": 0.1,  # More permissive aspect ratio
                "max_aspect_ratio": 10.0,  # More permissive aspect ratio
                "edge_detection_threshold1": 40,
                "edge_detection_threshold2": 130,
                "min_contour_area": 3000,  # Lowered from 8000 to detect smaller widgets
                "ocr_confidence_threshold": 60,  # Keep high for quality text
                "dilation_iterations": 1
            }, use_google_vision=True, use_vision_llm=True)
            # Process infrastructure screenshot
            try:
                logger.info("Processing infrastructure screenshot for widget detection...")
                infra_widgets = detector.process_screenshot(infra_img, "Infrastructure")
                logger.info(f"Infrastructure processing completed. Found {len(infra_widgets)} widgets.")
                for i, widget in enumerate(infra_widgets[:5]):  # Log first 5 for debugging
                    logger.info(f"  Infra Widget {i+1}: {widget.widget_name} - Value: {widget.current_value}")
            except Exception as e:
                logger.error(f"Infra widget extraction error: {e}")
                infra_widgets = []
            logger.info(f"Extracted {len(infra_widgets)} widgets from infrastructure screenshot")
            all_widgets.extend(infra_widgets)
            processing_results["infrastructure"] = {
                "widgets_detected": len(infra_widgets),
                "widgets_with_data": len([w for w in infra_widgets if w.current_value])
            }
            # Process system screenshot if provided
            if system_img is not None:
                try:
                    logger.info("Processing system screenshot for widget detection...")
                    system_widgets = detector.process_screenshot(system_img, "System")
                    logger.info(f"System processing completed. Found {len(system_widgets)} widgets.")
                    for i, widget in enumerate(system_widgets[:5]):  # Log first 5 for debugging
                        logger.info(f"  System Widget {i+1}: {widget.widget_name} - Value: {widget.current_value}")
                except Exception as e:
                    logger.error(f"System widget extraction error: {e}")
                    system_widgets = []
                logger.info(f"Extracted {len(system_widgets)} widgets from system screenshot")
                all_widgets.extend(system_widgets)
                processing_results["system"] = {
                    "widgets_detected": len(system_widgets),
                    "widgets_with_data": len([w for w in system_widgets if w.current_value])
                }
            # Debug widgets extracted
            for idx, widget in enumerate(all_widgets):
                logger.info(f"Widget {idx+1}: {widget.widget_name} - {widget.category} - {widget.current_value}")
                # Detailed debug for value extraction
                logger.debug(f"  Raw OCR Text: {getattr(widget, 'raw_text', '')}")
                logger.debug(f"    Extracted min: {getattr(widget, 'min_value', '')} | max: {getattr(widget, 'max_value', '')} | current: {getattr(widget, 'current_value', '')}")
        # LLM analysis and report generation
        analysis_result = {"success": True, "analysis": {}}
        if enable_llm_analysis:
            try:
                analysis_result = llm_analyzer.analyze_widgets(all_widgets)
            except Exception as e:
                logger.error(f"LLM analysis error: {e}")
                analysis_result = {"success": False, "error": str(e), "analysis": {}}
        # Fallback: Set category for infra widgets if missing or ambiguous
        for widget in all_widgets:
            if hasattr(widget, 'region') and hasattr(widget.region, 'x'):
                # Heuristic: if widget.region.x is from infra_img (first batch), set category if missing
                if widget.category is None or _normalize_category(widget.category) not in ['infrastructure', 'system']:
                    widget.category = 'infrastructure'
        # Debug logging: print all widget names and categories before Excel generation
        logger.info('Widget summary before Excel generation:')
        for idx, widget in enumerate(all_widgets):
            logger.info(f"Widget {idx+1}: {getattr(widget, 'widget_name', '')} | Category: {getattr(widget, 'category', '')}")
        
        # Generate Excel report using Structured Data First Approach
        excel_file = None
        try:
            logger.info("Using Structured Data First Approach for Excel generation")
            
            # Initialize structured data processor
            structured_processor = StructuredDataProcessor()
            
            # Convert WidgetData objects to StructuredWidget objects
            structured_widgets = []
            infra_count = 0
            system_count = 0
            
            for widget in all_widgets:
                # Create structured widget from WidgetData with all required parameters
                # Use the structured data processor to convert widgets properly
                try:
                    # Create a default WidgetRegion if not present
                    # Create a default region for widgets without region info
                    default_region = WidgetRegion(
                        x=0, y=0, width=300, height=150, area=45000, confidence=0.85
                    )
                    
                    # Use the processor's conversion method instead of direct instantiation
                    extracted_widget = ExtractedWidget(
                        widget_name=getattr(widget, 'widget_name', 'Unknown Widget'),
                        category=getattr(widget, 'category', 'Unknown'),
                        min_value=getattr(widget, 'min_value', 'N/A'),
                        max_value=getattr(widget, 'max_value', 'N/A'),
                        current_value=getattr(widget, 'current_value', 'N/A'),
                        trend=getattr(widget, 'trend', 'Unknown'),
                        spike_time=getattr(widget, 'spike_time', ''),
                        comments=getattr(widget, 'comments', ''),
                        raw_text=getattr(widget, 'raw_text', ''),
                        confidence=0.85,
                        region=default_region,  # Use default region instead of None
                        extracted_at=getattr(widget, 'extracted_at', datetime.now().isoformat())
                    )
                    
                    # Determine dashboard type
                    dashboard_type = 'infrastructure' if _normalize_category(getattr(widget, 'category', '')) == 'infrastructure' else 'system'
                    
                    # Convert using processor method
                    structured_widgets_batch = structured_processor._convert_to_structured_widgets([extracted_widget], dashboard_type)
                    if structured_widgets_batch:
                        structured_widgets.extend(structured_widgets_batch)
                        
                        # Count widgets by type
                        for sw in structured_widgets_batch:
                            if sw.dashboard_type == 'infrastructure':
                                infra_count += 1
                            else:
                                system_count += 1
                except Exception as widget_error:
                    logger.error(f"Error converting widget {getattr(widget, 'widget_name', 'Unknown')}: {widget_error}")
                    continue
            
            logger.info(f"Converted {len(structured_widgets)} widgets: {infra_count} infrastructure, {system_count} system")
            
            # Save structured data to JSON file (like the demo file)
            try:
                from structured_data_processor import StructuredDataResult
                
                # Create structured data result
                structured_data_result = StructuredDataResult(
                    timestamp=datetime.now().isoformat(),
                    processing_method="screenshot_upload_structured_data_first",
                    total_widgets=len(structured_widgets),
                    infrastructure_widgets=[w for w in structured_widgets if w.dashboard_type == 'infrastructure'],
                    system_widgets=[w for w in structured_widgets if w.dashboard_type == 'system'],
                    summary_stats={
                        "total_widgets": len(structured_widgets),
                        "infrastructure_count": infra_count,
                        "system_count": system_count,
                        "status_breakdown": {
                            "Critical": len([w for w in structured_widgets if w.status == 'Critical']),
                            "Warning": len([w for w in structured_widgets if w.status == 'Warning']),
                            "Info": len([w for w in structured_widgets if w.status == 'Info']),
                            "OK": len([w for w in structured_widgets if w.status == 'OK'])
                        },
                        "critical_widgets": [w.widget_name for w in structured_widgets if w.status == 'Critical'],
                        "warning_widgets": [w.widget_name for w in structured_widgets if w.status == 'Warning']
                    },
                    processing_metadata={
                        "demo_mode": False,
                        "processing_duration": 2.0,  # Estimate
                        "validation_enabled": True,
                        "extraction_method": "screenshot_upload_structured_data_first"
                    }
                )
                
                # Save structured data to JSON file
                structured_data_filename = f"structured_data_upload_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                structured_data_filepath = os.path.join("./reports", structured_data_filename)
                
                # Convert to dict for JSON serialization
                structured_data_dict = asdict(structured_data_result)
                
                with open(structured_data_filepath, 'w', encoding='utf-8') as f:
                    json.dump(structured_data_dict, f, indent=2, ensure_ascii=False)
                
                logger.info(f"Structured data saved to: {structured_data_filepath}")
                
            except Exception as save_error:
                logger.error(f"Error saving structured data file: {save_error}")
            
            # Generate Excel using structured approach
            excel_file = excel_generator.generate_excel_from_structured_data(
                structured_widgets, 
                infra_count=infra_count, 
                system_count=system_count
            )
            
            logger.info(f"Structured Excel report generated: {excel_file}")
            
        except Exception as e:
            logger.error(f"Structured Excel generation error: {e}")
            import traceback
            logger.error(traceback.format_exc())
            excel_file = None
        # Save Excel file path for download
        excel_filename = os.path.basename(excel_file) if excel_file else None
        excel_download_url = f"/download/{excel_filename}" if excel_filename else None
        # Send email in background
        if excel_file:
            if background_tasks is not None:
                background_tasks.add_task(email_service.send_analysis_report, analysis_result, all_widgets, excel_file)
            else:
                # fallback: send synchronously (should not block in production)
                email_service.send_analysis_report(analysis_result, all_widgets, excel_file)
        # Return JSON response
        return JSONResponse({
            "success": True if excel_file else False,
            "excel_download_url": excel_download_url,
            "processing_results": processing_results,
            "error": None if excel_file else "Excel report generation failed"
        })
    except Exception as e:
        logger.error(f"Error in upload_screenshots: {e}")
        return JSONResponse({
            "success": False,
            "excel_download_url": None,
            "processing_results": {},
            "error": str(e)
        }, status_code=500)

# Add a download endpoint for Excel files if not present
@app.get("/download/{filename}")
def download_excel(filename: str):
    file_path = os.path.join("./reports", filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(file_path, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", filename=filename)
