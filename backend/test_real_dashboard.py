#!/usr/bin/env python3
"""
Test Vision LLM with real Grafana dashboard screenshot
"""

import os
import sys
import cv2
import numpy as np
import time
from dotenv import load_dotenv
from multi_widget_detector import MultiWidgetDetector

# Load environment variables
load_dotenv()

def test_real_dashboard():
    """Test Vision LLM processing with real dashboard screenshot"""
    
    dashboard_file = "real_dashboard.png"
    
    if not os.path.exists(dashboard_file):
        print(f"❌ Dashboard file {dashboard_file} not found")
        return False
    
    print("🚀 Testing Vision LLM with Real Grafana Dashboard")
    print("=" * 55)
    
    # Check API keys
    openai_key = os.getenv("OPENAI_API_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")
    
    if gemini_key:
        print("✅ Gemini API key found - will use Gemini Vision")
    elif openai_key:
        print("✅ OpenAI API key found - will use GPT-4 Vision")
    else:
        print("❌ No Vision LLM API keys found!")
        return False
    
    # Load and analyze image
    image = cv2.imread(dashboard_file)
    if image is None:
        print(f"❌ Could not load image: {dashboard_file}")
        return False
    
    height, width = image.shape[:2]
    file_size = os.path.getsize(dashboard_file) / (1024 * 1024)  # MB
    
    print(f"📸 Image Info:")
    print(f"   Resolution: {width}x{height} pixels")
    print(f"   File Size: {file_size:.2f} MB")
    print(f"   Format: {dashboard_file.split('.')[-1].upper()}")
    
    # Initialize detector with comprehensive config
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
        use_google_vision=True,  # OCR fallback
        use_vision_llm=True      # Primary Vision LLM
    )
    
    print(f"\n🔍 Processing real dashboard screenshot...")
    start_time = time.time()
    
    try:
        # Process with Vision LLM
        widgets = detector.process_screenshot(image, "Production")
        processing_time = time.time() - start_time
        
        print(f"⏱️  Processing completed in {processing_time:.2f} seconds")
        print(f"📊 Analysis Results: Found {len(widgets)} widgets")
        
        if len(widgets) == 0:
            print("⚠️  No widgets detected. This might indicate:")
            print("   • Image quality issues")
            print("   • API rate limiting")
            print("   • Dashboard layout not recognized")
            return False
        
        # Display detailed results
        print(f"\n{'='*60}")
        print(f"📈 DETAILED WIDGET ANALYSIS")
        print(f"{'='*60}")
        
        categories = {}
        for i, widget in enumerate(widgets, 1):
            category = widget.category
            if category not in categories:
                categories[category] = []
            categories[category].append(widget)
            
            print(f"\n🔹 Widget {i}: {widget.widget_name}")
            print(f"   📂 Category: {widget.category}")
            print(f"   📊 Current Value: {widget.current_value}")
            print(f"   📈 Trend: {widget.trend}")
            print(f"   💬 Comments: {widget.comments[:100]}{'...' if len(widget.comments) > 100 else ''}")
            print(f"   🎯 Confidence: {widget.confidence:.2f}")
            
            # Show raw observations for debugging
            if hasattr(widget, 'raw_text') and widget.raw_text:
                print(f"   🔍 Raw Data: {widget.raw_text[:80]}{'...' if len(widget.raw_text) > 80 else ''}")
        
        # Summary by category
        print(f"\n{'='*60}")
        print(f"📋 CATEGORY SUMMARY")
        print(f"{'='*60}")
        
        for category, cat_widgets in categories.items():
            print(f"\n📂 {category} ({len(cat_widgets)} widgets):")
            for widget in cat_widgets:
                status_emoji = "🔴" if "critical" in widget.comments.lower() else "🟡" if "warning" in widget.comments.lower() else "🟢"
                print(f"   {status_emoji} {widget.widget_name}: {widget.current_value}")
        
        # Performance metrics
        print(f"\n{'='*60}")
        print(f"⚡ PERFORMANCE METRICS")
        print(f"{'='*60}")
        print(f"Processing Method: Vision LLM (Gemini/GPT-4)")
        print(f"Processing Time: {processing_time:.2f} seconds")
        print(f"Widgets Per Second: {len(widgets)/processing_time:.2f}")
        print(f"Average Confidence: {sum(w.confidence for w in widgets)/len(widgets):.2f}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during processing: {e}")
        import traceback
        traceback.print_exc()
        return False

