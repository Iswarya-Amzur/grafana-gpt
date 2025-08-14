#!/usr/bin/env python3
"""
Excel Export Module for LLM Analysis Reports

This module converts LLM-generated markdown reports to structured Excel files with:
- Infrastructure Widgets sheet
- System Widgets sheet  
- Summary sheet
- Formatted tables with colors and charts

Usage:
    from excel_export import ExcelReportGenerator
    
    generator = ExcelReportGenerator()
    excel_file = generator.generate_excel_report(analysis_result, widgets_data)
"""

import pandas as pd
import re
import os
import json
import logging
import traceback
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False
    print("Warning: openpyxl not available. Excel export disabled.")

from llm_analysis import WidgetData

logger = logging.getLogger(__name__)

# Enhanced helper function for better categorization
def _normalize_category(cat):
    """Normalize category names for better widget classification"""
    if not cat:
        return ''
    cat = cat.lower().strip()
    
    # Infrastructure categories
    if cat in ['infra', 'infrastructure', 'network', 'storage', 'database', 'db']:
        return 'infrastructure'
    
    # System categories (broader definition)
    if cat in ['sys', 'system', 'os', 'application', 'app', 'performance', 'reliability', 'container', 'observability']:
        return 'system'
        
    # Default fallback
    return cat

# Add this class if it doesn't exist
class WidgetTableRow:
    """Data structure for parsed widget table rows"""
    def __init__(self, widget_name="", category="", current_value="", 
                 min_value="", max_value="", trend="", status="", key_observations=""):
        self.widget_name = widget_name
        self.category = category
        self.current_value = current_value
        self.min_value = min_value
        self.max_value = max_value
        self.trend = trend
        self.status = status
        self.key_observations = key_observations

class MarkdownTableParser:
    """Parse markdown tables into structured data"""
    
    @staticmethod
    def parse_widget_table(markdown_text: str) -> List[WidgetTableRow]:
        """Extract widget data from markdown table"""
        rows = []
        in_table = False
        
        # Simple markdown table parser
        for line in markdown_text.split('\n'):
            line = line.strip()
            
            # Detect table header
            if '| Widget Name | Category | Current Value |' in line:
                in_table = True
                continue
            
            # Skip separator line
            if in_table and line.startswith('|') and '-+-' in line.replace(' ', ''):
                continue
            
            # Process data row
            if in_table and line.startswith('|') and '|' in line:
                # Split by | and remove empty strings
                columns = [col.strip() for col in line.split('|') if col.strip()]
                
                if len(columns) >= 6:  # Ensure we have minimum required columns
                    row = WidgetTableRow()
                    row.widget_name = columns[0] if len(columns) > 0 else ""
                    row.category = columns[1] if len(columns) > 1 else ""
                    row.current_value = columns[2] if len(columns) > 2 else ""
                    
                    # Handle min/max
                    min_max = columns[3] if len(columns) > 3 else ""
                    if '/' in min_max:
                        parts = min_max.split('/')
                        row.min_value = parts[0]
                        row.max_value = parts[1] if len(parts) > 1 else ""
                    
                    row.trend = columns[4] if len(columns) > 4 else ""
                    row.status = columns[5] if len(columns) > 5 else ""
                    row.key_observations = columns[6] if len(columns) > 6 else ""
                    
                    rows.append(row)
            
            # End of table
            elif in_table and not line.startswith('|'):
                in_table = False
        
        return rows
    
    @staticmethod
    def parse_summary_metrics(markdown_text: str) -> Dict[str, Any]:
        """Extract summary metrics from markdown"""
        metrics = {}
        
        # Look for common metrics
        for line in markdown_text.split('\n'):
            line = line.strip()
            
            # Look for metrics in format: **Metric Name**: Value
            if '**' in line and ':' in line:
                # Extract name and value
                parts = line.split(':', 1)
                if len(parts) == 2:
                    name = parts[0].replace('**', '').strip()
                    value = parts[1].strip()
                    metrics[name] = value
            
            # Look for performance score
            if 'Performance Score' in line or 'Score' in line:
                import re
                score_match = re.search(r'(\d+(?:\.\d+)?)\s*/\s*10', line)
                if score_match:
                    metrics['Performance Score'] = float(score_match.group(1))
        
        return metrics

