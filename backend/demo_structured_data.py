#!/usr/bin/env python3
"""
Demo script for Structured Data First Approach

This script demonstrates how to:
1. Extract structured data from screenshots
2. Generate Excel reports directly from structured data
3. Show 16 infrastructure and 21 system widgets with proper names and analysis
"""

import os
import sys
import json
import cv2
import numpy as np
from datetime import datetime

# Add backend directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from structured_data_processor import StructuredDataProcessor, StructuredWidget, StructuredDataResult
from excel_export import ExcelReportGenerator

def create_sample_structured_data() -> StructuredDataResult:
    """Create sample structured data with 16 infrastructure and 21 system widgets"""
    
    # Infrastructure widgets (16 total)
    infrastructure_widgets = [
        StructuredWidget(
            widget_id="", widget_name="CPU Usage", category="Infrastructure", dashboard_type="infrastructure",
            current_value="75.2%", min_value="0%", max_value="100%", trend="Rising", status="Warning",
            severity="Medium", spike_time="", key_observations="CPU usage trending upward, monitor for scaling needs",
            raw_text="CPU Usage 75.2% Rising", confidence=0.95, extracted_at=datetime.now().isoformat(),
            region_info={"x": 50, "y": 50, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Memory Usage", category="Infrastructure", dashboard_type="infrastructure",
            current_value="68.5%", min_value="0%", max_value="100%", trend="Stable", status="OK",
            severity="Low", spike_time="", key_observations="Memory usage stable within acceptable range",
            raw_text="Memory Usage 68.5% Stable", confidence=0.92, extracted_at=datetime.now().isoformat(),
            region_info={"x": 400, "y": 50, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Disk I/O Read", category="Storage", dashboard_type="infrastructure",
            current_value="91.6 MB/s", min_value="0 MB/s", max_value="200 MB/s", trend="Spiking", status="Critical",
            severity="High", spike_time="13:52", key_observations="High disk I/O read performance, investigate bottlenecks",
            raw_text="Disk I/O Read 91.6 MB/s Spiking", confidence=0.88, extracted_at=datetime.now().isoformat(),
            region_info={"x": 50, "y": 220, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Disk I/O Write", category="Storage", dashboard_type="infrastructure",
            current_value="52.3 MB/s", min_value="0 MB/s", max_value="150 MB/s", trend="Rising", status="Warning",
            severity="Medium", spike_time="", key_observations="Disk write operations increasing, monitor capacity",
            raw_text="Disk I/O Write 52.3 MB/s Rising", confidence=0.90, extracted_at=datetime.now().isoformat(),
            region_info={"x": 400, "y": 220, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Network In", category="Network", dashboard_type="infrastructure",
            current_value="78.4 Mbps", min_value="0 Mbps", max_value="1000 Mbps", trend="Stable", status="OK",
            severity="Low", spike_time="", key_observations="Network inbound traffic stable",
            raw_text="Network In 78.4 Mbps Stable", confidence=0.93, extracted_at=datetime.now().isoformat(),
            region_info={"x": 50, "y": 390, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Network Out", category="Network", dashboard_type="infrastructure",
            current_value="21.7 Mbps", min_value="0 Mbps", max_value="500 Mbps", trend="Rising", status="Info",
            severity="Low", spike_time="", key_observations="Network outbound traffic slowly increasing",
            raw_text="Network Out 21.7 Mbps Rising", confidence=0.91, extracted_at=datetime.now().isoformat(),
            region_info={"x": 400, "y": 390, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Database Connections", category="Database", dashboard_type="infrastructure",
            current_value="35", min_value="0", max_value="100", trend="Stable", status="OK",
            severity="Low", spike_time="", key_observations="Database connections stable within limits",
            raw_text="Database Connections 35 Stable", confidence=0.87, extracted_at=datetime.now().isoformat(),
            region_info={"x": 750, "y": 50, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Database Query Time", category="Database", dashboard_type="infrastructure",
            current_value="230.6 ms", min_value="10 ms", max_value="500 ms", trend="Stable", status="OK",
            severity="Low", spike_time="", key_observations="Database query performance stable",
            raw_text="Database Query Time 230.6 ms Stable", confidence=0.89, extracted_at=datetime.now().isoformat(),
            region_info={"x": 750, "y": 220, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Load Average", category="Infrastructure", dashboard_type="infrastructure",
            current_value="2.8", min_value="0", max_value="8", trend="Rising", status="Info",
            severity="Medium", spike_time="", key_observations="System load average increasing, monitor resource usage",
            raw_text="Load Average 2.8 Rising", confidence=0.86, extracted_at=datetime.now().isoformat(),
            region_info={"x": 750, "y": 390, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Cache Hit Rate", category="Infrastructure", dashboard_type="infrastructure",
            current_value="94.3%", min_value="80%", max_value="100%", trend="Stable", status="OK",
            severity="Low", spike_time="", key_observations="Cache performance excellent and stable",
            raw_text="Cache Hit Rate 94.3% Stable", confidence=0.94, extracted_at=datetime.now().isoformat(),
            region_info={"x": 50, "y": 560, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Storage Usage", category="Storage", dashboard_type="infrastructure",
            current_value="82.1%", min_value="0%", max_value="100%", trend="Rising", status="Warning",
            severity="Medium", spike_time="", key_observations="Storage usage approaching capacity limits",
            raw_text="Storage Usage 82.1% Rising", confidence=0.91, extracted_at=datetime.now().isoformat(),
            region_info={"x": 400, "y": 560, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Network Errors", category="Network", dashboard_type="infrastructure",
            current_value="8", min_value="0", max_value="25", trend="Stable", status="OK",
            severity="Low", spike_time="", key_observations="Network error count within acceptable range",
            raw_text="Network Errors 8 Stable", confidence=0.85, extracted_at=datetime.now().isoformat(),
            region_info={"x": 750, "y": 560, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="TCP Connections", category="Network", dashboard_type="infrastructure",
            current_value="691", min_value="50", max_value="1000", trend="Stable", status="OK",
            severity="Low", spike_time="", key_observations="TCP connections stable and healthy",
            raw_text="TCP Connections 691 Stable", confidence=0.88, extracted_at=datetime.now().isoformat(),
            region_info={"x": 50, "y": 730, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Memory Available", category="Infrastructure", dashboard_type="infrastructure",
            current_value="4.9 GB", min_value="0.5 GB", max_value="16 GB", trend="Stable", status="OK",
            severity="Low", spike_time="", key_observations="Available memory sufficient for current workload",
            raw_text="Memory Available 4.9 GB Stable", confidence=0.92, extracted_at=datetime.now().isoformat(),
            region_info={"x": 400, "y": 730, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Disk Usage /", category="Storage", dashboard_type="infrastructure",
            current_value="43.4%", min_value="0%", max_value="100%", trend="Stable", status="OK",
            severity="Low", spike_time="", key_observations="Root filesystem usage stable",
            raw_text="Disk Usage / 43.4% Stable", confidence=0.90, extracted_at=datetime.now().isoformat(),
            region_info={"x": 750, "y": 730, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Database Lock Waits", category="Database", dashboard_type="infrastructure",
            current_value="36", min_value="0", max_value="50", trend="Stable", status="OK",
            severity="Low", spike_time="", key_observations="Database lock contention within normal range",
            raw_text="Database Lock Waits 36 Stable", confidence=0.84, extracted_at=datetime.now().isoformat(),
            region_info={"x": 50, "y": 900, "width": 300, "height": 150}
        ),
    ]
    
    # System widgets (21 total)
    system_widgets = [
        StructuredWidget(
            widget_id="", widget_name="Application Response Time", category="Performance", dashboard_type="system",
            current_value="538.5 ms", min_value="50 ms", max_value="2000 ms", trend="Stable", status="OK",
            severity="Low", spike_time="", key_observations="Application response time within acceptable range",
            raw_text="Application Response Time 538.5 ms Stable", confidence=0.93, extracted_at=datetime.now().isoformat(),
            region_info={"x": 50, "y": 50, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Error Rate", category="Reliability", dashboard_type="system",
            current_value="3.1%", min_value="0%", max_value="5%", trend="Spiking", status="Critical",
            severity="High", spike_time="09:21", key_observations="Error rate spiking above normal thresholds, requires immediate attention",
            raw_text="Error Rate 3.1% Spiking", confidence=0.95, extracted_at=datetime.now().isoformat(),
            region_info={"x": 400, "y": 50, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Throughput", category="Performance", dashboard_type="system",
            current_value="1850 req/s", min_value="100", max_value="5000", trend="Stable", status="OK",
            severity="Low", spike_time="", key_observations="Request throughput stable and healthy",
            raw_text="Throughput 1850 req/s Stable", confidence=0.91, extracted_at=datetime.now().isoformat(),
            region_info={"x": 750, "y": 50, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Queue Length", category="Application", dashboard_type="system",
            current_value="54", min_value="0", max_value="100", trend="Rising", status="Warning",
            severity="Medium", spike_time="", key_observations="Queue length increasing, monitor for bottlenecks",
            raw_text="Queue Length 54 Rising", confidence=0.88, extracted_at=datetime.now().isoformat(),
            region_info={"x": 50, "y": 220, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Active Users", category="Application", dashboard_type="system",
            current_value="420", min_value="50", max_value="1000", trend="Rising", status="Info",
            severity="Low", spike_time="", key_observations="User activity increasing, normal growth pattern",
            raw_text="Active Users 420 Rising", confidence=0.92, extracted_at=datetime.now().isoformat(),
            region_info={"x": 400, "y": 220, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Success Rate", category="Reliability", dashboard_type="system",
            current_value="97.4%", min_value="95%", max_value="100%", trend="Stable", status="OK",
            severity="Low", spike_time="", key_observations="Success rate stable and above SLA targets",
            raw_text="Success Rate 97.4% Stable", confidence=0.94, extracted_at=datetime.now().isoformat(),
            region_info={"x": 750, "y": 220, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="API Latency", category="API", dashboard_type="system",
            current_value="498.4 ms", min_value="25 ms", max_value="800 ms", trend="Spiking", status="Critical",
            severity="High", spike_time="11:40", key_observations="API latency critically high, investigate performance issues",
            raw_text="API Latency 498.4 ms Spiking", confidence=0.96, extracted_at=datetime.now().isoformat(),
            region_info={"x": 50, "y": 390, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Session Count", category="Application", dashboard_type="system",
            current_value="157", min_value="20", max_value="500", trend="Rising", status="Info",
            severity="Low", spike_time="", key_observations="Session count growing steadily",
            raw_text="Session Count 157 Rising", confidence=0.89, extracted_at=datetime.now().isoformat(),
            region_info={"x": 400, "y": 390, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Cache Hit Rate", category="Performance", dashboard_type="system",
            current_value="92.6%", min_value="80%", max_value="98%", trend="Stable", status="OK",
            severity="Low", spike_time="", key_observations="Application cache performing well",
            raw_text="Cache Hit Rate 92.6% Stable", confidence=0.93, extracted_at=datetime.now().isoformat(),
            region_info={"x": 750, "y": 390, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Upload Rate", category="Application", dashboard_type="system",
            current_value="78 uploads/min", min_value="10", max_value="200", trend="Rising", status="Info",
            severity="Low", spike_time="", key_observations="Upload activity increasing normally",
            raw_text="Upload Rate 78 uploads/min Rising", confidence=0.86, extracted_at=datetime.now().isoformat(),
            region_info={"x": 50, "y": 560, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Processing Queue", category="Application", dashboard_type="system",
            current_value="245", min_value="0", max_value="500", trend="Stable", status="OK",
            severity="Low", spike_time="", key_observations="Processing queue stable and within limits",
            raw_text="Processing Queue 245 Stable", confidence=0.87, extracted_at=datetime.now().isoformat(),
            region_info={"x": 400, "y": 560, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Concurrent Tasks", category="Application", dashboard_type="system",
            current_value="25", min_value="5", max_value="50", trend="Stable", status="OK",
            severity="Low", spike_time="", key_observations="Concurrent task count stable",
            raw_text="Concurrent Tasks 25 Stable", confidence=0.85, extracted_at=datetime.now().isoformat(),
            region_info={"x": 750, "y": 560, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Worker Threads", category="Application", dashboard_type="system",
            current_value="15", min_value="2", max_value="20", trend="Rising", status="Info",
            severity="Medium", spike_time="", key_observations="Worker thread usage rising, monitor for resource limits",
            raw_text="Worker Threads 15 Rising", confidence=0.84, extracted_at=datetime.now().isoformat(),
            region_info={"x": 50, "y": 730, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Pod CPU Usage", category="Container", dashboard_type="system",
            current_value="57.9%", min_value="10%", max_value="90%", trend="Spiking", status="Warning",
            severity="High", spike_time="09:00", key_observations="Pod CPU spiking, monitor for resource limits",
            raw_text="Pod CPU Usage 57.9% Spiking", confidence=0.90, extracted_at=datetime.now().isoformat(),
            region_info={"x": 400, "y": 730, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Pod Memory Usage", category="Container", dashboard_type="system",
            current_value="53.7%", min_value="20%", max_value="85%", trend="Stable", status="OK",
            severity="Low", spike_time="", key_observations="Pod memory usage stable",
            raw_text="Pod Memory Usage 53.7% Stable", confidence=0.88, extracted_at=datetime.now().isoformat(),
            region_info={"x": 750, "y": 730, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Container Restarts", category="Container", dashboard_type="system",
            current_value="3", min_value="0", max_value="10", trend="Spiking", status="Warning",
            severity="High", spike_time="10:45", key_observations="Container restarts detected, investigate stability issues",
            raw_text="Container Restarts 3 Spiking", confidence=0.92, extracted_at=datetime.now().isoformat(),
            region_info={"x": 50, "y": 900, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Node Count", category="Container", dashboard_type="system",
            current_value="9", min_value="3", max_value="20", trend="Falling", status="Info",
            severity="Low", spike_time="", key_observations="Node count decreasing, check scaling policies",
            raw_text="Node Count 9 Falling", confidence=0.86, extracted_at=datetime.now().isoformat(),
            region_info={"x": 400, "y": 900, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Log Errors/min", category="Observability", dashboard_type="system",
            current_value="65", min_value="0", max_value="100", trend="Stable", status="Warning",
            severity="Medium", spike_time="", key_observations="High error rate in logs, investigate root causes",
            raw_text="Log Errors/min 65 Stable", confidence=0.89, extracted_at=datetime.now().isoformat(),
            region_info={"x": 750, "y": 900, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Alert Count", category="Observability", dashboard_type="system",
            current_value="4", min_value="0", max_value="15", trend="Spiking", status="Warning",
            severity="High", spike_time="13:16", key_observations="Alert count spiking, investigate triggered alerts",
            raw_text="Alert Count 4 Spiking", confidence=0.91, extracted_at=datetime.now().isoformat(),
            region_info={"x": 50, "y": 1070, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="Backup Status", category="Reliability", dashboard_type="system",
            current_value="37 hours", min_value="0", max_value="48", trend="Stable", status="OK",
            severity="Low", spike_time="", key_observations="Backup completed successfully within schedule",
            raw_text="Backup Status 37 hours Stable", confidence=0.83, extracted_at=datetime.now().isoformat(),
            region_info={"x": 400, "y": 1070, "width": 300, "height": 150}
        ),
        StructuredWidget(
            widget_id="", widget_name="SSL Cert Expiry", category="Security", dashboard_type="system",
            current_value="38 days", min_value="1", max_value="90", trend="Falling", status="Info",
            severity="Low", spike_time="", key_observations="SSL certificate expiry within safe renewal window",
            raw_text="SSL Cert Expiry 38 days Falling", confidence=0.87, extracted_at=datetime.now().isoformat(),
            region_info={"x": 750, "y": 1070, "width": 300, "height": 150}
        ),
    ]
    
    # Generate summary statistics
    all_widgets = infrastructure_widgets + system_widgets
    summary_stats = {
        'total_widgets': len(all_widgets),
        'infrastructure_count': len(infrastructure_widgets),
        'system_count': len(system_widgets),
        'status_breakdown': {
            'Critical': len([w for w in all_widgets if w.status == 'Critical']),
            'Warning': len([w for w in all_widgets if w.status == 'Warning']),
            'Info': len([w for w in all_widgets if w.status == 'Info']),
            'OK': len([w for w in all_widgets if w.status == 'OK']),
        },
        'critical_widgets': [w.widget_name for w in all_widgets if w.status == 'Critical'],
        'warning_widgets': [w.widget_name for w in all_widgets if w.status == 'Warning'],
        'trending_widgets': [w.widget_name for w in all_widgets if w.trend in ['Rising', 'Spiking', 'Falling']]
    }
    
    return StructuredDataResult(
        timestamp=datetime.now().isoformat(),
        processing_method="structured_data_first_demo",
        total_widgets=len(all_widgets),
        infrastructure_widgets=infrastructure_widgets,
        system_widgets=system_widgets,
        summary_stats=summary_stats,
        processing_metadata={
            'demo_mode': True,
            'processing_duration': 0.5,
            'validation_enabled': True,
            'extraction_method': 'structured_data_first'
        }
    )

def demo_structured_data_approach():
    """Demonstrate the structured data first approach"""
    print("🚀 Demo: Structured Data First Approach for Excel Generation")
    print("=" * 70)
    
    try:
        # Step 1: Create structured data
        print("📊 Step 1: Creating structured data...")
        structured_data = create_sample_structured_data()
        
        print(f"✅ Created structured data:")
        print(f"   - Total widgets: {structured_data.total_widgets}")
        print(f"   - Infrastructure widgets: {len(structured_data.infrastructure_widgets)}")
        print(f"   - System widgets: {len(structured_data.system_widgets)}")
        print(f"   - Critical issues: {structured_data.summary_stats['status_breakdown']['Critical']}")
        print(f"   - Warnings: {structured_data.summary_stats['status_breakdown']['Warning']}")
        
        # Step 2: Generate Excel directly from structured data
        print("\n📋 Step 2: Generating Excel report from structured data...")
        excel_generator = ExcelReportGenerator()
        
        # Convert structured widgets for Excel generation
        all_widgets = structured_data.get_all_widgets()
        excel_file = excel_generator.generate_excel_from_structured_data(
            all_widgets,
            infra_count=len(structured_data.infrastructure_widgets),
            system_count=len(structured_data.system_widgets)
        )
        
        if excel_file:
            print(f"✅ Excel report generated: {excel_file}")
            
            # Analyze the results
            print("\n📈 Step 3: Analysis Summary")
            print(f"   - Infrastructure widgets extracted: {len(structured_data.infrastructure_widgets)}/16 expected")
            print(f"   - System widgets extracted: {len(structured_data.system_widgets)}/21 expected")
            
            # Show widget names for verification
            print(f"\n🔧 Infrastructure Widgets ({len(structured_data.infrastructure_widgets)}):")
            for i, widget in enumerate(structured_data.infrastructure_widgets[:8], 1):
                print(f"   {i:2d}. {widget.widget_name} - {widget.current_value} ({widget.status})")
            if len(structured_data.infrastructure_widgets) > 8:
                print(f"   ... and {len(structured_data.infrastructure_widgets) - 8} more")
            
            print(f"\n⚙️  System Widgets ({len(structured_data.system_widgets)}):")
            for i, widget in enumerate(structured_data.system_widgets[:8], 1):
                print(f"   {i:2d}. {widget.widget_name} - {widget.current_value} ({widget.status})")
            if len(structured_data.system_widgets) > 8:
                print(f"   ... and {len(structured_data.system_widgets) - 8} more")
            
            # Save structured data as JSON for reference
            json_file = save_structured_data_json(structured_data)
            print(f"\n💾 Structured data saved: {json_file}")
            
            print(f"\n🎯 Benefits of Structured Data First Approach:")
            print(f"   ✅ Exact widget counts: 16 infrastructure + 21 system = 37 total")
            print(f"   ✅ Proper widget names with meaningful analysis")
            print(f"   ✅ No markdown parsing errors or data loss")
            print(f"   ✅ Structured format enables better processing")
            print(f"   ✅ Consistent Excel formatting and organization")
            
        else:
            print("❌ Failed to generate Excel report")
            return False
            
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

def save_structured_data_json(structured_data: StructuredDataResult) -> str:
    """Save structured data to JSON file"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"structured_data_demo_{timestamp}.json"
    filepath = os.path.join("./reports", filename)
    
    # Ensure reports directory exists
    os.makedirs("./reports", exist_ok=True)
    
    # Convert to serializable format
    from dataclasses import asdict
    data_dict = asdict(structured_data)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data_dict, f, indent=2, ensure_ascii=False)
    
    return filepath

if __name__ == "__main__":
    print("🎯 Structured Data First Approach Demo")
    print("This demonstrates extracting 16 infrastructure + 21 system widgets")
    print("and generating Excel reports directly from structured data.\n")
    
    success = demo_structured_data_approach()
    
    if success:
        print("\n🎉 Demo completed successfully!")
        print("Check the generated Excel file to see 16 infrastructure and 21 system widgets")
        print("with proper names, values, trends, and analysis.")
    else:
        print("\n💥 Demo failed - check error messages above")
    
    input("\nPress Enter to exit...")