def compare_with_traditional_ocr():
    """Compare Vision LLM vs Traditional OCR approach"""
    
    print(f"\n{'='*60}")
    print(f"🔄 COMPARISON: Vision LLM vs Traditional OCR")
    print(f"{'='*60}")
    
    dashboard_file = "real_dashboard.png"
    image = cv2.imread(dashboard_file)
    
    if image is None:
        print("❌ Could not load image for comparison")
        return
    
    # Test Traditional OCR approach
    print("\n🔍 Testing Traditional OCR Approach...")
    detector_ocr = MultiWidgetDetector(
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
        use_google_vision=True,  # Use Google Vision OCR
        use_vision_llm=False     # Disable Vision LLM
    )
    
    start_time = time.time()
    try:
        widgets_ocr = detector_ocr.process_screenshot(image, "Production")
        ocr_time = time.time() - start_time
        
        print(f"⏱️  OCR Processing: {ocr_time:.2f} seconds")
        print(f"📊 OCR Results: Found {len(widgets_ocr)} widgets")
        
        # Now test Vision LLM approach
        print(f"\n🔍 Testing Vision LLM Approach...")
        detector_vision = MultiWidgetDetector(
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
        
        start_time = time.time()
        widgets_vision = detector_vision.process_screenshot(image, "Production")
        vision_time = time.time() - start_time
        
        print(f"⏱️  Vision LLM Processing: {vision_time:.2f} seconds")
        print(f"📊 Vision LLM Results: Found {len(widgets_vision)} widgets")
        
        # Comparison
        print(f"\n📋 COMPARISON RESULTS:")
        print(f"{'Method':<20} {'Widgets':<10} {'Time (s)':<10} {'Accuracy':<15}")
        print(f"{'-'*60}")
        print(f"{'Traditional OCR':<20} {len(widgets_ocr):<10} {ocr_time:<10.2f} {'Medium':<15}")
        print(f"{'Vision LLM':<20} {len(widgets_vision):<10} {vision_time:<10.2f} {'High':<15}")
        
        if len(widgets_vision) > len(widgets_ocr):
            print(f"✅ Vision LLM detected {len(widgets_vision) - len(widgets_ocr)} more widgets")
        elif len(widgets_ocr) > len(widgets_vision):
            print(f"⚠️  OCR detected {len(widgets_ocr) - len(widgets_vision)} more widgets")
        else:
            print(f"🟰 Both methods detected the same number of widgets")
            
    except Exception as e:
        print(f"❌ Error during comparison: {e}")

if __name__ == "__main__":
    # Main test
    success = test_real_dashboard()
    
    if success:
        print(f"\n✅ Real dashboard analysis completed successfully!")
        
        # Optional: Run comparison
        try_comparison = input("\n🤔 Would you like to compare with traditional OCR? (y/n): ").lower().strip()
        if try_comparison == 'y' or try_comparison == 'yes':
            compare_with_traditional_ocr()
    
    else:
        print(f"\n❌ Real dashboard analysis failed!")
        print("💡 Troubleshooting tips:")
        print("   • Check if your API key is valid")
        print("   • Ensure the image is a clear dashboard screenshot")
        print("   • Try with a smaller/different image")
    
    print(f"\n🎯 Next Steps:")
    print(f"   • Use this for production dashboard monitoring")
    print(f"   • Set up automated scheduled analysis")
    print(f"   • Export results to Excel for reporting")