class ExcelReportGenerator:
    """Generate Excel reports from Grafana analysis data"""
    
    def __init__(self, output_dir: str = None):
        """Initialize Excel report generator with optional output directory"""
        if not OPENPYXL_AVAILABLE:
            logger.warning("openpyxl is not available - Excel export disabled")
        
        self.output_dir = output_dir or os.getenv("REPORT_OUTPUT_DIR", "./reports")
        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)
        logger.info(f"Excel output directory: {os.path.abspath(self.output_dir)}")
    
    def generate_excel_from_structured_data(self, structured_widgets: List, infra_count: int = 16, system_count: int = 21) -> str:
        """
        Generate Excel report directly from structured widget data
        
        This implements the Structured Data First Approach:
        1. Extract data from source into structured format
        2. Generate Excel directly from structured data
        3. Skip markdown parsing entirely
        """
        if not OPENPYXL_AVAILABLE:
            raise ImportError("openpyxl is required for Excel export")
        
        logger.info(f"Generating Excel from {len(structured_widgets)} structured widgets")
        
        try:
            # Separate widgets by dashboard type
            infra_widgets = [w for w in structured_widgets if getattr(w, 'dashboard_type', '') == 'infrastructure']
            system_widgets = [w for w in structured_widgets if getattr(w, 'dashboard_type', '') == 'system']
            
            # Ensure we have the expected number of widgets
            if len(infra_widgets) < infra_count:
                logger.warning(f"Only {len(infra_widgets)} infrastructure widgets found, expected {infra_count}")
            if len(system_widgets) < system_count:
                logger.warning(f"Only {len(system_widgets)} system widgets found, expected {system_count}")
            
            # Convert structured widgets to Excel format with complete data
            all_widget_rows = []
            for widget in structured_widgets:
                # Use the enhanced conversion method for complete data
                row = self._convert_structured_to_widget_row(widget)
                all_widget_rows.append(row)
            
            logger.info(f"Converted {len(all_widget_rows)} widgets to Excel format with complete data")
            
            # Generate filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"grafana_structured_analysis_{timestamp}.xlsx"
            filepath = os.path.join(self.output_dir, filename)
            
            # Create workbook
            wb = Workbook()
            
            # Create enhanced summary sheet with all widgets
            self._create_enhanced_structured_summary_sheet(wb, all_widget_rows, infra_count, system_count)
            
            # Create enhanced separate sheets for infrastructure and system with complete data
            infra_widget_rows = [self._convert_structured_to_widget_row(w) for w in infra_widgets]
            system_widget_rows = [self._convert_structured_to_widget_row(w) for w in system_widgets]
            
            self._create_enhanced_infrastructure_sheet(wb, infra_widget_rows)
            self._create_enhanced_system_sheet(wb, system_widget_rows)
            
            # Remove default sheet
            if "Sheet" in wb.sheetnames:
                wb.remove(wb["Sheet"])
            
            # Save workbook
            wb.save(filepath)
            logger.info(f"Structured Excel report saved to {filepath}")
            
            return filepath
            
        except Exception as e:
            logger.error(f"Failed to generate structured Excel report: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None
            return None
    
    def _convert_structured_to_widget_row(self, structured_widget) -> WidgetTableRow:
        """Convert a structured widget to a WidgetTableRow with complete data"""
        # Extract all available attributes from structured widget
        widget_name = getattr(structured_widget, 'widget_name', 'Unknown Widget')
        category = getattr(structured_widget, 'category', 'Unknown')
        current_value = getattr(structured_widget, 'current_value', 'N/A')
        min_value = getattr(structured_widget, 'min_value', 'N/A')
        max_value = getattr(structured_widget, 'max_value', 'N/A')
        trend = getattr(structured_widget, 'trend', 'Unknown')
        status = getattr(structured_widget, 'status', 'Unknown')
        base_observations = getattr(structured_widget, 'key_observations', 'No observations available')
        
        # Enhance observations with additional structured data
        enhanced_observations = base_observations
        
        # Add severity information if available
        severity = getattr(structured_widget, 'severity', None)
        if severity and severity != 'Low' and severity not in enhanced_observations:
            enhanced_observations += f" | Severity: {severity}"
        
        # Add spike time if available
        spike_time = getattr(structured_widget, 'spike_time', '')
        if spike_time and spike_time not in enhanced_observations:
            enhanced_observations += f" | Spike detected at: {spike_time}"
        
        # Add confidence if available and meaningful
        confidence = getattr(structured_widget, 'confidence', None)
        if confidence and confidence > 0.7:  # Only show high confidence
            enhanced_observations += f" | Detection confidence: {confidence:.0%}"
        
        return WidgetTableRow(
            widget_name=widget_name,
            category=category,
            current_value=current_value,
            min_value=min_value,
            max_value=max_value,
            trend=trend,
            status=status,
            key_observations=enhanced_observations
        )
    
    def generate_excel_report(self, analysis_result: Dict[str, Any], widgets_data: List[WidgetData]) -> str:
        """Generate Excel report from analysis results and widget data"""
        if not OPENPYXL_AVAILABLE:
            raise ImportError("openpyxl is required for Excel export")
        
        # Guard: ensure analysis_result is a dict
        if not isinstance(analysis_result, dict):
            analysis_result = {"analysis": {}}
        
        try:
            # Get markdown from analysis result
            markdown_text = analysis_result.get("analysis", {}).get("raw_markdown", "")
            if not markdown_text:
                logger.warning("No markdown text in analysis result")
                markdown_text = self._generate_basic_markdown(widgets_data)
            
            # Parse markdown for structured data
            widget_rows = MarkdownTableParser.parse_widget_table(markdown_text)
            if not widget_rows:
                logger.warning("No widget rows parsed from markdown")
                widget_rows = self._create_widget_rows_from_data(widgets_data)
            
            # Parse summary metrics
            summary_metrics = MarkdownTableParser.parse_summary_metrics(markdown_text)
            
            # Generate filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"grafana_analysis_{timestamp}.xlsx"
            filepath = os.path.join(self.output_dir, filename)
            
            # Create workbook
            wb = Workbook()
            
            # Create single summary sheet (like screenshot)
            self._create_combined_summary_sheet(wb, widget_rows)
            
            # Optionally, keep old sheets
            # self._create_infrastructure_sheet(wb, widget_rows)
            # self._create_system_sheet(wb, widget_rows)
            
            # Remove default sheet
            if "Sheet" in wb.sheetnames:
                wb.remove(wb["Sheet"])
            
            # Save workbook
            wb.save(filepath)
            logger.info(f"Excel report saved to {filepath}")
            
            return filepath
            
        except Exception as e:
            logger.error(f"Failed to generate Excel report: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    def _generate_basic_markdown(self, widgets_data: List[WidgetData]) -> str:
        """Generate basic markdown if analysis result doesn't have any"""
        markdown = "## Widget Analysis Summary\n\n"
        markdown += "### Per-Widget Analysis Table\n"
        markdown += "| Widget Name | Category | Current Value | Min/Max | Trend | Status | Key Observations |\n"
        markdown += "|-------------|----------|---------------|---------|-------|--------|------------------|\n"
        
        for widget in widgets_data:
            min_max = f"{widget.min_value}/{widget.max_value}" if widget.min_value and widget.max_value else "N/A"
            status = "Warning" if "spike" in widget.trend.lower() else "OK"
            observations = f"Trend: {widget.trend}" if widget.trend else "No trend data"
            
            markdown += f"| {widget.widget_name} | {widget.category} | {widget.current_value} | {min_max} | {widget.trend} | {status} | {observations} |\n"
        
        return markdown
    
    def _create_widget_rows_from_data(self, widgets_data: List[WidgetData]) -> List[WidgetTableRow]:
        """Create widget table rows from widget data"""
        rows = []
        
        for widget in widgets_data:
            min_max = f"{widget.min_value}/{widget.max_value}" if widget.min_value and widget.max_value else "N/A"
            status = "Warning" if "spike" in widget.trend.lower() else "OK"
            observations = f"Trend: {widget.trend}" if widget.trend else "No trend data"
            
            row = WidgetTableRow(
                widget_name=widget.widget_name,
                category=widget.category,
                current_value=widget.current_value,
                min_value=widget.min_value,
                max_value=widget.max_value,
                trend=widget.trend,
                status=status,
                key_observations=observations
            )
            rows.append(row)
        
        return rows
    
    def _create_combined_summary_sheet(self, wb, widget_rows):
        """Create a single summary sheet with all widgets, like the provided screenshot"""
        ws = wb.create_sheet(title="Summary")
        # Add title
        ws['A1'] = "Daily Summary  " + datetime.now().strftime("%B %d, %Y (%H:%M)")
        ws['A1'].font = Font(size=14, bold=True)
        ws.merge_cells('A1:H1')
        # Add headers
        headers = [
            'Dashboard', 'Widget Category', 'Widget Name', 'Current Value / Trend Summary',
            'Min Value', 'Max Value', 'Observed Spikes / Anomalies', 'Comments / Insights'
        ]
        for col, header in enumerate(headers, start=1):
            cell = ws.cell(row=2, column=col)
            cell.value = header
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid")
        # Add data rows
        row = 3
        for widget in widget_rows:
            # Dashboard: Infra or System based on normalized category
            norm_cat = _normalize_category(widget.category)
            dashboard = 'Infra' if norm_cat == 'infrastructure' else 'System'
            ws.cell(row=row, column=1).value = dashboard
            ws.cell(row=row, column=2).value = widget.category
            ws.cell(row=row, column=3).value = widget.widget_name
            ws.cell(row=row, column=4).value = widget.current_value
            ws.cell(row=row, column=5).value = widget.min_value
            ws.cell(row=row, column=6).value = widget.max_value
            ws.cell(row=row, column=7).value = widget.trend
            ws.cell(row=row, column=8).value = widget.key_observations
            row += 1
        # Adjust column widths
        for col in range(1, 9):
            ws.column_dimensions[get_column_letter(col)].width = 22
        return ws
    
    def _create_infrastructure_sheet(self, wb, widget_rows):
        """Create infrastructure widgets sheet"""
        ws = wb.create_sheet(title="Infrastructure")
        
        # Add title
        ws['A1'] = "Infrastructure Metrics"
        ws['A1'].font = Font(size=14, bold=True)
        ws.merge_cells('A1:G1')
        
        # Add headers
        headers = ['Widget Name', 'Current Value', 'Min Value', 'Max Value', 
                  'Trend', 'Status', 'Observations']
        
        for col, header in enumerate(headers, start=1):
            cell = ws.cell(row=2, column=col)
            cell.value = header
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid")
        
        # Add data rows
        row = 3
        for widget in widget_rows:
            norm_cat = _normalize_category(widget.category)
            if norm_cat == 'infrastructure':
                ws.cell(row=row, column=1).value = widget.widget_name
                ws.cell(row=row, column=2).value = widget.current_value
                ws.cell(row=row, column=3).value = widget.min_value
                ws.cell(row=row, column=4).value = widget.max_value
                ws.cell(row=row, column=5).value = widget.trend
                ws.cell(row=row, column=6).value = widget.status
                ws.cell(row=row, column=7).value = widget.key_observations
                
                # Add conditional formatting for status
                if "critical" in widget.status.lower():
                    ws.cell(row=row, column=6).fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
                elif "warning" in widget.status.lower():
                    ws.cell(row=row, column=6).fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
                
                row += 1
        
        # Adjust column widths
        ws.column_dimensions['A'].width = 20
        ws.column_dimensions['B'].width = 15
        ws.column_dimensions['C'].width = 12
        ws.column_dimensions['D'].width = 12
        ws.column_dimensions['E'].width = 12
        ws.column_dimensions['F'].width = 15
        ws.column_dimensions['G'].width = 40
        
        return ws
    
    def _create_system_sheet(self, wb, widget_rows):
        """Create system widgets sheet"""
        ws = wb.create_sheet(title="System")
        
        # Add title
        ws['A1'] = "System Metrics"
        ws['A1'].font = Font(size=14, bold=True)
        ws.merge_cells('A1:G1')
        
        # Add headers
        headers = ['Widget Name', 'Current Value', 'Min Value', 'Max Value', 
                  'Trend', 'Status', 'Observations']
        
        for col, header in enumerate(headers, start=1):
            cell = ws.cell(row=2, column=col)
            cell.value = header
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid")
        
        # Add data rows
        row = 3
        for widget in widget_rows:
            norm_cat = _normalize_category(widget.category)
            if norm_cat == 'system':
                ws.cell(row=row, column=1).value = widget.widget_name
                ws.cell(row=row, column=2).value = widget.current_value
                ws.cell(row=row, column=3).value = widget.min_value
                ws.cell(row=row, column=4).value = widget.max_value
                ws.cell(row=row, column=5).value = widget.trend
                ws.cell(row=row, column=6).value = widget.status
                ws.cell(row=row, column=7).value = widget.key_observations
                
                # Add conditional formatting for status
                if "critical" in widget.status.lower():
                    ws.cell(row=row, column=6).fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
                elif "warning" in widget.status.lower():
                    ws.cell(row=row, column=6).fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
                
                row += 1
        
        # Adjust column widths
        ws.column_dimensions['A'].width = 20
        ws.column_dimensions['B'].width = 15
        ws.column_dimensions['C'].width = 12
        ws.column_dimensions['D'].width = 12
        ws.column_dimensions['E'].width = 12
        ws.column_dimensions['F'].width = 15
        ws.column_dimensions['G'].width = 40
        
        return ws


def _create_enhanced_structured_summary_sheet(self, wb, widget_rows: List[WidgetTableRow], infra_count: int, system_count: int):
    """Create enhanced structured summary sheet with complete widget data and better formatting"""
    ws = wb.create_sheet(title="Complete Analysis Summary")
    
    # Add title with widget counts
    ws['A1'] = f"📊 Grafana Complete Analysis Summary - {datetime.now().strftime('%B %d, %Y (%H:%M)')}"
    ws['A1'].font = Font(size=16, bold=True, color="2F75B5")
    ws.merge_cells('A1:J1')
    
    # Add widget count summary with enhanced formatting
    summary_text = f"🔧 Infrastructure: {infra_count} widgets | ⚙️ System: {system_count} widgets | 📊 Total: {len(widget_rows)} widgets"
    ws['A2'] = summary_text
    ws['A2'].font = Font(size=12, italic=True, color="70AD47")
    ws.merge_cells('A2:J2')
    
    # Add separator line
    ws['A3'] = "─" * 120
    ws['A3'].font = Font(color="D0D0D0")
    ws.merge_cells('A3:J3')
    
    # Add enhanced headers with more detail
    headers = [
        'Dashboard Type', 'Category', 'Widget Name', 'Current Value', 
        'Min Value', 'Max Value', 'Trend', 'Status', 'Severity/Priority', 'Detailed Observations'
    ]
    
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=col)
        cell.value = header
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="2F75B5", end_color="2F75B5", fill_type="solid")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = Border(
            left=Side(style="thin"), right=Side(style="thin"),
            top=Side(style="thin"), bottom=Side(style="thin")
        )
    
    # Add data rows with enhanced formatting
    row = 5
    infra_count_actual = 0
    system_count_actual = 0
    critical_count = 0
    warning_count = 0
    
    for widget in widget_rows:
        # Determine dashboard type with better logic
        norm_cat = _normalize_category(widget.category)
        if norm_cat == 'infrastructure' or widget.category.lower() in ['infrastructure', 'storage', 'network', 'database']:
            dashboard = 'Infrastructure'
            infra_count_actual += 1
        else:
            dashboard = 'System'
            system_count_actual += 1
        
        # Count status for summary
        if "critical" in widget.status.lower():
            critical_count += 1
        elif "warning" in widget.status.lower():
            warning_count += 1
        
        # Extract severity from observations if available
        severity_priority = "Normal"
        if "Severity: High" in widget.key_observations:
            severity_priority = "🔴 High Priority"
        elif "Severity: Medium" in widget.key_observations:
            severity_priority = "🟡 Medium Priority" 
        elif "critical" in widget.status.lower():
            severity_priority = "🔴 Critical"
        elif "warning" in widget.status.lower():
            severity_priority = "🟠 Warning"
        elif "info" in widget.status.lower():
            severity_priority = "🔵 Info"
        elif "ok" in widget.status.lower():
            severity_priority = "🟢 OK"
        
        # Fill data
        ws.cell(row=row, column=1).value = dashboard
        ws.cell(row=row, column=2).value = widget.category
        ws.cell(row=row, column=3).value = widget.widget_name
        ws.cell(row=row, column=4).value = widget.current_value
        ws.cell(row=row, column=5).value = widget.min_value
        ws.cell(row=row, column=6).value = widget.max_value
        ws.cell(row=row, column=7).value = widget.trend
        ws.cell(row=row, column=8).value = widget.status
        ws.cell(row=row, column=9).value = severity_priority
        ws.cell(row=row, column=10).value = widget.key_observations
        
        # Enhanced color coding based on status
        if "critical" in widget.status.lower():
            for col in range(1, 11):
                ws.cell(row=row, column=col).fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
        elif "warning" in widget.status.lower():
            for col in range(1, 11):
                ws.cell(row=row, column=col).fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
        elif "info" in widget.status.lower():
            for col in range(1, 11):
                ws.cell(row=row, column=col).fill = PatternFill(start_color="D4EDDA", end_color="D4EDDA", fill_type="solid")
        
        # Add borders to all cells
        for col in range(1, 11):
            ws.cell(row=row, column=col).border = Border(
                left=Side(style="thin"), right=Side(style="thin"),
                top=Side(style="thin"), bottom=Side(style="thin")
            )
        
        row += 1
    
    # Update the count summary with actual numbers and status counts
    enhanced_summary = f"🔧 Infrastructure: {infra_count_actual} | ⚙️ System: {system_count_actual} | 📊 Total: {len(widget_rows)} | ⚠️ Warnings: {warning_count} | 🚨 Critical: {critical_count}"
    ws['A2'] = enhanced_summary
    
    # Adjust column widths for better readability
    column_widths = [15, 18, 28, 20, 12, 12, 15, 12, 18, 50]
    for i, width in enumerate(column_widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = width
    
    # Freeze the header rows
    ws.freeze_panes = "A5"
    
    return ws

def _create_enhanced_infrastructure_sheet(self, wb, widget_rows):
    """Create enhanced infrastructure widgets sheet with complete data"""
    ws = wb.create_sheet(title="🔧 Infrastructure Details")
    
    # Add title
    ws['A1'] = f"🔧 Infrastructure Metrics - {len(widget_rows)} Widgets"
    ws['A1'].font = Font(size=14, bold=True, color="2F75B5")
    ws.merge_cells('A1:H1')
    
    # Add headers
    headers = ['Widget Name', 'Current Value', 'Min Value', 'Max Value', 
              'Trend', 'Status', 'Category', 'Detailed Analysis']
    
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(row=2, column=col)
        cell.value = header
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="70AD47", end_color="70AD47", fill_type="solid")
        cell.alignment = Alignment(horizontal="center")
    
    # Add data rows
    row = 3
    for widget in widget_rows:
        ws.cell(row=row, column=1).value = widget.widget_name
        ws.cell(row=row, column=2).value = widget.current_value
        ws.cell(row=row, column=3).value = widget.min_value
        ws.cell(row=row, column=4).value = widget.max_value
        ws.cell(row=row, column=5).value = widget.trend
        ws.cell(row=row, column=6).value = widget.status
        ws.cell(row=row, column=7).value = widget.category
        ws.cell(row=row, column=8).value = widget.key_observations
        
        # Color coding based on status
        if "critical" in widget.status.lower():
            for col in range(1, 9):
                ws.cell(row=row, column=col).fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
        elif "warning" in widget.status.lower():
            for col in range(1, 9):
                ws.cell(row=row, column=col).fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
        
        row += 1
    
    # Adjust column widths
    ws.column_dimensions['A'].width = 25
    ws.column_dimensions['B'].width = 18
    ws.column_dimensions['C'].width = 12
    ws.column_dimensions['D'].width = 12
    ws.column_dimensions['E'].width = 15
    ws.column_dimensions['F'].width = 12
    ws.column_dimensions['G'].width = 18
    ws.column_dimensions['H'].width = 45
    
    return ws

