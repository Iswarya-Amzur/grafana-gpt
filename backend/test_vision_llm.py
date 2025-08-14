#!/usr/bin/env python3
"""
Test Vision LLM functionality for processing Grafana dashboard screenshots
"""

import os
import sys
import cv2
import numpy as np
from dotenv import load_dotenv
from multi_widget_detector import MultiWidgetDetector

# Load environment variables from .env file
load_dotenv()

def test_vision_llm_processing():
    """Test Vision LLM processing with a sample image"""
    
    # Check for API keys
    openai_key = os.getenv("OPENAI_API_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")
    
    if not openai_key and not gemini_key:
        print("❌ No Vision LLM API keys found!")
        print("Please set one of the following environment variables:")
        print("  - OPENAI_API_KEY (for GPT-4 Vision)")
        print("  - GEMINI_API_KEY (for Gemini Vision)")
        return False
    
    if openai_key:
        print("✅ OpenAI API key found - will use GPT-4 Vision")
    if gemini_key:
        print("✅ Gemini API key found - will use Gemini Vision")
    
    # Initialize detector with Vision LLM enabled
    detector = MultiWidgetDetector(
        config={
            "min_widget_area": 1500,
            "min_aspect_ratio": 0.1,
            "max_aspect_ratio": 10.0,
            "edge_detection_threshold1": 40,
            "edge_detection_threshold2": 130,
            "min_contour_area": 3000,
            "ocr_confidence_threshold": 60,
            "dilation_iterations": 1
        },
        use_google_vision=True,  # Keep as fallback
        use_vision_llm=True      # Enable Vision LLM
    )
    
    # Create a simple test image (you can replace this with an actual screenshot)
    test_image_path = "test_dashboard.png"
    
    if not os.path.exists(test_image_path):
        print(f"⚠️ Test image '{test_image_path}' not found.")
        print("Please place a Grafana dashboard screenshot in the backend folder.")
        print("Alternatively, modify this script to use an existing image.")
        return False
    
    print(f"🔍 Processing image: {test_image_path}")
    
    # Load and process the image
    image = cv2.imread(test_image_path)
    if image is None:
        print(f"❌ Could not load image: {test_image_path}")
        return False
    
    print(f"Image loaded: {image.shape[1]}x{image.shape[0]} pixels")
    
    # Process with Vision LLM
    try:
        widgets = detector.process_screenshot(image, "System")
        
        print(f"\n📊 Analysis Results:")
        print(f"Found {len(widgets)} widgets")
        
        for i, widget in enumerate(widgets, 1):
            print(f"\n--- Widget {i} ---")
            print(f"Name: {widget.widget_name}")
            print(f"Category: {widget.category}")
            print(f"Current Value: {widget.current_value}")
            print(f"Trend: {widget.trend}")
            print(f"Status: {getattr(widget, 'status', 'N/A')}")
            print(f"Comments: {widget.comments}")
            print(f"Confidence: {widget.confidence:.2f}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during processing: {e}")
        import traceback
        traceback.print_exc()
        return False

def create_sample_dashboard_image():
    """Create a simple sample dashboard image for testing"""
    # This creates a basic test image with some text
    # In practice, you'd use a real Grafana screenshot
    
    img = np.ones((600, 800, 3), dtype=np.uint8) * 255  # White background
    
    # Add some text to simulate dashboard elements
    cv2.putText(img, "CPU Usage: 75%", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    cv2.putText(img, "Memory: 6.2 GB", (50, 200), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    cv2.putText(img, "Disk I/O: 245 MB/s", (50, 300), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    cv2.putText(img, "Network: 1.2 GB/s", (50, 400), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    
    # Add some colored rectangles to simulate panels
    cv2.rectangle(img, (40, 50), (400, 150), (200, 200, 200), 2)
    cv2.rectangle(img, (40, 170), (400, 250), (200, 200, 200), 2)
    cv2.rectangle(img, (40, 270), (400, 350), (200, 200, 200), 2)
    cv2.rectangle(img, (40, 370), (400, 450), (200, 200, 200), 2)
    
    cv2.imwrite("test_dashboard.png", img)
    print("✅ Created sample dashboard image: test_dashboard.png")

if __name__ == "__main__":
    print("🚀 Testing Vision LLM Processing for Grafana Dashboard Analysis")
    print("=" * 60)
    
    # Create sample image if none exists
    if not os.path.exists("test_dashboard.png"):
        print("Creating sample dashboard image...")
        create_sample_dashboard_image()
    
    # Run the test
    success = test_vision_llm_processing()
    
    if success:
        print("\n✅ Vision LLM test completed successfully!")
        print("\nTo use with real dashboards:")
        print("1. Set OPENAI_API_KEY or GEMINI_API_KEY environment variable")
        print("2. Replace test_dashboard.png with your Grafana screenshot")
        print("3. Run this script again")
    else:
        print("\n❌ Vision LLM test failed!")
        print("Check the error messages above for troubleshooting.")
    
    print("\n" + "=" * 60)
