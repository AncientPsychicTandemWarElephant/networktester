"""
WinTestLab v7.0 - Analytics Routes
Advanced analytics and metrics endpoints
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, Query, Path
from pydantic import BaseModel, Field

from ..models.responses import StandardResponse
from ..dependencies import get_current_authenticated_user, get_database_manager
from ...database.models import User, TestStatus, TestType
from ...database.database_manager import DatabaseManager
from ...services.metrics_service import MetricsService

logger = logging.getLogger(__name__)
router = APIRouter()

# Request/Response Models
class AnalyticsQuery(BaseModel):
    start_date: Optional[datetime] = Field(None, description="Start date for analysis")
    end_date: Optional[datetime] = Field(None, description="End date for analysis")
    test_suite_id: Optional[int] = Field(None, description="Filter by test suite")
    test_type: Optional[TestType] = Field(None, description="Filter by test type")
    group_by: Optional[str] = Field("day", description="Group by period: hour, day, week, month")
    include_trends: bool = Field(True, description="Include trend analysis")

class CoverageAnalysisQuery(BaseModel):
    test_suite_id: Optional[int] = None
    module_filter: Optional[str] = None
    include_gaps: bool = True
    detail_level: str = Field("summary", pattern="^(summary|detailed|full)$")

class PerformanceAnalysisQuery(BaseModel):
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    test_type: Optional[TestType] = None
    percentiles: List[int] = Field(default_factory=lambda: [50, 90, 95, 99])
    include_regression_analysis: bool = True


@router.get("/execution-summary", response_model=StandardResponse, summary="Get Execution Summary")
async def get_execution_summary(
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    test_suite_id: Optional[int] = Query(None, description="Filter by test suite"),
    group_by: str = Query("day", pattern="^(hour|day|week|month)$"),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Get test execution summary analytics"""
    try:
        # Default to last 30 days if no dates provided
        if not end_date:
            end_date = datetime.now()
        if not start_date:
            start_date = end_date - timedelta(days=30)
        
        async with db_manager.get_connection() as conn:
            # Build date grouping based on group_by parameter
            if group_by == "hour":
                date_format = "strftime('%Y-%m-%d %H:00:00', created_at)"
            elif group_by == "day":
                date_format = "DATE(created_at)"
            elif group_by == "week":
                date_format = "strftime('%Y-W%W', created_at)"
            else:  # month
                date_format = "strftime('%Y-%m', created_at)"
            
            where_conditions = ["created_at >= ?", "created_at <= ?"]
            params = [start_date, end_date]
            
            if test_suite_id:
                where_conditions.append("test_suite_id = ?")
                params.append(test_suite_id)
            
            where_clause = " AND ".join(where_conditions)
            
            # Get execution summary from ExecutionSummaries view
            cursor = await conn.execute(f"""
                SELECT 
                    {date_format} as period,
                    COUNT(*) as total_executions,
                    SUM(CASE WHEN status = 'passed' THEN 1 ELSE 0 END) as passed,
                    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed,
                    SUM(CASE WHEN status = 'skipped' THEN 1 ELSE 0 END) as skipped,
                    AVG(execution_time_ms) as avg_execution_time,
                    MIN(execution_time_ms) as min_execution_time,
                    MAX(execution_time_ms) as max_execution_time
                FROM test_results tr
                JOIN test_cases tc ON tr.test_case_id = tc.id
                WHERE {where_clause}
                GROUP BY {date_format}
                ORDER BY period ASC
            """, params)
            
            rows = await cursor.fetchall()
            
            # Calculate summary statistics
            summary_data = []
            total_executions = 0
            total_passed = 0
            total_failed = 0
            total_skipped = 0
            
            for row in rows:
                period_data = {
                    'period': row['period'],
                    'total_executions': row['total_executions'],
                    'passed': row['passed'],
                    'failed': row['failed'],
                    'skipped': row['skipped'],
                    'pass_rate': (row['passed'] / row['total_executions']) * 100 if row['total_executions'] > 0 else 0,
                    'avg_execution_time': row['avg_execution_time'],
                    'min_execution_time': row['min_execution_time'],
                    'max_execution_time': row['max_execution_time']
                }
                summary_data.append(period_data)
                
                total_executions += row['total_executions']
                total_passed += row['passed']
                total_failed += row['failed']
                total_skipped += row['skipped']
            
            # Overall summary
            overall_summary = {
                'total_executions': total_executions,
                'total_passed': total_passed,
                'total_failed': total_failed,
                'total_skipped': total_skipped,
                'overall_pass_rate': (total_passed / total_executions) * 100 if total_executions > 0 else 0,
                'period': f"{start_date.date()} to {end_date.date()}",
                'group_by': group_by
            }
            
            return StandardResponse(
                success=True,
                data={
                    'summary': overall_summary,
                    'time_series': summary_data,
                    'query_parameters': {
                        'start_date': start_date.isoformat(),
                        'end_date': end_date.isoformat(),
                        'test_suite_id': test_suite_id,
                        'group_by': group_by
                    }
                }
            )
            
    except Exception as e:
        logger.error(f"Failed to get execution summary: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get execution summary: {str(e)}")