def _create_enhanced_system_sheet(self, wb, widget_rows):
    """Create enhanced system widgets sheet with complete data"""
    ws = wb.create_sheet(title="⚙️ System Details")
    
    # Add title
    ws['A1'] = f"⚙️ System Metrics - {len(widget_rows)} Widgets"
    ws['A1'].font = Font(size=14, bold=True, color="2F75B5")
    ws.merge_cells('A1:H1')
    
    # Add headers
    headers = ['Widget Name', 'Current Value', 'Min Value', 'Max Value', 
              'Trend', 'Status', 'Category', 'Detailed Analysis']
    
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(row=2, column=col)
        cell.value = header
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="FF6B35", end_color="FF6B35", fill_type="solid")
        cell.alignment = Alignment(horizontal="center")
    
    # Add data rows
    row = 3
    for widget in widget_rows:
        ws.cell(row=row, column=1).value = widget.widget_name
        ws.cell(row=row, column=2).value = widget.current_value
        ws.cell(row=row, column=3).value = widget.min_value
        ws.cell(row=row, column=4).value = widget.max_value
        ws.cell(row=row, column=5).value = widget.trend
        ws.cell(row=row, column=6).value = widget.status
        ws.cell(row=row, column=7).value = widget.category
        ws.cell(row=row, column=8).value = widget.key_observations
        
        # Color coding based on status
        if "critical" in widget.status.lower():
            for col in range(1, 9):
                ws.cell(row=row, column=col).fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
        elif "warning" in widget.status.lower():
            for col in range(1, 9):
                ws.cell(row=row, column=col).fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
        
        row += 1
    
    # Adjust column widths
    ws.column_dimensions['A'].width = 25
    ws.column_dimensions['B'].width = 18
    ws.column_dimensions['C'].width = 12
    ws.column_dimensions['D'].width = 12
    ws.column_dimensions['E'].width = 15
    ws.column_dimensions['F'].width = 12
    ws.column_dimensions['G'].width = 18
    ws.column_dimensions['H'].width = 45
    
    return ws

# Add these methods to ExcelReportGenerator class
ExcelReportGenerator._create_enhanced_infrastructure_sheet = _create_enhanced_infrastructure_sheet
ExcelReportGenerator._create_enhanced_system_sheet = _create_enhanced_system_sheet
ExcelReportGenerator._create_enhanced_structured_summary_sheet = _create_enhanced_structured_summary_sheet


def test_excel_export():
    """Test function for Excel export"""
    try:
        # Load sample analysis result
        sample_file = "./demo_reports/analysis_metadata_20250722_162828.json"
        
        if os.path.exists(sample_file):
            with open(sample_file, 'r') as f:
                sample_data = json.load(f)
            
            # Extract analysis result
            analysis_result = sample_data.get("analysis_result", {})
            
            # Create sample widget data
            widgets_data = []
            
            # Generate Excel report
            generator = ExcelReportGenerator()
            excel_file = generator.generate_excel_report(analysis_result, widgets_data)
            
            print(f"✅ Test Excel report generated: {excel_file}")
            return True
        else:
            print("❌ Sample data file not found")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False


if __name__ == "__main__":
    test_excel_export()
