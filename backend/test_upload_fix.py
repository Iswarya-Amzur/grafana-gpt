#!/usr/bin/env python3
"""
Test script to verify the upload fix creates structured data file and Excel properly
"""

import os
import sys
import json
from datetime import datetime
from dataclasses import asdict

# Add backend directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from structured_data_processor import StructuredDataProcessor, StructuredWidget, StructuredDataResult
from excel_export import ExcelReportGenerator
from multi_widget_detector import WidgetRegion, ExtractedWidget

def test_upload_process_fix():
    """Test the complete upload process with structured data file creation"""
    
    print("🧪 Testing Upload Process Fix")
    print("=" * 60)
    
    try:
        # 1. Simulate widget extraction (normally from screenshots)
        print("📸 Simulating widget extraction from screenshots...")
        
        # Create test widgets like what would come from MultiWidgetDetector
        test_widgets = []
        
        # Infra widgets
        for i in range(16):
            test_widgets.append(ExtractedWidget(
                widget_name=f"Infra Widget {i+1}",
                category="Infrastructure",
                min_value="0",
                max_value="100",
                current_value=f"{50 + i*2}%",
                trend="Stable" if i % 2 == 0 else "Rising",
                spike_time="",
                comments=f"Infrastructure widget {i+1}",
                raw_text=f"Infra Widget {i+1} {50 + i*2}%",
                confidence=0.85 + i*0.01,
                region=WidgetRegion(x=50 + i*100, y=50, width=300, height=150, area=45000, confidence=0.85),
                extracted_at=datetime.now().isoformat()
            ))
        
        # System widgets
        for i in range(21):
            test_widgets.append(ExtractedWidget(
                widget_name=f"System Widget {i+1}",
                category="System",
                min_value="0",
                max_value="100",
                current_value=f"{30 + i*3}%",
                trend="Warning" if i % 3 == 0 else "OK",
                spike_time="",
                comments=f"System widget {i+1}",
                raw_text=f"System Widget {i+1} {30 + i*3}%",
                confidence=0.80 + i*0.01,
                region=WidgetRegion(x=50 + i*80, y=200, width=300, height=150, area=45000, confidence=0.85),
                extracted_at=datetime.now().isoformat()
            ))
        
        print(f"✅ Created {len(test_widgets)} test widgets (16 infra + 21 system)")
        
        # 2. Convert to structured widgets (like in main.py)
        print("🔧 Converting to structured widgets...")
        
        processor = StructuredDataProcessor()
        structured_widgets = []
        infra_count = 0
        system_count = 0
        
        for widget in test_widgets:
            dashboard_type = 'infrastructure' if widget.category == 'Infrastructure' else 'system'
            structured_widgets_batch = processor._convert_to_structured_widgets([widget], dashboard_type)
            
            if structured_widgets_batch:
                structured_widgets.extend(structured_widgets_batch)
                
                for sw in structured_widgets_batch:
                    if sw.dashboard_type == 'infrastructure':
                        infra_count += 1
                    else:
                        system_count += 1
        
        print(f"✅ Converted to {len(structured_widgets)} structured widgets: {infra_count} infra, {system_count} system")
        
        # 3. Create and save structured data file (new functionality)
        print("💾 Creating structured data file...")
        
        structured_data_result = StructuredDataResult(
            timestamp=datetime.now().isoformat(),
            processing_method="test_upload_structured_data_first",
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
                "processing_duration": 1.5,
                "validation_enabled": True,
                "extraction_method": "test_upload_structured_data_first"
            }
        )
        
        # Save structured data to JSON file
        structured_data_filename = f"structured_data_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        structured_data_filepath = os.path.join("./reports", structured_data_filename)
        
        # Convert to dict for JSON serialization
        structured_data_dict = asdict(structured_data_result)
        
        with open(structured_data_filepath, 'w', encoding='utf-8') as f:
            json.dump(structured_data_dict, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Structured data saved to: {structured_data_filepath}")
        
        # 4. Generate Excel from structured data
        print("📊 Generating Excel from structured data...")
        
        excel_generator = ExcelReportGenerator()
        excel_file = excel_generator.generate_excel_from_structured_data(
            structured_widgets, 
            infra_count=infra_count, 
            system_count=system_count
        )
        
        if excel_file and os.path.exists(excel_file):
            file_size = os.path.getsize(excel_file)
            print(f"✅ Excel file generated: {excel_file}")
            print(f"📁 File size: {file_size:,} bytes")
            
            # Verify file contents
            if file_size > 10000:  # Should be substantial
                print("✅ Excel file appears to contain substantial data")
            else:
                print("⚠️ Excel file seems small, may be missing data")
        else:
            print("❌ Excel file generation failed")
            return False
        
        print("\n🎯 Test Results:")
        print(f"   ✅ Structured data file: {structured_data_filename}")
        print(f"   ✅ Excel file: {os.path.basename(excel_file)}")
        print(f"   ✅ Total widgets: {len(structured_widgets)}")
        print(f"   ✅ Infrastructure widgets: {infra_count}")
        print(f"   ✅ System widgets: {system_count}")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_upload_process_fix()
    print(f"\n🏁 Test completed: {'PASSED' if success else 'FAILED'}")
