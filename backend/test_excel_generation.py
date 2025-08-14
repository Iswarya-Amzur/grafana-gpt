# Create backend/test_excel_generation.py
import sys
sys.path.append('.')

from excel_export import ExcelReportGenerator
import json
import os

def test_upload_data_format():
    """Test Excel generation with upload endpoint data format"""
    
    # Simulate the data structure from upload endpoint
    sample_analysis_result = {
        "success": True,
        "analysis": {
            "raw_markdown": """## 📊 Widget Analysis Summary

### Per-Widget Analysis Table
| Widget Name | Category | Current Value | Min/Max | Trend | Status | Key Observations |
|-------------|----------|---------------|---------|--------|--------|------------------|
| CPU Usage | Infrastructure | 45.2% | 10.0%/90.0% | Rising | Warning | Rising trend needs monitoring |
| Memory Usage | Infrastructure | 67.8% | 20.0%/85.0% | Stable | Info | Within normal range |

## 🎯 Key Metrics Summary
- **Total Widgets Analyzed**: 2
- **Performance Score**: 8/10
""",
            "structured_data": {
                "performance_score": 8.0,
                "issues": ["CPU usage trending upward"],
                "recommendations": {
                    "immediate": ["Monitor CPU usage"],
                    "short_term": ["Consider scaling"],
                    "long_term": ["Optimize processes"]
                }
            },
            "model_used": "gpt-4o",
            "analyzed_at": "2025-07-24T12:00:00"
        }
    }
    
    # Sample widget data
    sample_widgets = [
        {
            "widget_name": "CPU Usage",
            "category": "Infrastructure", 
            "current_value": "45.2%",
            "trend": "Rising",
            "status": "Warning"
        },
        {
            "widget_name": "Memory Usage",
            "category": "Infrastructure",
            "current_value": "67.8%", 
            "trend": "Stable",
            "status": "Info"
        }
    ]
    
    try:
        print("🧪 Testing Excel generation with upload data format...")
        generator = ExcelReportGenerator()
        excel_file = generator.generate_excel_report(sample_analysis_result, sample_widgets)
        print(f"✅ Test passed! Excel generated: {excel_file}")
        return True
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_upload_data_format()