@router.get("/coverage-analysis", response_model=StandardResponse, summary="Get Coverage Analysis")
async def get_coverage_analysis(
    test_suite_id: Optional[int] = Query(None, description="Filter by test suite"),
    module_filter: Optional[str] = Query(None, description="Filter by module name"),
    include_gaps: bool = Query(True, description="Include coverage gaps"),
    detail_level: str = Query("summary", pattern="^(summary|detailed|full)$"),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Get test coverage analysis"""
    try:
        metrics_service = MetricsService(db_manager)
        
        async with db_manager.get_connection() as conn:
            # Get coverage data from TestCoverage view
            where_conditions = []
            params = []
            
            if test_suite_id:
                where_conditions.append("ts.id = ?")
                params.append(test_suite_id)
                
            if module_filter:
                where_conditions.append("tc.name LIKE ?")
                params.append(f"%{module_filter}%")
            
            where_clause = "WHERE " + " AND ".join(where_conditions) if where_conditions else ""
            
            cursor = await conn.execute(f"""
                SELECT 
                    ts.id as test_suite_id,
                    ts.name as test_suite_name,
                    COUNT(DISTINCT tc.id) as total_test_cases,
                    COUNT(DISTINCT CASE WHEN tr.status = 'passed' THEN tc.id END) as covered_test_cases,
                    COUNT(DISTINCT CASE WHEN tr.status = 'failed' THEN tc.id END) as failed_test_cases,
                    COUNT(DISTINCT CASE WHEN tr.created_at >= DATE('now', '-7 days') THEN tc.id END) as recent_executions,
                    AVG(CASE WHEN tr.status = 'passed' THEN 1.0 ELSE 0.0 END) as pass_rate
                FROM test_suites ts
                LEFT JOIN test_cases tc ON ts.id = tc.test_suite_id
                LEFT JOIN test_results tr ON tc.id = tr.test_case_id
                {where_clause}
                GROUP BY ts.id, ts.name
                ORDER BY ts.name
            """, params)
            
            rows = await cursor.fetchall()
            
            coverage_data = []
            overall_stats = {
                'total_suites': 0,
                'total_test_cases': 0,
                'total_covered': 0,
                'overall_coverage_percentage': 0.0
            }
            
            for row in rows:
                total_cases = row['total_test_cases'] or 1  # Avoid division by zero
                covered_cases = row['covered_test_cases'] or 0
                coverage_percentage = (covered_cases / total_cases) * 100
                
                suite_data = {
                    'test_suite_id': row['test_suite_id'],
                    'test_suite_name': row['test_suite_name'],
                    'total_test_cases': row['total_test_cases'],
                    'covered_test_cases': covered_cases,
                    'failed_test_cases': row['failed_test_cases'],
                    'coverage_percentage': coverage_percentage,
                    'recent_executions': row['recent_executions'],
                    'pass_rate': (row['pass_rate'] or 0) * 100,
                    'coverage_status': 'good' if coverage_percentage >= 80 else 'moderate' if coverage_percentage >= 60 else 'poor'
                }
                
                # Add detailed information if requested
                if detail_level in ['detailed', 'full']:
                    # Get uncovered test cases if include_gaps is True
                    if include_gaps:
                        gap_cursor = await conn.execute("""
                            SELECT tc.id, tc.name 
                            FROM test_cases tc 
                            LEFT JOIN test_results tr ON tc.id = tr.test_case_id AND tr.status = 'passed'
                            WHERE tc.test_suite_id = ? AND tr.id IS NULL
                            ORDER BY tc.name
                        """, (row['test_suite_id'],))
                        
                        gaps = await gap_cursor.fetchall()
                        suite_data['coverage_gaps'] = [{'id': gap['id'], 'name': gap['name']} for gap in gaps]
                
                coverage_data.append(suite_data)
                
                overall_stats['total_suites'] += 1
                overall_stats['total_test_cases'] += row['total_test_cases'] or 0
                overall_stats['total_covered'] += covered_cases
            
            # Calculate overall coverage percentage
            if overall_stats['total_test_cases'] > 0:
                overall_stats['overall_coverage_percentage'] = (overall_stats['total_covered'] / overall_stats['total_test_cases']) * 100
            
            return StandardResponse(
                success=True,
                data={
                    'overall_statistics': overall_stats,
                    'coverage_by_suite': coverage_data,
                    'analysis_parameters': {
                        'test_suite_id': test_suite_id,
                        'module_filter': module_filter,
                        'include_gaps': include_gaps,
                        'detail_level': detail_level
                    }
                }
            )
            
    except Exception as e:
        logger.error(f"Failed to get coverage analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get coverage analysis: {str(e)}")


@router.get("/performance-trends", response_model=StandardResponse, summary="Get Performance Trends")
async def get_performance_trends(
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    test_type: Optional[TestType] = Query(None, description="Filter by test type"),
    include_regression: bool = Query(True, description="Include regression analysis"),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Get performance trend analysis"""
    try:
        # Default to last 30 days
        if not end_date:
            end_date = datetime.now()
        if not start_date:
            start_date = end_date - timedelta(days=30)
        
        async with db_manager.get_connection() as conn:
            where_conditions = ["tr.created_at >= ?", "tr.created_at <= ?"]
            params = [start_date, end_date]
            
            if test_type:
                where_conditions.append("tc.test_type = ?")
                params.append(test_type.value)
            
            where_clause = " AND ".join(where_conditions)
            
            # Get performance trends from PerformanceTrends view
            cursor = await conn.execute(f"""
                SELECT 
                    DATE(tr.created_at) as trend_date,
                    tc.test_type,
                    COUNT(*) as execution_count,
                    AVG(tr.execution_time_ms) as avg_execution_time,
                    MIN(tr.execution_time_ms) as min_execution_time,
                    MAX(tr.execution_time_ms) as max_execution_time,
                    PERCENTILE_90(tr.execution_time_ms) as p90_execution_time,
                    PERCENTILE_95(tr.execution_time_ms) as p95_execution_time
                FROM test_results tr
                JOIN test_cases tc ON tr.test_case_id = tc.id
                WHERE {where_clause}
                GROUP BY DATE(tr.created_at), tc.test_type
                ORDER BY trend_date ASC, tc.test_type
            """, params)
            
            rows = await cursor.fetchall()
            
            # Organize data by test type
            trends_by_type = {}
            
            for row in rows:
                test_type_key = row['test_type'] or 'UNKNOWN'
                
                if test_type_key not in trends_by_type:
                    trends_by_type[test_type_key] = {
                        'test_type': test_type_key,
                        'data_points': [],
                        'statistics': {
                            'total_executions': 0,
                            'avg_performance': 0,
                            'performance_trend': 'stable'
                        }
                    }
                
                data_point = {
                    'date': row['trend_date'],
                    'execution_count': row['execution_count'],
                    'avg_execution_time': row['avg_execution_time'],
                    'min_execution_time': row['min_execution_time'],
                    'max_execution_time': row['max_execution_time'],
                    'p90_execution_time': row.get('p90_execution_time', row['avg_execution_time']),
                    'p95_execution_time': row.get('p95_execution_time', row['avg_execution_time'])
                }
                
                trends_by_type[test_type_key]['data_points'].append(data_point)
                trends_by_type[test_type_key]['statistics']['total_executions'] += row['execution_count']
            
            # Calculate statistics and trends for each test type
            for test_type_key, trend_data in trends_by_type.items():
                data_points = trend_data['data_points']
                
                if len(data_points) > 0:
                    # Calculate average performance
                    total_avg_time = sum(dp['avg_execution_time'] or 0 for dp in data_points)
                    trend_data['statistics']['avg_performance'] = total_avg_time / len(data_points)
                    
                    # Simple trend analysis (compare first half vs second half)
                    if len(data_points) >= 4:
                        mid_point = len(data_points) // 2
                        first_half_avg = sum(dp['avg_execution_time'] or 0 for dp in data_points[:mid_point]) / mid_point
                        second_half_avg = sum(dp['avg_execution_time'] or 0 for dp in data_points[mid_point:]) / (len(data_points) - mid_point)
                        
                        change_percent = ((second_half_avg - first_half_avg) / first_half_avg) * 100 if first_half_avg > 0 else 0
                        
                        if change_percent > 10:
                            trend_data['statistics']['performance_trend'] = 'declining'
                        elif change_percent < -10:
                            trend_data['statistics']['performance_trend'] = 'improving'
                        else:
                            trend_data['statistics']['performance_trend'] = 'stable'
                        
                        trend_data['statistics']['trend_change_percent'] = change_percent
            
            # Overall performance summary
            overall_stats = {
                'analysis_period': f"{start_date.date()} to {end_date.date()}",
                'test_types_analyzed': len(trends_by_type),
                'total_data_points': sum(len(t['data_points']) for t in trends_by_type.values()),
                'performance_alerts': []
            }
            
            # Generate performance alerts
            for test_type_key, trend_data in trends_by_type.items():
                stats = trend_data['statistics']
                if stats['performance_trend'] == 'declining':
                    overall_stats['performance_alerts'].append({
                        'type': 'performance_degradation',
                        'test_type': test_type_key,
                        'message': f"{test_type_key} performance has declined by {stats.get('trend_change_percent', 0):.1f}%",
                        'severity': 'high' if stats.get('trend_change_percent', 0) > 25 else 'medium'
                    })
            
            return StandardResponse(
                success=True,
                data={
                    'overall_statistics': overall_stats,
                    'trends_by_test_type': list(trends_by_type.values()),
                    'analysis_parameters': {
                        'start_date': start_date.isoformat(),
                        'end_date': end_date.isoformat(),
                        'test_type': test_type.value if test_type else None,
                        'include_regression': include_regression
                    }
                }
            )
            
    except Exception as e:
        logger.error(f"Failed to get performance trends: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get performance trends: {str(e)}")


@router.get("/defect-density", response_model=StandardResponse, summary="Get Defect Density Analysis")
async def get_defect_density(
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    test_suite_id: Optional[int] = Query(None, description="Filter by test suite"),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Get defect density and quality analysis"""
    try:
        # Default to last 30 days
        if not end_date:
            end_date = datetime.now()
        if not start_date:
            start_date = end_date - timedelta(days=30)
        
        async with db_manager.get_connection() as conn:
            where_conditions = ["tr.created_at >= ?", "tr.created_at <= ?"]
            params = [start_date, end_date]
            
            if test_suite_id:
                where_conditions.append("tc.test_suite_id = ?")
                params.append(test_suite_id)
            
            where_clause = " AND ".join(where_conditions)
            
            # Get defect density analysis
            cursor = await conn.execute(f"""
                SELECT 
                    DATE(tr.created_at) as analysis_date,
                    COUNT(DISTINCT tr.id) as total_test_results,
                    COUNT(DISTINCT d.id) as total_defects,
                    COUNT(DISTINCT CASE WHEN d.severity = 'critical' THEN d.id END) as critical_defects,
                    COUNT(DISTINCT CASE WHEN d.severity = 'high' THEN d.id END) as high_defects,
                    COUNT(DISTINCT CASE WHEN d.severity = 'medium' THEN d.id END) as medium_defects,
                    COUNT(DISTINCT CASE WHEN d.severity = 'low' THEN d.id END) as low_defects,
                    COUNT(DISTINCT CASE WHEN tr.status = 'passed' THEN tr.id END) as passed_tests,
                    COUNT(DISTINCT CASE WHEN tr.status = 'failed' THEN tr.id END) as failed_tests
                FROM test_results tr
                JOIN test_cases tc ON tr.test_case_id = tc.id
                LEFT JOIN defects d ON tr.id = d.test_result_id
                WHERE {where_clause}
                GROUP BY DATE(tr.created_at)
                ORDER BY analysis_date ASC
            """, params)
            
            rows = await cursor.fetchall()
            
            defect_data = []
            overall_stats = {
                'total_tests': 0,
                'total_defects': 0,
                'overall_defect_density': 0.0,
                'overall_pass_rate': 0.0,
                'quality_score': 0.0
            }
            
            for row in rows:
                total_tests = row['total_test_results'] or 1
                defect_density = (row['total_defects'] / total_tests) * 100
                pass_rate = (row['passed_tests'] / total_tests) * 100
                
                # Calculate quality score (weighted by severity)
                critical_weight = (row['critical_defects'] or 0) * 4
                high_weight = (row['high_defects'] or 0) * 3
                medium_weight = (row['medium_defects'] or 0) * 2
                low_weight = (row['low_defects'] or 0) * 1
                
                weighted_defects = critical_weight + high_weight + medium_weight + low_weight
                quality_score = max(100 - (weighted_defects / total_tests) * 10 - ((100 - pass_rate) * 0.5), 0)
                
                day_data = {
                    'date': row['analysis_date'],
                    'total_test_results': total_tests,
                    'total_defects': row['total_defects'],
                    'defect_density': defect_density,
                    'defect_breakdown': {
                        'critical': row['critical_defects'] or 0,
                        'high': row['high_defects'] or 0,
                        'medium': row['medium_defects'] or 0,
                        'low': row['low_defects'] or 0
                    },
                    'pass_rate': pass_rate,
                    'quality_score': quality_score
                }
                
                defect_data.append(day_data)
                
                overall_stats['total_tests'] += total_tests
                overall_stats['total_defects'] += row['total_defects'] or 0
            
            # Calculate overall statistics
            if overall_stats['total_tests'] > 0:
                overall_stats['overall_defect_density'] = (overall_stats['total_defects'] / overall_stats['total_tests']) * 100
                
                # Calculate overall pass rate
                total_passed = sum(row['passed_tests'] or 0 for row in rows)
                overall_stats['overall_pass_rate'] = (total_passed / overall_stats['total_tests']) * 100
                
                # Calculate overall quality score
                overall_stats['quality_score'] = sum(day['quality_score'] for day in defect_data) / len(defect_data) if defect_data else 0
            
            return StandardResponse(
                success=True,
                data={
                    'overall_statistics': overall_stats,
                    'daily_analysis': defect_data,
                    'analysis_parameters': {
                        'start_date': start_date.isoformat(),
                        'end_date': end_date.isoformat(),
                        'test_suite_id': test_suite_id
                    }
                }
            )
            
    except Exception as e:
        logger.error(f"Failed to get defect density analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get defect density analysis: {str(e)}")


@router.get("/quality-score", response_model=StandardResponse, summary="Get Quality Score")
async def get_quality_score(
    test_suite_id: Optional[int] = Query(None, description="Filter by test suite"),
    period_days: int = Query(30, ge=1, le=365, description="Analysis period in days"),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Get overall quality score and metrics"""
    try:
        metrics_service = MetricsService(db_manager)
        
        # Get current dashboard metrics
        dashboard_metrics = await metrics_service.get_dashboard_metrics()
        
        # Calculate composite quality score
        execution_summary = dashboard_metrics.get('execution_summary', {})
        defects = dashboard_metrics.get('defects', {})
        
        pass_rate = execution_summary.get('pass_rate_24h', 0)
        avg_execution_time = execution_summary.get('avg_execution_time', 0)
        critical_defects = defects.get('critical_count', 0)
        total_defects = defects.get('total_week', 0)
        
        # Quality score calculation
        # Base score from pass rate (0-50 points)
        pass_rate_score = (pass_rate / 100) * 50
        
        # Performance score (0-25 points) - assumes good performance under 5000ms
        perf_score = max(25 - (avg_execution_time / 200), 0) if avg_execution_time else 25
        
        # Defect score (0-25 points) - penalize based on defects
        defect_penalty = min(critical_defects * 5 + total_defects * 2, 25)
        defect_score = max(25 - defect_penalty, 0)
        
        overall_quality_score = pass_rate_score + perf_score + defect_score
        
        # Calculate coverage percentage
        coverage_percentage = await metrics_service.calculate_coverage_percentage(test_suite_id)
        
        quality_metrics = {
            'overall_quality_score': round(overall_quality_score, 1),
            'components': {
                'pass_rate_score': round(pass_rate_score, 1),
                'performance_score': round(perf_score, 1),
                'defect_score': round(defect_score, 1)
            },
            'raw_metrics': {
                'pass_rate_percentage': pass_rate,
                'average_execution_time_ms': avg_execution_time,
                'critical_defects': critical_defects,
                'total_defects': total_defects,
                'coverage_percentage': round(coverage_percentage, 1)
            },
            'quality_grade': 'A' if overall_quality_score >= 90 else 'B' if overall_quality_score >= 80 else 'C' if overall_quality_score >= 70 else 'D' if overall_quality_score >= 60 else 'F',
            'recommendations': []
        }
        
        # Generate recommendations
        if pass_rate < 85:
            quality_metrics['recommendations'].append({
                'category': 'reliability',
                'priority': 'high',
                'message': 'Improve test pass rate by fixing failing tests and enhancing test stability'
            })
        
        if critical_defects > 0:
            quality_metrics['recommendations'].append({
                'category': 'defects',
                'priority': 'high',
                'message': f'Address {critical_defects} critical defects immediately'
            })
        
        if coverage_percentage < 80:
            quality_metrics['recommendations'].append({
                'category': 'coverage',
                'priority': 'medium',
                'message': f'Increase test coverage from {coverage_percentage:.1f}% to at least 80%'
            })
        
        if avg_execution_time > 5000:
            quality_metrics['recommendations'].append({
                'category': 'performance',
                'priority': 'medium',
                'message': 'Optimize test execution time for better efficiency'
            })
        
        return StandardResponse(
            success=True,
            data={
                'quality_metrics': quality_metrics,
                'analysis_parameters': {
                    'test_suite_id': test_suite_id,
                    'period_days': period_days,
                    'calculated_at': datetime.now().isoformat()
                }
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to get quality score: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get quality score: {str(e)}")


@router.get("/trend-analysis/{metric_type}", response_model=StandardResponse, summary="Get Trend Analysis")
async def get_trend_analysis(
    metric_type: str = Path(..., pattern="^(execution_trends|performance_trends|quality_trends)$"),
    period_days: int = Query(30, ge=1, le=365, description="Analysis period in days"),
    current_user: User = Depends(get_current_authenticated_user),
    db_manager: DatabaseManager = Depends(get_database_manager)
):
    """Get trend analysis for specific metrics"""
    try:
        metrics_service = MetricsService(db_manager)
        trend_data = await metrics_service.get_trend_analysis(metric_type, period_days)
        
        return StandardResponse(
            success=True,
            data={
                'metric_type': metric_type,
                'period_days': period_days,
                'trend_data': trend_data,
                'data_points': len(trend_data)
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to get trend analysis for {metric_type}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get trend analysis: {str(e)}")