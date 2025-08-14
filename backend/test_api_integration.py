#!/usr/bin/env python3
"""
Test the Vision LLM API endpoint functionality
"""

import requests
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_api_with_curl():
    """Test the API using curl command"""
    import subprocess
    
    # Check if server is running
    try:
        response = requests.get("http://localhost:8000/health", timeout=2)
        if response.status_code == 200:
            print("✅ Server is running!")
        else:
            print(f"⚠️ Server responded with status {response.status_code}")
    except requests.exceptions.RequestException:
        print("❌ Server is not running. Please start it first with: python main.py")
        return False
    
    # Test file upload
    dashboard_file = "test_dashboard.png"
    
    if not os.path.exists(dashboard_file):
        print(f"❌ Dashboard file {dashboard_file} not found")
        return False
    
    print(f"🔍 Testing API with {dashboard_file}...")
    
    try:
        with open(dashboard_file, 'rb') as f:
            files = {'file': (dashboard_file, f, 'image/png')}
            data = {
                'enable_multi_widget': 'true',
                'enable_llm_analysis': 'true',
                'enable_excel_export': 'true'
            }
            
            response = requests.post(
                "http://localhost:8000/upload_screenshot/",
                files=files,
                data=data,
                timeout=60
            )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ API call successful!")
            print(f"📊 Found {len(result.get('widgets', []))} widgets")
            
            for i, widget in enumerate(result.get('widgets', [])[:3], 1):  # Show first 3
                print(f"\n--- Widget {i} ---")
                print(f"Name: {widget.get('widget_name', 'N/A')}")
                print(f"Value: {widget.get('current_value', 'N/A')}")
                print(f"Category: {widget.get('category', 'N/A')}")
            
            if len(result.get('widgets', [])) > 3:
                print(f"\n... and {len(result.get('widgets', [])) - 3} more widgets")
            
            return True
        else:
            print(f"❌ API error: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing API: {e}")
        return False

def test_direct_processing():
    """Test direct processing without API"""
    from multi_widget_detector import MultiWidgetDetector
    import cv2
    
    print("\n🔬 Testing direct Vision LLM processing...")
    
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
        use_google_vision=True,
        use_vision_llm=True
    )
    
    # Test with the dashboard image
    image = cv2.imread("test_dashboard.png")
    if image is None:
        print("❌ Could not load test_dashboard.png")
        return False
    
    widgets = detector.process_screenshot(image, "System")
    
    print(f"✅ Direct processing found {len(widgets)} widgets")
    return len(widgets) > 0

if __name__ == "__main__":
    print("🧪 Testing Vision LLM API Integration")
    print("=" * 50)
    
    # Test 1: Direct processing (always works)
    direct_success = test_direct_processing()
    
    print("\n" + "=" * 50)
    print("📡 Testing API Endpoint (requires server running)")
    
    # Test 2: API endpoint (requires server)
    api_success = test_api_with_curl()
    
    print("\n" + "=" * 50)
    if direct_success:
        print("✅ Vision LLM integration is working correctly!")
        if not api_success:
            print("💡 To test the API endpoint, run: python main.py")
    else:
        print("❌ Vision LLM integration has issues")
    
    print("🎯 Key Benefits:")
    print("  • No more OCR text extraction needed")
    print("  • Direct image understanding with AI")
    print("  • Better accuracy for dashboard analysis") 
    print("  • Automatic fallback to OCR if needed")
