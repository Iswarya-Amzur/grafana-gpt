import os
import sys
from pathlib import Path
from datetime import datetime

# Import your Excel generator
from excel_export import ExcelReportGenerator
from llm_analysis import WidgetData

def create_test_widgets():
    """Create test widgets for Excel generation"""
    return [
        WidgetData(
            widget_name="CPU Usage",
            category="Infrastructure",
            min_value="10%",
            max_value="90%",
            current_value="45%",
            trend="Rising",
            spike_time="",
            comments="",
            raw_ocr_text="CPU Usage: 45%",
            extracted_at=datetime.now().isoformat()
        ),
        WidgetData(
            widget_name="Memory Usage",
            category="Infrastructure",
            min_value="2GB",
            max_value="8GB",
            current_value="5.2GB",
            trend="Stable",
            spike_time="",
            comments="",
            raw_ocr_text="Memory Usage: 5.2GB",
            extracted_at=datetime.now().isoformat()
        )
    ]

def create_test_analysis():
    """Create test analysis result"""
    return {
        "success": True,
        "analysis": {
            "raw_markdown": """## Widget Analysis Summary

### Per-Widget Analysis Table
| Widget Name | Category | Current Value | Min/Max | Trend | Status | Key Observations |
|-------------|----------|---------------|---------|-------|--------|------------------|
| CPU Usage | Infrastructure | 45% | 10%/90% | Rising | Warning | CPU usage is trending upward |
| Memory Usage | Infrastructure | 5.2GB | 2GB/8GB | Stable | OK | Memory usage is stable |
""",
            "structured_data": {
                "performance_score": 7.5,
                "issues": ["CPU usage trending upward"],
                "recommendations": {
                    "immediate": ["Monitor CPU usage"],
                    "short_term": ["Plan for scaling if trend continues"],
                    "long_term": ["Optimize CPU-intensive operations"]
                }
            },
            "model_used": "gemini-1.5-flash",
            "analyzed_at": datetime.now().isoformat(),
            "widget_count": 2,
            "tokens_used": 1200
        }
    }

def main():
    """Test Excel generation"""
    print("🧪 Testing Excel Generation")
    print("=" * 50)
    
    # Create test data
    widgets = create_test_widgets()
    analysis = create_test_analysis()
    
    # Ensure reports directory exists
    reports_dir = Path("reports")
    reports_dir.mkdir(exist_ok=True)
    
    try:
        # Test Excel generation
        print("📊 Generating test Excel file...")
        excel_gen = ExcelReportGenerator()
        excel_file = excel_gen.generate_excel_report(analysis, widgets)
        
        if excel_file and os.path.exists(excel_file):
            file_size = os.path.getsize(excel_file)
            print(f"✅ Excel file created: {excel_file}")
            print(f"📏 File size: {file_size:,} bytes")
            if file_size < 100:
                print("⚠️ Warning: File size is suspiciously small")
        else:
            print("❌ Excel file not created")
    
    except Exception as e:
        print(f"❌ Error generating Excel: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()