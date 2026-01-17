"""
WinTestLab v7.0 - Report Generation Service
Comprehensive report generation with multiple output formats
"""

import json
import logging
import asyncio
import io
import csv
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from dataclasses import asdict
import tempfile
import os

from ..database.models import Report, ReportMetric, ReportCategory, ReportFormat, ReportStatus
from ..database.database_manager import DatabaseManager
from ..core.reliability import with_retry, handle_errors

logger = logging.getLogger(__name__)

class ReportGenerationError(Exception):
    """Report generation specific errors"""
    pass

class ReportGenerator:
    """Service for generating reports in multiple formats"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self._templates = {}
        self._data_sources = {}
        
    async def generate_report(self, report_id: int, parameters: Dict[str, Any] = None, 
                            output_format: ReportFormat = ReportFormat.HTML) -> Dict[str, Any]:
        """Generate a report with specified parameters and format"""
        try:
            # Get report definition
            report = await self._get_report(report_id)
            if not report:
                raise ReportGenerationError(f"Report {report_id} not found")
                
            start_time = datetime.now()
            
            # Apply parameters and filters
            effective_params = self._merge_parameters(report, parameters or {})
            
            # Execute data queries
            report_data = await self._execute_queries(report, effective_params)
            
            # Generate output in requested format
            output = await self._generate_output(report, report_data, output_format)
            
            # Record metrics
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            await self._record_metrics(report_id, execution_time, len(report_data), True)
            
            # Update report execution stats
            await self._update_execution_stats(report_id, True, execution_time)
            
            return {
                'report_id': report_id,
                'format': output_format.value,
                'generated_at': start_time.isoformat(),
                'execution_time_ms': execution_time,
                'data_points': len(report_data),
                'output': output
            }
            
        except Exception as e:
            logger.error(f"Report generation failed for {report_id}: {str(e)}")
            execution_time = (datetime.now() - start_time).total_seconds() * 1000 if 'start_time' in locals() else 0
            await self._record_metrics(report_id, execution_time, 0, False, str(e))
            await self._update_execution_stats(report_id, False, execution_time)
            raise ReportGenerationError(f"Failed to generate report: {str(e)}")
    
    async def generate_scheduled_reports(self) -> List[Dict[str, Any]]:
        """Generate all scheduled reports that are due"""
        try:
            due_reports = await self._get_due_scheduled_reports()
            results = []
            
            for report in due_reports:
                try:
                    result = await self.generate_report(report.id, output_format=report.default_format)
                    
                    # Handle distribution if configured
                    if report.auto_distribute:
                        await self._distribute_report(report, result)
                    
                    # Update next execution time
                    await self._update_next_execution(report)
                    
                    results.append({
                        'report_id': report.id,
                        'status': 'success',
                        'result': result
                    })
                    
                except Exception as e:
                    logger.error(f"Scheduled report {report.id} failed: {str(e)}")
                    results.append({
                        'report_id': report.id,
                        'status': 'error',
                        'error': str(e)
                    })
            
            return results
            
        except Exception as e:
            logger.error(f"Scheduled report generation failed: {str(e)}")
            raise ReportGenerationError(f"Failed to generate scheduled reports: {str(e)}")
    
    async def export_report_data(self, report_id: int, parameters: Dict[str, Any] = None, 
                               export_format: str = 'csv') -> Dict[str, Any]:
        """Export raw report data in specified format"""
        try:
            report = await self._get_report(report_id)
            if not report:
                raise ReportGenerationError(f"Report {report_id} not found")
                
            effective_params = self._merge_parameters(report, parameters or {})
            report_data = await self._execute_queries(report, effective_params)
            
            if export_format.lower() == 'csv':
                output = self._export_to_csv(report_data)
                content_type = 'text/csv'
            elif export_format.lower() == 'json':
                output = json.dumps(report_data, indent=2, default=str)
                content_type = 'application/json'
            elif export_format.lower() == 'excel':
                output = await self._export_to_excel(report_data)
                content_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            else:
                raise ReportGenerationError(f"Unsupported export format: {export_format}")
            
            return {
                'report_id': report_id,
                'format': export_format,
                'content_type': content_type,
                'data': output,
                'records': len(report_data) if isinstance(report_data, list) else 1
            }
            
        except Exception as e:
            logger.error(f"Report export failed for {report_id}: {str(e)}")
            raise ReportGenerationError(f"Failed to export report data: {str(e)}")
    
    async def validate_report_template(self, template_config: Dict[str, Any]) -> Dict[str, Any]:
        """Validate report template configuration"""
        try:
            validation_result = {
                'valid': True,
                'errors': [],
                'warnings': []
            }
            
            # Check required fields
            required_fields = ['title', 'data_source', 'columns']
            for field in required_fields:
                if field not in template_config:
                    validation_result['errors'].append(f"Missing required field: {field}")
                    validation_result['valid'] = False
            
            # Validate data source
            if 'data_source' in template_config:
                data_source = template_config['data_source']
                if isinstance(data_source, dict) and 'query' in data_source:
                    # Basic SQL validation
                    query = data_source['query'].strip().upper()
                    if not query.startswith('SELECT'):
                        validation_result['errors'].append("Data source query must be a SELECT statement")
                        validation_result['valid'] = False
            
            # Validate columns configuration
            if 'columns' in template_config:
                columns = template_config['columns']
                if not isinstance(columns, list) or len(columns) == 0:
                    validation_result['errors'].append("Columns must be a non-empty list")
                    validation_result['valid'] = False
            
            # Check for performance concerns
            if 'data_source' in template_config:
                data_source = template_config['data_source']
                if isinstance(data_source, dict) and 'query' in data_source:
                    query = data_source['query'].upper()
                    if 'LIMIT' not in query:
                        validation_result['warnings'].append("Query lacks LIMIT clause - consider adding for performance")
            
            return validation_result
            
        except Exception as e:
            logger.error(f"Template validation failed: {str(e)}")
            return {
                'valid': False,
                'errors': [f"Validation error: {str(e)}"],
                'warnings': []
            }
    
    @with_retry(max_attempts=3)
    async def _get_report(self, report_id: int) -> Optional[Report]:
        """Get report by ID with retry logic"""
        async with self.db_manager.get_connection() as conn:
            cursor = await conn.execute(
                "SELECT * FROM reports WHERE id = ? AND status = 'active'", 
                (report_id,)
            )
            row = await cursor.fetchone()
            return Report.from_row(row) if row else None
    
    def _merge_parameters(self, report: Report, user_params: Dict[str, Any]) -> Dict[str, Any]:
        """Merge user parameters with report defaults"""
        merged = report.default_filters.copy()
        
        # Apply user parameters, validating against parameter definitions
        for param_def in report.parameters:
            param_name = param_def.get('name')
            if param_name and param_name in user_params:
                value = user_params[param_name]
                
                # Basic validation
                param_type = param_def.get('type', 'string')
                if param_type == 'date' and isinstance(value, str):
                    try:
                        value = datetime.fromisoformat(value)
                    except ValueError:
                        logger.warning(f"Invalid date parameter {param_name}: {value}")
                        continue
                
                merged[param_name] = value
        
        return merged
    
    @with_retry(max_attempts=2)
    async def _execute_queries(self, report: Report, parameters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Execute report queries with parameters"""
        try:
            template_config = report.template_config
            
            if 'data_source' not in template_config:
                return []
            
            data_source = template_config['data_source']
            
            if isinstance(data_source, dict) and 'query' in data_source:
                # Execute custom SQL query
                query = data_source['query']
                
                # Replace parameters in query (basic substitution)
                for param_name, param_value in parameters.items():
                    placeholder = f"${{{param_name}}}"
                    if placeholder in query:
                        if isinstance(param_value, str):
                            query = query.replace(placeholder, f"'{param_value}'")
                        else:
                            query = query.replace(placeholder, str(param_value))
                
                async with self.db_manager.get_connection() as conn:
                    cursor = await conn.execute(query)
                    rows = await cursor.fetchall()
                    return [dict(row) for row in rows]
            
            elif isinstance(data_source, str):
                # Use predefined analytics view
                return await self._query_analytics_view(data_source, parameters)
            
            return []
            
        except Exception as e:
            logger.error(f"Query execution failed: {str(e)}")
            raise ReportGenerationError(f"Failed to execute report queries: {str(e)}")
    
    async def _query_analytics_view(self, view_name: str, parameters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Query predefined analytics views"""
        try:
            # Build WHERE clause from parameters
            where_conditions = []
            query_params = []
            
            # Common parameter mappings
            if 'start_date' in parameters:
                where_conditions.append("created_at >= ?")
                query_params.append(parameters['start_date'])
            
            if 'end_date' in parameters:
                where_conditions.append("created_at <= ?")
                query_params.append(parameters['end_date'])
            
            if 'test_status' in parameters:
                where_conditions.append("status = ?")
                query_params.append(parameters['test_status'])
            
            where_clause = ""
            if where_conditions:
                where_clause = f"WHERE {' AND '.join(where_conditions)}"
            
            # Construct query based on view
            if view_name == 'ExecutionSummaries':
                query = f"""
                SELECT * FROM ExecutionSummaries 
                {where_clause}
                ORDER BY execution_date DESC
                LIMIT 1000
                """
            elif view_name == 'TestCoverage':
                query = f"""
                SELECT * FROM TestCoverage
                {where_clause}
                ORDER BY coverage_percentage DESC
                LIMIT 1000
                """
            elif view_name == 'PerformanceTrends':
                query = f"""
                SELECT * FROM PerformanceTrends
                {where_clause}
                ORDER BY trend_date DESC
                LIMIT 1000
                """
            else:
                raise ReportGenerationError(f"Unknown analytics view: {view_name}")
            
            async with self.db_manager.get_connection() as conn:
                cursor = await conn.execute(query, query_params)
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Analytics view query failed: {str(e)}")
            raise ReportGenerationError(f"Failed to query analytics view: {str(e)}")
    
    async def _generate_output(self, report: Report, data: List[Dict[str, Any]], 
                             output_format: ReportFormat) -> str:
        """Generate report output in specified format"""
        try:
            if output_format == ReportFormat.HTML:
                return await self._generate_html_output(report, data)
            elif output_format == ReportFormat.CSV:
                return self._export_to_csv(data)
            elif output_format == ReportFormat.JSON:
                return json.dumps({
                    'report': {
                        'id': report.id,
                        'name': report.name,
                        'generated_at': datetime.now().isoformat()
                    },
                    'data': data
                }, indent=2, default=str)
            elif output_format == ReportFormat.PDF:
                return await self._generate_pdf_output(report, data)
            elif output_format == ReportFormat.EXCEL:
                return await self._export_to_excel(data)
            else:
                raise ReportGenerationError(f"Unsupported output format: {output_format}")
                
        except Exception as e:
            logger.error(f"Output generation failed: {str(e)}")
            raise ReportGenerationError(f"Failed to generate output: {str(e)}")
    
    async def _generate_html_output(self, report: Report, data: List[Dict[str, Any]]) -> str:
        """Generate HTML report output"""
        template_config = report.template_config
        title = template_config.get('title', report.name)
        columns = template_config.get('columns', [])
        
        # Basic HTML template
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{title}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                table {{ border-collapse: collapse; width: 100%; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #f2f2f2; }}
                .report-header {{ margin-bottom: 20px; }}
                .report-meta {{ color: #666; font-size: 0.9em; }}
            </style>
        </head>
        <body>
            <div class="report-header">
                <h1>{title}</h1>
                <div class="report-meta">
                    Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br>
                    Records: {len(data)}
                </div>
            </div>
        """
        
        if data:
            # Create table
            html += "<table><thead><tr>"
            
            # Table headers
            if columns:
                for col in columns:
                    col_name = col.get('name', col) if isinstance(col, dict) else col
                    html += f"<th>{col_name}</th>"
            else:
                # Use keys from first data row
                for key in data[0].keys():
                    html += f"<th>{key}</th>"
            
            html += "</tr></thead><tbody>"
            
            # Table rows
            for row in data:
                html += "<tr>"
                if columns:
                    for col in columns:
                        col_key = col.get('key', col) if isinstance(col, dict) else col
                        value = row.get(col_key, '')
                        html += f"<td>{str(value)}</td>"
                else:
                    for value in row.values():
                        html += f"<td>{str(value)}</td>"
                html += "</tr>"
            
            html += "</tbody></table>"
        else:
            html += "<p>No data available for this report.</p>"
        
        html += """
        </body>
        </html>
        """
        
        return html
    
    async def _generate_pdf_output(self, report: Report, data: List[Dict[str, Any]]) -> str:
        """Generate PDF report output (placeholder - requires PDF library)"""
        # For now, return HTML content as PDF generation requires additional dependencies
        html_content = await self._generate_html_output(report, data)
        return f"PDF Content (HTML): {html_content[:500]}..."
    
    def _export_to_csv(self, data: List[Dict[str, Any]]) -> str:
        """Export data to CSV format"""
        if not data:
            return ""
        
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
        
        return output.getvalue()
    
    async def _export_to_excel(self, data: List[Dict[str, Any]]) -> str:
        """Export data to Excel format (placeholder - requires openpyxl)"""
        # For now, return CSV content as Excel generation requires additional dependencies
        return self._export_to_csv(data)
    
    async def _record_metrics(self, report_id: int, execution_time: float, 
                            data_points: int, success: bool, error_message: str = None):
        """Record report execution metrics"""
        try:
            metric = ReportMetric(
                report_id=report_id,
                execution_timestamp=datetime.now(),
                execution_duration_ms=int(execution_time),
                data_points_processed=data_points,
                success=success,
                error_message=error_message,
                quality_score=1.0 if success else 0.0,
                completeness_score=1.0 if data_points > 0 else 0.0,
                freshness_score=1.0,  # Assume fresh data for now
                accuracy_score=1.0 if success else 0.0,
                created_at=datetime.now()
            )
            
            async with self.db_manager.get_connection() as conn:
                await conn.execute("""
                    INSERT INTO report_metrics (
                        report_id, execution_timestamp, execution_duration_ms,
                        data_points_processed, success, error_message,
                        quality_score, completeness_score, freshness_score,
                        accuracy_score, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    metric.report_id, metric.execution_timestamp,
                    metric.execution_duration_ms, metric.data_points_processed,
                    1 if metric.success else 0, metric.error_message,
                    metric.quality_score, metric.completeness_score,
                    metric.freshness_score, metric.accuracy_score,
                    metric.created_at
                ))
                await conn.commit()
                
        except Exception as e:
            logger.error(f"Failed to record metrics: {str(e)}")
    
    async def _update_execution_stats(self, report_id: int, success: bool, execution_time: float):
        """Update report execution statistics"""
        try:
            async with self.db_manager.get_connection() as conn:
                # Get current stats
                cursor = await conn.execute(
                    "SELECT execution_count, average_execution_time, success_rate, error_count FROM reports WHERE id = ?",
                    (report_id,)
                )
                row = await cursor.fetchone()
                
                if row:
                    current_count = row['execution_count']
                    current_avg = row['average_execution_time'] or 0
                    current_success_rate = row['success_rate']
                    current_errors = row['error_count']
                    
                    # Calculate new stats
                    new_count = current_count + 1
                    new_avg = ((current_avg * current_count) + execution_time) / new_count
                    new_errors = current_errors if success else current_errors + 1
                    new_success_rate = ((new_count - new_errors) / new_count) * 100
                    
                    # Update report
                    await conn.execute("""
                        UPDATE reports SET
                            execution_count = ?,
                            average_execution_time = ?,
                            success_rate = ?,
                            error_count = ?,
                            last_execution = ?,
                            updated_at = ?
                        WHERE id = ?
                    """, (
                        new_count, new_avg, new_success_rate, new_errors,
                        datetime.now(), datetime.now(), report_id
                    ))
                    await conn.commit()
                    
        except Exception as e:
            logger.error(f"Failed to update execution stats: {str(e)}")
    
    async def _get_due_scheduled_reports(self) -> List[Report]:
        """Get reports that are due for scheduled execution"""
        try:
            async with self.db_manager.get_connection() as conn:
                cursor = await conn.execute("""
                    SELECT * FROM reports 
                    WHERE is_scheduled = 1 
                    AND schedule_enabled = 1 
                    AND status = 'active'
                    AND (next_execution IS NULL OR next_execution <= ?)
                """, (datetime.now(),))
                rows = await cursor.fetchall()
                return [Report.from_row(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Failed to get scheduled reports: {str(e)}")
            return []
    
    async def _distribute_report(self, report: Report, result: Dict[str, Any]):
        """Distribute generated report (placeholder for email/notification)"""
        logger.info(f"Report {report.id} would be distributed to: {report.email_recipients}")
        # Implementation would send emails, save to shared folders, etc.
    
    async def _update_next_execution(self, report: Report):
        """Update next execution time for scheduled report"""
        try:
            if not report.schedule_expression:
                return
            
            # Basic cron parsing (simplified)
            # For now, assume daily execution
            next_execution = datetime.now() + timedelta(days=1)
            
            async with self.db_manager.get_connection() as conn:
                await conn.execute(
                    "UPDATE reports SET next_execution = ? WHERE id = ?",
                    (next_execution, report.id)
                )
                await conn.commit()
                
        except Exception as e:
            logger.error(f"Failed to update next execution: {str(e)}")