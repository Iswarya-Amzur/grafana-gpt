import cv2
import numpy as np
import pytesseract
from PIL import Image
import re
from typing import Dict, List, Tuple, Any
import json
from dataclasses import dataclass, asdict
from datetime import datetime
import os

@dataclass
class WidgetRegion:
    x: int
    y: int
    width: int
    height: int
    area: int
    confidence: float = 0.0

@dataclass
class ExtractedWidget:
    widget_name: str
    category: str
    min_value: str
    max_value: str
    current_value: str
    trend: str
    spike_time: str
    comments: str
    raw_text: str
    confidence: float
    region: WidgetRegion
    extracted_at: str

class MultiWidgetDetector:
    """
    Advanced widget detector for processing multiple widgets from Grafana screenshots
    """
    
    def __init__(self, config=None, use_google_vision=False, use_vision_llm=False):
        """Initialize with custom config or defaults"""
        self.config = config or {
            # Lower these thresholds to detect more widgets
            "min_widget_area": int(os.getenv("OCR_MIN_WIDGET_AREA", "5000")),  # Increased for better quality
            "min_aspect_ratio": 0.3,  # More restrictive for better widget detection
            "max_aspect_ratio": 4.0,  # More restrictive for better widget detection
            "edge_detection_threshold1": 50,
            "edge_detection_threshold2": 150,
            "dilation_iterations": 2,
            "min_contour_area": 15000,  # Increased for better quality widgets
            "merge_distance_threshold": 50,
            "ocr_confidence_threshold": int(os.getenv("OCR_CONFIDENCE_THRESHOLD", "60"))  # Much higher threshold for better text
        }
        
        # Initialize OCR tool with better config
        self.ocr_tool = pytesseract.pytesseract
        self.ocr_tool.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
        
        # Enhanced OCR configuration for better text recognition
        self.ocr_config = '--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.%/()[]{}:;,+- '
        
        # Initialize GrafanaOCR helper
        # self.grafana_ocr = GrafanaOCR(self.config["ocr_confidence_threshold"])
        self.widget_categories = [
            "infrastructure", "system", "network", "storage", "database", "os", "infra", "sys"
        ]
        self.value_patterns = {
            "percent": r"(\d+(?:\.\d+)?)\s*%",
            "gb": r"(\d+(?:\.\d+)?)\s*GB",
            "mb": r"(\d+(?:\.\d+)?)\s*MB",
            "kb": r"(\d+(?:\.\d+)?)\s*KB",
            "tb": r"(\d+(?:\.\d+)?)\s*TB",
            "bps": r"(\d+(?:\.\d+)?)\s*(bps|Kbps|Mbps|Gbps)",
            "ms": r"(\d+(?:\.\d+)?)\s*ms",
            "s": r"(\d+(?:\.\d+)?)\s*s",
            "reqs": r"(\d+(?:\.\d+)?)\s*(req/s|rps|ops/s|tx/s|rx/s)",
            "count": r"(\d+)",
            "float": r"(\d+\.\d+)",
            "int": r"(\d+)"
        }
        self.trend_keywords = {
            "Spiking": ["spike", "spiking", "sudden rise", "jump", "peak"],
            "Falling": ["fall", "falling", "drop", "decrease", "decline", "down"],
            "Rising": ["rise", "rising", "increase", "up", "growth"],
            "Stable": ["stable", "steady", "unchanged", "flat", "no change"],
            "Critical": ["critical", "alert", "danger", "urgent", "fail"]
        }
        # Allow switching to Google Vision OCR or Vision LLM
        self.use_google_vision = use_google_vision
        self.use_vision_llm = use_vision_llm

    def _google_vision_ocr(self, image_np):
        """Extract text using Google Cloud Vision OCR"""
        try:
            from google.cloud import vision
            import os
            import io
            import json
            
            # Set credentials explicitly
            os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'd:\\grafanavscode\\backend\\service-account-key.json'
            
            # Debug: Show which project we're using
            with open('d:\\grafanavscode\\backend\\service-account-key.json', 'r') as f:
                key_data = json.load(f)
                print(f"Using Google Cloud project: {key_data.get('project_id')}")
            
            client = vision.ImageAnnotatorClient()
            success, encoded_image = cv2.imencode('.png', image_np)
            if not success:
                return ""
            content = encoded_image.tobytes()
            image = vision.Image(content=content)
            response = client.text_detection(image=image)
            
            # Check for errors in the response
            if response.error.message:
                print(f"Google Vision API error: {response.error.message}")
                return ""
                
            texts = response.text_annotations
            if texts:
                return texts[0].description  # Full detected text
            return ""
        except Exception as e:
            # Common error: API not enabled
            if "SERVICE_DISABLED" in str(e) or "vision.googleapis.com" in str(e):
                print("Google Vision API is not enabled. Please enable it at: https://console.cloud.google.com/apis/library/vision.googleapis.com")
            else:
                print(f"Google Vision OCR failed: {e}")
            return ""
    
    def _process_screenshot_with_vision_llm(self, image: np.ndarray, category: str = "System") -> List[ExtractedWidget]:
        """
        Process entire screenshot using Vision LLM (GPT-4 Vision or Gemini Vision)
        Instead of OCR + text processing, directly analyze the image
        """
        try:
            # Convert image to base64 for API
            image_base64 = self._image_to_base64(image)
            
            # Choose LLM provider based on environment
            openai_api_key = os.getenv("OPENAI_API_KEY", "")
            gemini_api_key = os.getenv("GEMINI_API_KEY", "")
            
            if openai_api_key:
                return self._process_with_openai_vision(image_base64, category)
            elif gemini_api_key:
                return self._process_with_gemini_vision(image_base64, category)
            else:
                print("No Vision LLM API keys found. Set OPENAI_API_KEY or GEMINI_API_KEY")
                return []
        except Exception as e:
            print(f"Vision LLM processing failed: {e}")
            return []
    
    def _image_to_base64(self, image: np.ndarray) -> str:
        """Convert OpenCV image to base64 string"""
        import base64
        _, buffer = cv2.imencode('.png', image)
        image_base64 = base64.b64encode(buffer).decode('utf-8')
        return image_base64
    
    def _process_with_openai_vision(self, image_base64: str, category: str) -> List[ExtractedWidget]:
        """Process screenshot using OpenAI GPT-4 Vision"""
        import requests
        import json
        
        prompt = self._create_vision_analysis_prompt(category)
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {os.getenv('OPENAI_API_KEY')}"
        }
        
        payload = {
            "model": "gpt-4o",  # GPT-4 with vision capabilities
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/png;base64,{image_base64}"}
                        }
                    ]
                }
            ],
            "max_tokens": 2000,
            "temperature": 0.1
        }
        
        try:
            response = requests.post("https://api.openai.com/v1/chat/completions", 
                                   headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                analysis_text = result['choices'][0]['message']['content']
                return self._parse_vision_analysis(analysis_text, category)
            else:
                print(f"OpenAI Vision API error: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            print(f"OpenAI Vision processing failed: {e}")
            return []
    
    def _process_with_gemini_vision(self, image_base64: str, category: str) -> List[ExtractedWidget]:
        """Process screenshot using Google Gemini Vision"""
        import requests
        import json
        
        prompt = self._create_vision_analysis_prompt(category)
        
        api_key = os.getenv('GEMINI_API_KEY')
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"
        
        payload = {
            "contents": [{
                "parts": [
                    {"text": prompt},
                    {
                        "inline_data": {
                            "mime_type": "image/png",
                            "data": image_base64
                        }
                    }
                ]
            }],
            "generationConfig": {
                "temperature": 0.1,
                "maxOutputTokens": 2000
            }
        }
        
        try:
            response = requests.post(url, json=payload, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                if 'candidates' in result and len(result['candidates']) > 0:
                    content = result['candidates'][0]['content']
                    if 'parts' in content and len(content['parts']) > 0:
                        analysis_text = content['parts'][0]['text']
                        return self._parse_vision_analysis(analysis_text, category)
                print("No valid response from Gemini Vision API")
                return []
            else:
                print(f"Gemini Vision API error: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            print(f"Gemini Vision processing failed: {e}")
            return []
    
    def _create_vision_analysis_prompt(self, category: str) -> str:
        """Create prompt for vision-based analysis"""
        return f"""
You are an expert at analyzing Grafana dashboard screenshots. Please analyze this {category} dashboard image and extract information about each visible widget/panel.

For each widget you can identify, provide the following information in JSON format:

{{
    "widgets": [
        {{
            "widget_name": "Name of the widget (e.g., 'CPU Usage', 'Memory Utilization')",
            "category": "Category (Infrastructure, System, Network, Database, etc.)",
            "current_value": "Current displayed value with units (e.g., '75%', '6.2 GB')",
            "min_value": "Minimum value if visible",
            "max_value": "Maximum value if visible", 
            "trend": "Trend description (Rising, Falling, Stable, Spiking, Critical)",
            "spike_time": "Time of spike if mentioned",
            "status": "Status (Normal, Warning, Critical, OK)",
            "comments": "Any additional observations about this widget",
            "raw_observations": "Raw text/numbers you can see in this widget"
        }}
    ]
}}

Instructions:
- Look for dashboard panels/widgets with titles, metrics, graphs, and values
- Extract current values with their units (%, GB, MB, ms, req/s, etc.)
- Identify trends from visual patterns (rising/falling lines, color coding)
- Note any alerts, warnings, or critical states (often shown in red/orange)
- If you see time series graphs, describe the general trend
- Include all visible numeric values and their context
- Focus on operational metrics like CPU, memory, disk, network, response times, error rates
- If text is unclear due to image quality, make your best interpretation

Please analyze the image thoroughly and return only the JSON structure with all identified widgets.
"""
    
    def _parse_vision_analysis(self, analysis_text: str, category: str) -> List[ExtractedWidget]:
        """Parse the vision analysis response into ExtractedWidget objects"""
        import json
        import re
        
        extracted_widgets = []
        
        try:
            # Try to extract JSON from the response
            json_match = re.search(r'\{.*\}', analysis_text, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
                data = json.loads(json_str)
                
                widgets_data = data.get('widgets', [])
                
                for i, widget_data in enumerate(widgets_data):
                    # Create a dummy region (since we're not doing region detection)
                    region = WidgetRegion(
                        x=i * 100,  # Dummy coordinates
                        y=i * 100,
                        width=300,
                        height=200,
                        area=60000,
                        confidence=0.9  # High confidence for vision analysis
                    )
                    
                    widget = ExtractedWidget(
                        widget_name=widget_data.get('widget_name', 'Unknown Widget'),
                        category=widget_data.get('category', category),
                        min_value=widget_data.get('min_value', ''),
                        max_value=widget_data.get('max_value', ''),
                        current_value=widget_data.get('current_value', ''),
                        trend=widget_data.get('trend', 'Unknown'),
                        spike_time=widget_data.get('spike_time', ''),
                        comments=widget_data.get('comments', ''),
                        raw_text=widget_data.get('raw_observations', ''),
                        confidence=0.9,  # High confidence for vision analysis
                        region=region,
                        extracted_at=datetime.now().isoformat()
                    )
                    
                    extracted_widgets.append(widget)
                    
                print(f"Successfully parsed {len(extracted_widgets)} widgets from vision analysis")
                
            else:
                print("No valid JSON found in vision analysis response")
                print("Response:", analysis_text[:500])
                
        except Exception as e:
            print(f"Error parsing vision analysis: {e}")
            print("Response:", analysis_text[:500])
        
        return extracted_widgets
    
    def detect_widget_regions(self, image: np.ndarray) -> List[Dict]:
        """
        Detect individual widget regions in a Grafana dashboard screenshot
        with improved algorithm to detect more widgets using multiple strategies
        """
        # Convert to grayscale for processing
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Apply Gaussian blur to reduce noise
        blurred = cv2.GaussianBlur(gray, (3, 3), 0)  # Reduced blur for better edge detection
        
        all_regions = []
        
        # Strategy 1: Standard edge detection with multiple threshold levels
        edge_configs = [
            (50, 150, 2),  # Standard
            (30, 120, 1),  # More sensitive  
            (70, 200, 3),  # Less sensitive but stronger edges
        ]
        
        for threshold1, threshold2, dilation_iter in edge_configs:
            edges = cv2.Canny(blurred, threshold1, threshold2)
            
            # Dilate to connect nearby edges
            kernel = np.ones((3, 3), np.uint8)
            dilated = cv2.dilate(edges, kernel, iterations=dilation_iter)
            
            # Find contours
            contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            for contour in contours:
                x, y, w, h = cv2.boundingRect(contour)
                area = w * h
                aspect_ratio = w / h if h > 0 else 0
                
                # More permissive criteria to catch more widgets
                if (area >= self.config["min_contour_area"] * 0.5 and  # 50% of original threshold
                    0.1 <= aspect_ratio <= 10.0 and  # Very wide range
                    w >= 50 and h >= 30):  # Minimum absolute size
                    
                    region = {
                        "x": x, "y": y, "width": w, "height": h,
                        "area": area, "aspect_ratio": aspect_ratio,
                        "detection_method": f"canny_{threshold1}_{threshold2}"
                    }
                    all_regions.append(region)
        
        # Strategy 2: Template matching for common widget shapes
        # Create a rectangular template (typical widget shape)
        template_sizes = [(200, 150), (250, 180), (300, 200), (150, 120)]
        
        for template_w, template_h in template_sizes:
            if template_w < gray.shape[1] and template_h < gray.shape[0]:
                # Create a simple rectangular template
                template = np.ones((template_h, template_w), dtype=np.uint8) * 255
                template = cv2.rectangle(template, (5, 5), (template_w-5, template_h-5), 0, 2)
                
                # Template matching
                result = cv2.matchTemplate(gray, template, cv2.TM_CCOEFF_NORMED)
                locations = np.where(result >= 0.1)  # Low threshold for more detections
                
                for pt in zip(*locations[::-1]):
                    x, y = pt
                    w, h = template_w, template_h
                    area = w * h
                    aspect_ratio = w / h
                    
                    region = {
                        "x": x, "y": y, "width": w, "height": h,
                        "area": area, "aspect_ratio": aspect_ratio,
                        "detection_method": f"template_{template_w}x{template_h}"
                    }
                    all_regions.append(region)
        
        # Strategy 3: Grid-based detection for systematic widget layout
        # Assume widgets are arranged in a grid pattern
        img_h, img_w = gray.shape
        grid_rows, grid_cols = 4, 4  # Adjust based on typical Grafana layouts
        
        cell_w = img_w // grid_cols
        cell_h = img_h // grid_rows
        
        for row in range(grid_rows):
            for col in range(grid_cols):
                x = col * cell_w + 10  # Small margin
                y = row * cell_h + 10
                w = cell_w - 20  # Account for margins
                h = cell_h - 20
                
                # Check if this grid cell has enough content (not empty background)
                cell_region = gray[y:y+h, x:x+w]
                if cell_region.size > 0:
                    # Calculate variance to detect content
                    variance = np.var(cell_region)
                    if variance > 100:  # Has enough variation to be a widget
                        region = {
                            "x": x, "y": y, "width": w, "height": h,
                            "area": w * h, "aspect_ratio": w / h,
                            "detection_method": f"grid_{row}_{col}",
                            "variance": variance
                        }
                        all_regions.append(region)
        
        # Strategy 4: Morphological operations to detect rectangular shapes
        # Create a rectangular kernel
        rect_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (20, 20))
        
        # Apply morphological operations
        morph = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, rect_kernel)
        edges_morph = cv2.Canny(morph, 40, 140)
        
        contours_morph, _ = cv2.findContours(edges_morph, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for contour in contours_morph:
            x, y, w, h = cv2.boundingRect(contour)
            area = w * h
            aspect_ratio = w / h if h > 0 else 0
            
            if (area >= 5000 and 0.2 <= aspect_ratio <= 5.0 and w >= 80 and h >= 60):
                region = {
                    "x": x, "y": y, "width": w, "height": h,
                    "area": area, "aspect_ratio": aspect_ratio,
                    "detection_method": "morphological"
                }
                all_regions.append(region)
        
        # Remove overlapping regions and keep the best ones
        unique_regions = self._remove_overlapping_regions(all_regions)
        
        # Sort by area (larger widgets first) and limit to reasonable number
        unique_regions.sort(key=lambda r: r["area"], reverse=True)
        
        # Take up to 50 widgets (more than enough for most dashboards)
        final_regions = unique_regions[:50]
        
        print(f"Detected {len(final_regions)} potential widget regions using multiple strategies")
        
        return final_regions
    
    def _remove_overlapping_regions(self, regions: List[Dict]) -> List[Dict]:
        """Remove overlapping regions, keeping the larger/better ones"""
        if not regions:
            return []
        
        # Sort by area (larger first)
        sorted_regions = sorted(regions, key=lambda r: r["area"], reverse=True)
        unique_regions = []
        
        for region in sorted_regions:
            is_unique = True
            for existing in unique_regions:
                if self._regions_overlap(
                    (region["x"], region["y"], region["width"], region["height"]),
                    (existing["x"], existing["y"], existing["width"], existing["height"]),
                    overlap_threshold=0.6
                ):
                    is_unique = False
                    break
            
            if is_unique:
                unique_regions.append(region)
        
        return unique_regions
    
    def _regions_overlap(self, region1, region2, overlap_threshold=0.5):
        """Check if two regions overlap substantially"""
        x1, y1, w1, h1 = region1
        x2, y2, w2, h2 = region2
        
        # Calculate intersection
        x_left = max(x1, x2)
        y_top = max(y1, y2)
        x_right = min(x1 + w1, x2 + w2)
        y_bottom = min(y1 + h1, y2 + h2)
        
        if x_right < x_left or y_bottom < y_top:
            return False
            
        intersection_area = (x_right - x_left) * (y_bottom - y_top)
        area1 = w1 * h1
        area2 = w2 * h2
        smaller_area = min(area1, area2)
        
        return intersection_area / smaller_area > overlap_threshold
    
    def extract_widget_data(self, image: np.ndarray, region: WidgetRegion) -> ExtractedWidget:
        """Extract data from a specific widget region"""
        # Crop the region
        widget_img = image[region.y:region.y+region.height, region.x:region.x+region.width]
        
        # Preprocess for better OCR
        processed_img = self._preprocess_widget_image(widget_img)
        
        # Extract text using OCR
        raw_text = self._extract_text_with_confidence(processed_img)
        
        # Parse the extracted information
        widget_name = self._extract_widget_name(raw_text)
        category = self._classify_widget_category(raw_text, widget_name)
        values = self._extract_metric_values(raw_text)
        trend = self._detect_trend(raw_text)
        spike_time = self._extract_time_info(raw_text)
        
        return ExtractedWidget(
            widget_name=widget_name,
            category=category,
            min_value=values.get('min', ''),
            max_value=values.get('max', ''),
            current_value=values.get('current', ''),
            trend=trend,
            spike_time=spike_time,
            comments='',
            raw_text=raw_text,
            confidence=region.confidence,
            region=region,
            extracted_at=datetime.now().isoformat()
        )
    
    def _preprocess_widget_image(self, image: np.ndarray) -> np.ndarray:
        """Enhanced preprocessing for widget OCR with better quality"""
        # Convert to grayscale if needed
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        # Resize if too small - more aggressive scaling for better OCR
        h, w = gray.shape
        if h < 150 or w < 150:
            scale = max(150/h, 150/w, 3.0)  # Increased minimum size and scale
            new_w, new_h = int(w * scale), int(h * scale)
            gray = cv2.resize(gray, (new_w, new_h), interpolation=cv2.INTER_CUBIC)
        
        # Additional scaling for better text recognition
        scale_factor = 2.0
        scaled_w, scaled_h = int(w * scale_factor), int(h * scale_factor)
        gray = cv2.resize(gray, (scaled_w, scaled_h), interpolation=cv2.INTER_CUBIC)
        
        # Gaussian blur to smooth before processing
        blurred = cv2.GaussianBlur(gray, (3, 3), 0)
        
        # Noise reduction with stronger denoising
        denoised = cv2.fastNlMeansDenoising(blurred, h=10)
        
        # Enhanced contrast with more aggressive CLAHE
        clahe = cv2.createCLAHE(clipLimit=4.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(denoised)
        
        # Sharpening with a more conservative kernel
        kernel = np.array([[0,-1,0], [-1,5,-1], [0,-1,0]])
        sharpened = cv2.filter2D(enhanced, -1, kernel)
        
        # Try multiple thresholding approaches and pick the best
        # Method 1: Adaptive thresholding
        thresh1 = cv2.adaptiveThreshold(
            sharpened, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
        
        # Method 2: Otsu's thresholding  
        _, thresh2 = cv2.threshold(sharpened, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Method 3: Simple threshold at mean value
        mean_val = np.mean(sharpened)
        _, thresh3 = cv2.threshold(sharpened, mean_val, 255, cv2.THRESH_BINARY)
        
        # Return the original enhanced image for now (can experiment with thresholding)
        return enhanced  # thresh1 can be used if pure black/white is better
    
    def _extract_text_with_confidence(self, image: np.ndarray) -> str:
        """Extract text with confidence filtering and validation, using Google Vision OCR if enabled"""
        if self.use_google_vision:
            text = self._google_vision_ocr(image)
            if text:
                print(f"Google Vision OCR successful: {text[:50]}...")
                return text
            else:
                print("Google Vision OCR failed, falling back to Tesseract")
            # Fallback to Tesseract if Vision fails
        try:
            configs = [
                self.ocr_config,
                '--oem 3 --psm 6',
                '--oem 3 --psm 8',
                '--oem 3 --psm 13',
                '--oem 1 --psm 6',
            ]
            best_text = ""
            best_confidence = 0
            for config in configs:
                try:
                    data = pytesseract.image_to_data(image, config=config, output_type=pytesseract.Output.DICT)
                    text_parts = []
                    total_conf = 0
                    valid_words = 0
                    for i in range(len(data['text'])):
                        conf = int(data['conf'][i])
                        text = data['text'][i].strip()
                        if conf > self.config["ocr_confidence_threshold"] and text and self._is_valid_text(text):
                            text_parts.append(text)
                            total_conf += conf
                            valid_words += 1
                    if valid_words > 0:
                        avg_conf = total_conf / valid_words
                        candidate_text = ' '.join(text_parts)
                        if avg_conf > best_confidence and self._looks_like_widget_text(candidate_text):
                            best_confidence = avg_conf
                            best_text = candidate_text
                except:
                    continue
            return best_text if best_text else ""
        except Exception as e:
            return ""
    
    def _is_valid_text(self, text: str) -> bool:
        """Check if text contains valid characters and patterns"""
        if not text or len(text) < 2:
            return False
        
        # Reject text that's mostly symbols or garbled
        valid_chars = sum(1 for c in text if c.isalnum() or c in ' .%/-():')
        total_chars = len(text)
        
        # At least 70% of characters should be valid
        return valid_chars / total_chars >= 0.7
    
    def _looks_like_widget_text(self, text: str) -> bool:
        """Check if text looks like legitimate widget content"""
        if not text:
            return False
        
        # Check for common widget patterns
        widget_patterns = [
            r'\d+(?:\.\d+)?%',  # Percentages like 75.2%
            r'\d+(?:\.\d+)?\s*(MB|GB|ms|req/s|Mbps)',  # Units
            r'(CPU|Memory|Disk|Network|Database|Response|Error|Throughput)',  # Widget types
            r'(Usage|Rate|Time|Count|Load|Average)',  # Widget metrics
            r'(Rising|Falling|Stable|Spiking|Critical|Warning|OK)',  # Status/trends
        ]
        
        # Text should match at least one widget pattern or be a reasonable length with alphanumeric content
        for pattern in widget_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        
        # Accept if it's reasonable length and mostly alphanumeric
        if len(text) >= 3 and len(text) <= 50:
            alphanumeric_ratio = sum(1 for c in text if c.isalnum()) / len(text)
            return alphanumeric_ratio >= 0.6
        
        return False
    
    def llm_guess_widget_name(self, ocr_text: str, known_titles: list, llm_api_key: str, llm_api_url: str) -> str:
        """
        Use an LLM (Gemini, GPT, etc.) to guess the most likely widget name from OCR text and known titles.
        Returns the best match or 'Unknown Widget' if not confident.
        """
        import requests
        import json
        prompt = (
            "You are an expert at interpreting Grafana dashboard widget titles from noisy OCR text. "
            "Given the following OCR text from a widget, and a list of known widget names, "
            "suggest the most likely widget name from the list. If none match, return 'Unknown Widget'.\n"
            f"OCR text: {ocr_text}\n"
            f"Known widget names: {known_titles}\n"
            "Respond with only the best matching widget name."
        )
        headers = {"Authorization": f"Bearer {llm_api_key}", "Content-Type": "application/json"}
        data = {
            "model": "gemini-pro",  # or gpt-4o, etc.
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 16,
            "temperature": 0.0
        }
        try:
            response = requests.post(llm_api_url, headers=headers, data=json.dumps(data), timeout=10)
            if response.status_code == 200:
                result = response.json()
                # Gemini: result['candidates'][0]['content']
                # OpenAI: result['choices'][0]['message']['content']
                if 'choices' in result:
                    return result['choices'][0]['message']['content'].strip()
                elif 'candidates' in result:
                    return result['candidates'][0]['content'].strip()
            return "Unknown Widget"
        except Exception as e:
            print(f"LLM widget name guess failed: {e}")
            return "Unknown Widget"

    def _extract_widget_name(self, text: str) -> str:
        """Extract widget name/title with fuzzy matching for noisy OCR"""
        import difflib
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        
        # Common Grafana widget titles (expanded)
        known_titles = [
            'CPU Usage', 'CPU Utilization', 'Memory Usage', 'Memory Utilization',
            'Disk Usage', 'Disk Space', 'Network Traffic', 'Network I/O',
            'Response Time', 'Average Response Time', 'Throughput', 'Requests/sec',
            'Error Rate', 'Error Count', 'Load Average', 'System Load',
            'Database Connections', 'Cache Hit Rate', 'Queue Length',
            'Concurrent Users', 'Active Sessions', 'Bandwidth Usage',
            # Added widget names
            'Prod API Status', 'Prod WebAPI status code', 'Prod Webapp status code',
            'Network-in', 'Network-out', 'DB CPU Utilization', 'DB Connections',
            'Free Storage Space', 'Read IOPS', 'Write IOPS', 'Free Memory', 'Swap Usage',
            'Top processes by Total CPU cores used', 'Top processes by System CPU cores used',
            'Top processes by Used Memory', 'Top processes by Resident Memory',
            'Top processes by Virtual Memory', 'Top processes by Swapped Memory',
            'Top processes by Bytes Written', 'Top processes by Bytes Read',
            'Top by number of process instances', 'Top by number of threads',
            'Top by Voluntary Context Switches', 'Top by Non-Voluntary Context Switches',
            'Top by Open File Descriptors', 'Top by FD Usage Percent',
            'Top by Major Page Faults', 'Top by Minor Page Faults',
            'Top Running Processes', 'Top Processes Waiting on IO',
            'Kernel Waits for All', 'Kernel Wait Details',
            'Processes by Uptime'
        ]
        
        # 1. Exact or partial match
        for line in lines:
            for title in known_titles:
                if title.lower() in line.lower():
                    return title
        
        # 2. Fuzzy match using difflib (Levenshtein distance)
        for line in lines:
            # Only consider lines of reasonable length
            if 3 < len(line) < 50:
                matches = difflib.get_close_matches(line, known_titles, n=1, cutoff=0.7)
                if matches:
                    return matches[0]
        
        # 3. Try to identify from text patterns
        for line in lines:
            if len(line) > 3 and len(line) < 50:
                # Skip lines that start with numbers or symbols
                if not re.match(r'^[\d\%\$\-\+]', line):
                    # Check if it contains typical widget words
                    widget_words = ['usage', 'rate', 'time', 'count', 'average', 'total', 'load']
                    if any(word in line.lower() for word in widget_words):
                        return line
        
        # 4. Fallback to first non-numeric line
        for line in lines:
            if not re.match(r'^\d+[\%\.\d]*', line) and len(line) > 2:
                return line
        
        # 5. LLM fallback if enabled
        import os
        llm_api_key = os.getenv("LLM_API_KEY", "")
        llm_api_url = os.getenv("LLM_API_URL", "")
        if llm_api_key and llm_api_url:
            llm_guess = self.llm_guess_widget_name(text, known_titles, llm_api_key, llm_api_url)
            if llm_guess and llm_guess != "Unknown Widget":
                return llm_guess
        
        return "Unknown Widget"
    
    def _classify_widget_category(self, text: str, widget_name: str) -> str:
        """Classify widget into categories"""
        text_lower = (text + " " + widget_name).lower()
        for category in self.widget_categories:
            if category in text_lower:
                return category.title()
        return "System"
    
    def _extract_metric_values(self, text: str) -> Dict[str, str]:
        """Extract numeric values from text"""
        values = {}
        
        # Extract all numeric values with units
        all_values = []
        
        for pattern_name, pattern in self.value_patterns.items():
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    if len(match) == 2:
                        all_values.append(f"{match[0]} {match[1]}")
                    else:
                        all_values.append(match[0])
                else:
                    all_values.append(match)
        
        # Try to identify current, min, max values
        if all_values:
            if len(all_values) == 1:
                values['current'] = all_values[0]
            elif len(all_values) >= 3:
                # Try to parse numeric values for min/max detection
                numeric_values = []
                for val in all_values:
                    try:
                        num = float(re.search(r'(\d+(?:\.\d+)?)', str(val)).group(1))
                        numeric_values.append((num, val))
                    except:
                        continue
                
                if numeric_values:
                    numeric_values.sort(key=lambda x: x[0])
                    values['min'] = numeric_values[0][1]
                    values['max'] = numeric_values[-1][1]
                    values['current'] = all_values[-1]  # Assume last is current
            else:
                values['current'] = all_values[-1]
        
        return values
    
    def _detect_trend(self, text: str) -> str:
        """Detect trend from text"""
        text_lower = text.lower()
        
        for trend, keywords in self.trend_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    return trend.title()
        
        return "Unknown"
    
    def _extract_time_info(self, text: str) -> str:
        """Extract time information"""
        time_patterns = [
            r'(\d{1,2}:\d{2}(?::\d{2})?)\s*(AM|PM)?',
            r'at\s+(\d{1,2}:\d{2})',
            r'(\d{1,2}:\d{2})'
        ]
        
        for pattern in time_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                return ' '.join(matches[0]) if isinstance(matches[0], tuple) else matches[0]
        
        return ""
    
    def process_screenshot(self, image: np.ndarray, category: str = "System") -> List[ExtractedWidget]:
        """
        Process a screenshot and extract all widgets
        Now supports direct Vision LLM processing or traditional OCR approach
        """
        widgets = []
        
        # Use Vision LLM for direct image analysis (preferred approach)
        if self.use_vision_llm:
            print(f"🔍 Processing screenshot with Vision LLM...")
            widgets = self._process_screenshot_with_vision_llm(image, category)
            
            if widgets:
                print(f"✅ Vision LLM found {len(widgets)} widgets")
                return widgets
            else:
                print("⚠️ Vision LLM found no widgets, falling back to OCR approach")
        
        # Traditional OCR-based approach (fallback or primary if use_vision_llm=False)
        print(f"🔍 Processing screenshot with traditional OCR approach...")
        
        # Detect widget regions
        regions = self.detect_widget_regions(image)
        
        print(f"Detected {len(regions)} potential widget regions")
        
        # Extract data from each region
        for i, region in enumerate(regions):
            try:
                # Convert region dict to WidgetRegion dataclass
                region_obj = WidgetRegion(
                    x=region["x"],
                    y=region["y"],
                    width=region["width"],
                    height=region["height"],
                    area=region.get("area", region["width"] * region["height"]),
                    confidence=region.get("confidence", 1.0)
                )
                widget = self.extract_widget_data(image, region_obj)
                # Only include widgets with meaningful data
                if widget.widget_name != "Unknown Widget" or widget.current_value:
                    widgets.append(widget)
                    print(f"Extracted widget {i+1}: {widget.widget_name}")
            except Exception as e:
                print(f"Error processing region {i+1}: {e}")
                continue
        
        return widgets

# Test function
def test_multi_widget_detection():
    """Test the multi-widget detector"""
    try:
        detector = MultiWidgetDetector(use_google_vision=True)
        print("Multi-widget detector initialized")
        
        # Create a test image
        test_img = np.ones((600, 800, 3), dtype=np.uint8) * 255
        
        # Add some test "widgets"
        cv2.rectangle(test_img, (50, 50), (350, 250), (200, 200, 200), -1)
        cv2.putText(test_img, "CPU Usage", (70, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
        cv2.putText(test_img, "75%", (70, 130), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 0), 3)
        
        cv2.rectangle(test_img, (400, 50), (750, 250), (200, 200, 200), -1)
        cv2.putText(test_img, "Memory Usage", (420, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
        cv2.putText(test_img, "6.2 GB", (420, 130), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 0), 3)
        
        # Test widget detection
        regions = detector.detect_widget_regions(test_img)
        print(f"Detected {len(regions)} regions")
        
        # Test widget extraction
        widgets = detector.process_screenshot(test_img)
        print(f"Extracted {len(widgets)} widgets")
        
        for widget in widgets:
            print(f"- {widget.widget_name}: {widget.current_value}")
        
        return True
        
    except Exception as e:
        print(f"Test failed: {e}")
        return False

if __name__ == "__main__":
    test_multi_widget_detection()
