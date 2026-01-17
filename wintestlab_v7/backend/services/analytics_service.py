"""
Analytics Service for WinTestLab v7 Day 7.
Handles data aggregation, trend analysis, and dashboard metrics.
"""

import asyncio
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import structlog

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func, desc, text
from sqlalchemy.orm import selectinload

from core.database import get_db_session
from models.ml_models import (
    AnalyticsAggregation, TestExecutionMetric, MLPrediction,
    TestPatternAnalysis, AnomalyDetectionResult
)

logger = structlog.get_logger()


class AggregationType(Enum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    TEST_PLAN = "test_plan"
    ENVIRONMENT = "environment"
    BROWSER = "browser"


class TrendDirection(Enum):
    IMPROVING = "improving"
    DECLINING = "declining"
    STABLE = "stable"


class AnalyticsService:
    """Service for analytics aggregation and trend analysis."""
    
    def __init__(self):
        self.cache_ttl = 300  # 5 minutes cache TTL
        self.aggregation_cache = {}
    
    async def compute_daily_aggregations(
        self,
        date: Optional[datetime] = None,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Compute daily test execution aggregations."""
        try:
            if not date:
                date = datetime.utcnow().date()
            
            logger.info(f"Computing daily aggregations for {date}")
            
            start_date = datetime.combine(date, datetime.min.time())
            end_date = start_date + timedelta(days=1)
            
            # Get test execution metrics for the day
            stmt = select(TestExecutionMetric).where(
                and_(
                    TestExecutionMetric.created_at >= start_date,
                    TestExecutionMetric.created_at < end_date
                )
            )
            
            result = await db.execute(stmt)
            metrics = result.scalars().all()
            
            if not metrics:
                logger.info(f"No metrics found for {date}")
                return {"message": "No data found for the specified date"}
            
            # Convert to DataFrame for easier analysis
            df = pd.DataFrame([{
                "execution_id": m.execution_id,
                "test_case_id": m.test_case_id,
                "duration_ms": m.duration_ms,
                "cpu_usage_percent": m.cpu_usage_percent or 0,
                "memory_usage_mb": m.memory_usage_mb or 0,
                "network_requests_count": m.network_requests_count or 0,
                "test_complexity_score": m.test_complexity_score or 0.5,
                "step_count": m.step_count or 1,
                "retry_count": m.retry_count or 0,
                "browser_type": m.browser_type or "chromium"
            } for m in metrics])
            
            # Calculate aggregations
            aggregations = {
                "date": date.isoformat(),
                "total_count": len(df),
                "avg_duration_ms": float(df["duration_ms"].mean()),
                "median_duration_ms": float(df["duration_ms"].median()),
                "p95_duration_ms": float(df["duration_ms"].quantile(0.95)),
                "avg_cpu_usage": float(df["cpu_usage_percent"].mean()),
                "avg_memory_usage_mb": float(df["memory_usage_mb"].mean()),
                "avg_complexity_score": float(df["test_complexity_score"].mean()),
                "total_retries": int(df["retry_count"].sum()),
                "browser_distribution": df["browser_type"].value_counts().to_dict()
            }
            
            # Calculate trend compared to previous day
            trend_data = await self._calculate_daily_trend(date, aggregations, db)
            aggregations.update(trend_data)
            
            # Store aggregation in database
            await self._store_aggregation(
                "daily_metrics",
                AggregationType.DAILY.value,
                date.isoformat(),
                aggregations,
                start_date,
                end_date,
                db
            )
            
            logger.info(
                f"Daily aggregations computed",
                date=date.isoformat(),
                total_count=aggregations["total_count"],
                avg_duration=aggregations["avg_duration_ms"]
            )
            
            return aggregations
            
        except Exception as e:
            logger.error(f"Failed to compute daily aggregations", date=date, error=str(e))
            return {"error": str(e)}
    
    async def compute_test_plan_aggregations(
        self,
        test_plan_id: int,
        days_back: int = 30,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Compute aggregations for a specific test plan."""
        try:
            logger.info(f"Computing test plan aggregations for plan {test_plan_id}")
            
            cutoff_date = datetime.utcnow() - timedelta(days=days_back)
            
            # This would need to be adjusted based on your actual test execution model
            # For now, showing the structure assuming we can join with test executions
            
            # Get test execution metrics for this test plan
            # Note: This query would need to be adjusted based on your schema
            stmt = text("""
                SELECT tem.* FROM test_execution_metrics tem
                JOIN test_executions te ON tem.execution_id = te.id
                WHERE te.test_plan_id = :test_plan_id
                AND tem.created_at > :cutoff_date
            """)
            
            # For now, we'll work with the basic metrics table
            stmt = select(TestExecutionMetric).where(
                TestExecutionMetric.created_at > cutoff_date
            )
            
            result = await db.execute(stmt)
            metrics = result.scalars().all()
            
            if not metrics:
                return {
                    "test_plan_id": test_plan_id,
                    "message": "No metrics found for this test plan"
                }
            
            # Convert to DataFrame
            df = pd.DataFrame([{
                "execution_id": m.execution_id,
                "test_case_id": m.test_case_id,
                "duration_ms": m.duration_ms,
                "cpu_usage_percent": m.cpu_usage_percent or 0,
                "memory_usage_mb": m.memory_usage_mb or 0,
                "retry_count": m.retry_count or 0,
                "created_at": m.created_at
            } for m in metrics])
            
            # Calculate aggregations
            aggregations = {
                "test_plan_id": test_plan_id,
                "analysis_period_days": days_back,
                "total_executions": len(df["execution_id"].unique()),
                "total_test_cases": len(df["test_case_id"].unique()),
                "total_runs": len(df),
                "performance": {
                    "avg_duration_ms": float(df["duration_ms"].mean()),
                    "median_duration_ms": float(df["duration_ms"].median()),
                    "p95_duration_ms": float(df["duration_ms"].quantile(0.95)),
                    "min_duration_ms": float(df["duration_ms"].min()),
                    "max_duration_ms": float(df["duration_ms"].max()),
                    "duration_std": float(df["duration_ms"].std())
                },
                "resource_usage": {
                    "avg_cpu_percent": float(df["cpu_usage_percent"].mean()),
                    "avg_memory_mb": float(df["memory_usage_mb"].mean())
                },
                "reliability": {
                    "total_retries": int(df["retry_count"].sum()),
                    "retry_rate": float(df["retry_count"].mean())
                }
            }
            
            # Analyze trends over time
            trends = await self._analyze_time_trends(df, days_back)
            aggregations["trends"] = trends
            
            # Test case performance analysis
            test_case_stats = df.groupby("test_case_id").agg({
                "duration_ms": ["mean", "std", "count"],
                "retry_count": "sum"
            }).round(2)
            
            aggregations["test_case_insights"] = {
                "total_test_cases": len(test_case_stats),
                "most_variable_cases": self._identify_variable_test_cases(test_case_stats),
                "performance_outliers": self._identify_performance_outliers(test_case_stats)
            }
            
            # Store aggregation
            await self._store_aggregation(
                "test_plan_metrics",
                AggregationType.TEST_PLAN.value,
                f"test_plan_{test_plan_id}",
                aggregations,
                cutoff_date,
                datetime.utcnow(),
                db
            )
            
            logger.info(
                f"Test plan aggregations computed",
                test_plan_id=test_plan_id,
                total_runs=aggregations["total_runs"],
                avg_duration=aggregations["performance"]["avg_duration_ms"]
            )
            
            return aggregations
            
        except Exception as e:
            logger.error(f"Failed to compute test plan aggregations", test_plan_id=test_plan_id, error=str(e))
            return {"error": str(e), "test_plan_id": test_plan_id}
    
    async def generate_dashboard_metrics(
        self,
        days_back: int = 7,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Generate comprehensive dashboard metrics."""
        try:
            logger.info("Generating dashboard metrics")
            
            cutoff_date = datetime.utcnow() - timedelta(days=days_back)
            
            # Get recent test execution metrics
            stmt = select(TestExecutionMetric).where(
                TestExecutionMetric.created_at > cutoff_date
            )
            result = await db.execute(stmt)
            metrics = result.scalars().all()
            
            # Get recent predictions
            stmt = select(MLPrediction).where(
                MLPrediction.predicted_at > cutoff_date
            )
            result = await db.execute(stmt)
            predictions = result.scalars().all()
            
            # Get recent anomalies
            stmt = select(AnomalyDetectionResult).where(
                AnomalyDetectionResult.detected_at > cutoff_date
            )
            result = await db.execute(stmt)
            anomalies = result.scalars().all()
            
            # Convert to DataFrames
            metrics_df = pd.DataFrame([{
                "execution_id": m.execution_id,
                "duration_ms": m.duration_ms,
                "cpu_usage_percent": m.cpu_usage_percent or 0,
                "memory_usage_mb": m.memory_usage_mb or 0,
                "retry_count": m.retry_count or 0,
                "created_at": m.created_at
            } for m in metrics]) if metrics else pd.DataFrame()
            
            dashboard = {
                "period": {
                    "start_date": cutoff_date.isoformat(),
                    "end_date": datetime.utcnow().isoformat(),
                    "days": days_back
                },
                "overview": {},
                "performance": {},
                "predictions": {},
                "anomalies": {},
                "trends": {},
                "generated_at": datetime.utcnow().isoformat()
            }
            
            if not metrics_df.empty:
                # Overview metrics
                dashboard["overview"] = {
                    "total_test_runs": len(metrics_df),
                    "unique_executions": len(metrics_df["execution_id"].unique()),
                    "avg_tests_per_day": round(len(metrics_df) / days_back, 2),
                    "total_retries": int(metrics_df["retry_count"].sum()),
                    "overall_retry_rate": round(float(metrics_df["retry_count"].mean()), 3)
                }
                
                # Performance metrics
                dashboard["performance"] = {
                    "avg_duration_ms": round(float(metrics_df["duration_ms"].mean()), 2),
                    "median_duration_ms": round(float(metrics_df["duration_ms"].median()), 2),
                    "p95_duration_ms": round(float(metrics_df["duration_ms"].quantile(0.95)), 2),
                    "duration_variability": round(float(metrics_df["duration_ms"].std()), 2),
                    "avg_cpu_usage": round(float(metrics_df["cpu_usage_percent"].mean()), 2),
                    "avg_memory_usage_mb": round(float(metrics_df["memory_usage_mb"].mean()), 2)
                }
                
                # Daily trend analysis
                daily_stats = metrics_df.groupby(metrics_df["created_at"].dt.date).agg({
                    "duration_ms": ["mean", "count"],
                    "retry_count": "sum"
                }).round(2)
                
                dashboard["trends"]["daily_performance"] = self._format_daily_trends(daily_stats)
                dashboard["trends"]["performance_direction"] = self._calculate_trend_direction(
                    daily_stats[("duration_ms", "mean")].values
                )
            
            # Prediction metrics
            if predictions:
                prediction_stats = self._analyze_prediction_metrics(predictions)
                dashboard["predictions"] = prediction_stats
            
            # Anomaly metrics
            if anomalies:
                anomaly_stats = self._analyze_anomaly_metrics(anomalies)
                dashboard["anomalies"] = anomaly_stats
            
            logger.info(
                f"Dashboard metrics generated",
                total_runs=dashboard["overview"].get("total_test_runs", 0),
                anomalies=len(anomalies),
                predictions=len(predictions)
            )
            
            return dashboard
            
        except Exception as e:
            logger.error("Failed to generate dashboard metrics", error=str(e))
            return {"error": str(e)}
    
    async def get_trend_analysis(
        self,
        metric_name: str,
        days_back: int = 30,
        aggregation_level: str = "daily",
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Get detailed trend analysis for a specific metric."""
        try:
            logger.info(f"Generating trend analysis for {metric_name}")
            
            cutoff_date = datetime.utcnow() - timedelta(days=days_back)
            
            # Get aggregations for the specified period
            stmt = select(AnalyticsAggregation).where(
                and_(
                    AnalyticsAggregation.metric_name == metric_name,
                    AnalyticsAggregation.aggregation_type == aggregation_level,
                    AnalyticsAggregation.period_start > cutoff_date
                )
            ).order_by(AnalyticsAggregation.period_start)
            
            result = await db.execute(stmt)
            aggregations = result.scalars().all()
            
            if not aggregations:
                # If no stored aggregations, compute from raw metrics
                return await self._compute_trend_from_raw_data(metric_name, days_back, db)
            
            # Extract time series data
            dates = [agg.period_start.date() for agg in aggregations]
            values = []
            
            for agg in aggregations:
                if metric_name == "avg_duration_ms":
                    values.append(agg.avg_duration_ms)
                elif metric_name == "success_rate":
                    values.append(agg.success_rate)
                elif metric_name == "total_count":
                    values.append(agg.total_count)
                else:
                    # Try to get from detailed_metrics JSON
                    detailed = agg.detailed_metrics or {}
                    values.append(detailed.get(metric_name, 0))
            
            if not values or len(values) < 2:
                return {"error": "Insufficient data for trend analysis"}
            
            # Calculate trend statistics
            trend_analysis = {
                "metric_name": metric_name,
                "period": {
                    "start_date": dates[0].isoformat(),
                    "end_date": dates[-1].isoformat(),
                    "data_points": len(values)
                },
                "statistics": {
                    "current_value": values[-1],
                    "previous_value": values[-2] if len(values) > 1 else values[0],
                    "min_value": min(values),
                    "max_value": max(values),
                    "mean_value": np.mean(values),
                    "std_value": np.std(values)
                },
                "trend": {},
                "forecasting": {},
                "data_series": list(zip([d.isoformat() for d in dates], values))
            }
            
            # Calculate trend direction and strength
            trend_analysis["trend"] = self._calculate_detailed_trend(values)
            
            # Simple forecasting (linear extrapolation)
            trend_analysis["forecasting"] = self._simple_forecast(values, forecast_days=7)
            
            # Identify significant changes
            trend_analysis["change_points"] = self._identify_change_points(values, dates)
            
            logger.info(f"Trend analysis completed for {metric_name}")
            return trend_analysis
            
        except Exception as e:
            logger.error(f"Failed to generate trend analysis", metric_name=metric_name, error=str(e))
            return {"error": str(e), "metric_name": metric_name}
    
    async def compute_test_stability_metrics(
        self,
        test_case_ids: Optional[List[int]] = None,
        days_back: int = 30,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Compute stability metrics for test cases."""
        try:
            logger.info("Computing test stability metrics")
            
            cutoff_date = datetime.utcnow() - timedelta(days=days_back)
            
            # Get test execution metrics
            stmt = select(TestExecutionMetric).where(
                TestExecutionMetric.created_at > cutoff_date
            )
            
            if test_case_ids:
                stmt = stmt.where(TestExecutionMetric.test_case_id.in_(test_case_ids))
            
            result = await db.execute(stmt)
            metrics = result.scalars().all()
            
            if not metrics:
                return {"message": "No metrics found for stability analysis"}
            
            # Group by test case for analysis
            test_case_data = {}
            for metric in metrics:
                case_id = metric.test_case_id
                if case_id not in test_case_data:
                    test_case_data[case_id] = []
                
                test_case_data[case_id].append({
                    "duration_ms": metric.duration_ms,
                    "retry_count": metric.retry_count or 0,
                    "cpu_usage": metric.cpu_usage_percent or 0,
                    "memory_usage": metric.memory_usage_mb or 0,
                    "created_at": metric.created_at
                })
            
            stability_results = {
                "analysis_period_days": days_back,
                "test_cases_analyzed": len(test_case_data),
                "stability_metrics": {},
                "overall_stability": {},
                "recommendations": []
            }
            
            stability_scores = []
            variability_scores = []
            
            for test_case_id, runs in test_case_data.items():
                if len(runs) < 3:  # Need at least 3 runs for meaningful analysis
                    continue
                
                durations = [run["duration_ms"] for run in runs]
                retry_counts = [run["retry_count"] for run in runs]
                
                # Calculate stability metrics
                duration_cv = np.std(durations) / np.mean(durations) if np.mean(durations) > 0 else 0
                retry_rate = np.mean(retry_counts)
                
                # Stability score (lower variability = higher stability)
                stability_score = max(0, 1 - duration_cv)  # 1 = perfectly stable, 0 = highly variable
                
                case_metrics = {
                    "test_case_id": test_case_id,
                    "run_count": len(runs),
                    "duration_stats": {
                        "mean_ms": round(np.mean(durations), 2),
                        "std_ms": round(np.std(durations), 2),
                        "coefficient_of_variation": round(duration_cv, 3),
                        "min_ms": min(durations),
                        "max_ms": max(durations)
                    },
                    "reliability": {
                        "retry_rate": round(retry_rate, 3),
                        "total_retries": sum(retry_counts),
                        "success_rate": round(1 - min(retry_rate, 1), 3)  # Approximation
                    },
                    "stability_score": round(stability_score, 3),
                    "stability_category": self._categorize_stability(stability_score),
                    "trend": self._analyze_duration_trend([run["duration_ms"] for run in runs])
                }
                
                stability_results["stability_metrics"][test_case_id] = case_metrics
                stability_scores.append(stability_score)
                variability_scores.append(duration_cv)
            
            # Overall stability analysis
            if stability_scores:
                stability_results["overall_stability"] = {
                    "average_stability_score": round(np.mean(stability_scores), 3),
                    "stability_std": round(np.std(stability_scores), 3),
                    "highly_stable_tests": sum(1 for s in stability_scores if s > 0.8),
                    "unstable_tests": sum(1 for s in stability_scores if s < 0.5),
                    "average_variability": round(np.mean(variability_scores), 3)
                }
                
                # Generate recommendations
                stability_results["recommendations"] = self._generate_stability_recommendations(
                    stability_results["stability_metrics"],
                    stability_results["overall_stability"]
                )
            
            logger.info(
                f"Stability analysis completed",
                tests_analyzed=len(test_case_data),
                avg_stability=stability_results["overall_stability"].get("average_stability_score", 0)
            )
            
            return stability_results
            
        except Exception as e:
            logger.error("Failed to compute stability metrics", error=str(e))
            return {"error": str(e)}
    
    # Private helper methods
    
    async def _calculate_daily_trend(
        self, 
        current_date: datetime.date, 
        current_agg: Dict[str, Any], 
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Calculate trend compared to previous day."""
        try:
            prev_date = current_date - timedelta(days=1)
            
            stmt = select(AnalyticsAggregation).where(
                and_(
                    AnalyticsAggregation.aggregation_type == AggregationType.DAILY.value,
                    AnalyticsAggregation.aggregation_key == prev_date.isoformat()
                )
            ).limit(1)
            
            result = await db.execute(stmt)
            prev_agg = result.scalar_one_or_none()
            
            if not prev_agg:
                return {"trend_direction": "stable", "trend_score": 0.0}
            
            # Compare key metrics
            current_duration = current_agg["avg_duration_ms"]
            prev_duration = prev_agg.avg_duration_ms
            
            if prev_duration > 0:
                duration_change = (current_duration - prev_duration) / prev_duration
                
                if duration_change < -0.05:  # 5% improvement
                    trend_direction = TrendDirection.IMPROVING.value
                elif duration_change > 0.05:  # 5% degradation
                    trend_direction = TrendDirection.DECLINING.value
                else:
                    trend_direction = TrendDirection.STABLE.value
                
                return {
                    "trend_direction": trend_direction,
                    "trend_score": round(duration_change, 3),
                    "duration_change_percent": round(duration_change * 100, 2)
                }
            
            return {"trend_direction": "stable", "trend_score": 0.0}
            
        except Exception as e:
            logger.error("Failed to calculate daily trend", error=str(e))
            return {"trend_direction": "stable", "trend_score": 0.0}
    
    async def _store_aggregation(
        self,
        metric_name: str,
        aggregation_type: str,
        aggregation_key: str,
        data: Dict[str, Any],
        period_start: datetime,
        period_end: datetime,
        db: AsyncSession
    ):
        """Store aggregation results in database."""
        try:
            # Check if aggregation already exists
            stmt = select(AnalyticsAggregation).where(
                and_(
                    AnalyticsAggregation.metric_name == metric_name,
                    AnalyticsAggregation.aggregation_type == aggregation_type,
                    AnalyticsAggregation.aggregation_key == aggregation_key
                )
            )
            result = await db.execute(stmt)
            existing = result.scalar_one_or_none()
            
            if existing:
                # Update existing aggregation
                existing.total_count = data.get("total_count", 0)
                existing.avg_duration_ms = data.get("avg_duration_ms")
                existing.median_duration_ms = data.get("median_duration_ms")
                existing.p95_duration_ms = data.get("p95_duration_ms")
                existing.detailed_metrics = data
                existing.computed_at = datetime.utcnow()
                existing.expires_at = datetime.utcnow() + timedelta(days=7)
            else:
                # Create new aggregation
                aggregation = AnalyticsAggregation(
                    metric_name=metric_name,
                    aggregation_type=aggregation_type,
                    aggregation_key=aggregation_key,
                    total_count=data.get("total_count", 0),
                    avg_duration_ms=data.get("avg_duration_ms"),
                    median_duration_ms=data.get("median_duration_ms"),
                    p95_duration_ms=data.get("p95_duration_ms"),
                    success_rate=data.get("success_rate"),
                    trend_direction=data.get("trend_direction"),
                    trend_score=data.get("trend_score"),
                    detailed_metrics=data,
                    period_start=period_start,
                    period_end=period_end,
                    expires_at=datetime.utcnow() + timedelta(days=7)
                )
                db.add(aggregation)
            
            await db.commit()
            
        except Exception as e:
            logger.error("Failed to store aggregation", error=str(e))
    
    async def _analyze_time_trends(self, df: pd.DataFrame, days_back: int) -> Dict[str, Any]:
        """Analyze trends over time in the data."""
        if df.empty:
            return {}
        
        # Group by day
        df["date"] = df["created_at"].dt.date
        daily_stats = df.groupby("date").agg({
            "duration_ms": ["mean", "std", "count"],
            "retry_count": "sum"
        }).round(2)
        
        if len(daily_stats) < 2:
            return {"message": "Insufficient data for trend analysis"}
        
        # Calculate trends
        duration_values = daily_stats[("duration_ms", "mean")].values
        trend_direction = self._calculate_trend_direction(duration_values)
        
        return {
            "duration_trend": trend_direction,
            "daily_test_count": daily_stats[("duration_ms", "count")].mean(),
            "performance_variability": daily_stats[("duration_ms", "std")].mean(),
            "total_analysis_days": len(daily_stats)
        }
    
    def _calculate_trend_direction(self, values: np.ndarray) -> str:
        """Calculate overall trend direction from a series of values."""
        if len(values) < 2:
            return "stable"
        
        # Simple linear regression slope
        x = np.arange(len(values))
        slope = np.polyfit(x, values, 1)[0]
        
        # Normalize by mean to get relative change
        mean_value = np.mean(values)
        relative_slope = slope / mean_value if mean_value > 0 else 0
        
        if relative_slope > 0.02:  # 2% positive trend
            return "declining"  # Higher duration = declining performance
        elif relative_slope < -0.02:  # 2% negative trend
            return "improving"  # Lower duration = improving performance
        else:
            return "stable"
    
    def _identify_variable_test_cases(self, stats_df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Identify test cases with high variability."""
        if stats_df.empty:
            return []
        
        # Calculate coefficient of variation
        stats_df["cv"] = stats_df[("duration_ms", "std")] / stats_df[("duration_ms", "mean")]
        
        # Get top 5 most variable test cases
        most_variable = stats_df.nlargest(5, "cv")
        
        return [
            {
                "test_case_id": int(idx),
                "coefficient_of_variation": round(float(row["cv"]), 3),
                "mean_duration_ms": round(float(row[("duration_ms", "mean")]), 2),
                "std_duration_ms": round(float(row[("duration_ms", "std")]), 2)
            }
            for idx, row in most_variable.iterrows()
            if not pd.isna(row["cv"])
        ]
    
    def _identify_performance_outliers(self, stats_df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Identify performance outlier test cases."""
        if stats_df.empty:
            return []
        
        mean_durations = stats_df[("duration_ms", "mean")]
        q75 = mean_durations.quantile(0.75)
        q25 = mean_durations.quantile(0.25)
        iqr = q75 - q25
        
        # Define outliers as values beyond 1.5 * IQR
        outlier_threshold = q75 + 1.5 * iqr
        
        outliers = stats_df[mean_durations > outlier_threshold]
        
        return [
            {
                "test_case_id": int(idx),
                "mean_duration_ms": round(float(row[("duration_ms", "mean")]), 2),
                "outlier_factor": round(float(row[("duration_ms", "mean")] / mean_durations.median()), 2)
            }
            for idx, row in outliers.head(10).iterrows()
        ]
    
    def _analyze_prediction_metrics(self, predictions: List) -> Dict[str, Any]:
        """Analyze ML prediction metrics."""
        if not predictions:
            return {}
        
        # Group by model name
        model_stats = {}
        for pred in predictions:
            model_name = pred.model_name
            if model_name not in model_stats:
                model_stats[model_name] = {
                    "total_predictions": 0,
                    "validated_predictions": 0,
                    "confidence_scores": [],
                    "accuracy_scores": []
                }
            
            model_stats[model_name]["total_predictions"] += 1
            if pred.confidence_score:
                model_stats[model_name]["confidence_scores"].append(pred.confidence_score)
            
            if pred.prediction_accuracy is not None:
                model_stats[model_name]["validated_predictions"] += 1
                model_stats[model_name]["accuracy_scores"].append(pred.prediction_accuracy)
        
        # Calculate summary statistics
        summary = {}
        for model_name, stats in model_stats.items():
            summary[model_name] = {
                "total_predictions": stats["total_predictions"],
                "validated_predictions": stats["validated_predictions"],
                "avg_confidence": round(np.mean(stats["confidence_scores"]), 3) if stats["confidence_scores"] else None,
                "avg_accuracy": round(np.mean(stats["accuracy_scores"]), 3) if stats["accuracy_scores"] else None
            }
        
        return {
            "total_predictions": len(predictions),
            "model_breakdown": summary,
            "overall_confidence": round(np.mean([p.confidence_score for p in predictions if p.confidence_score]), 3)
        }
    
    def _analyze_anomaly_metrics(self, anomalies: List) -> Dict[str, Any]:
        """Analyze anomaly detection metrics."""
        if not anomalies:
            return {}
        
        total_anomalies = len(anomalies)
        confirmed_anomalies = sum(1 for a in anomalies if a.investigation_status == "confirmed")
        false_positives = sum(1 for a in anomalies if a.investigation_status == "false_positive")
        
        # Group by anomaly type
        type_distribution = {}
        for anomaly in anomalies:
            atype = anomaly.anomaly_type or "unknown"
            type_distribution[atype] = type_distribution.get(atype, 0) + 1
        
        return {
            "total_anomalies": total_anomalies,
            "confirmed_anomalies": confirmed_anomalies,
            "false_positives": false_positives,
            "pending_investigation": total_anomalies - confirmed_anomalies - false_positives,
            "false_positive_rate": round(false_positives / total_anomalies, 3) if total_anomalies > 0 else 0,
            "type_distribution": type_distribution,
            "avg_anomaly_score": round(np.mean([a.anomaly_score for a in anomalies]), 3)
        }
    
    def _format_daily_trends(self, daily_stats: pd.DataFrame) -> List[Dict[str, Any]]:
        """Format daily trends for dashboard display."""
        if daily_stats.empty:
            return []
        
        trends = []
        for date, row in daily_stats.iterrows():
            trends.append({
                "date": date.isoformat(),
                "avg_duration_ms": round(float(row[("duration_ms", "mean")]), 2),
                "test_count": int(row[("duration_ms", "count")]),
                "total_retries": int(row[("retry_count", "sum")])
            })
        
        return trends
    
    def _calculate_detailed_trend(self, values: List[float]) -> Dict[str, Any]:
        """Calculate detailed trend analysis."""
        if len(values) < 2:
            return {"direction": "stable", "strength": 0.0}
        
        # Linear regression
        x = np.arange(len(values))
        coefficients = np.polyfit(x, values, 1)
        slope = coefficients[0]
        
        # Calculate trend strength (R-squared)
        y_pred = np.polyval(coefficients, x)
        ss_res = np.sum((values - y_pred) ** 2)
        ss_tot = np.sum((values - np.mean(values)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        
        # Determine direction
        mean_value = np.mean(values)
        relative_slope = slope / mean_value if mean_value > 0 else 0
        
        if relative_slope > 0.02:
            direction = "increasing"
        elif relative_slope < -0.02:
            direction = "decreasing"
        else:
            direction = "stable"
        
        return {
            "direction": direction,
            "strength": round(float(r_squared), 3),
            "slope": round(float(slope), 3),
            "relative_change_per_period": round(float(relative_slope), 3)
        }
    
    def _simple_forecast(self, values: List[float], forecast_days: int = 7) -> Dict[str, Any]:
        """Simple linear forecasting."""
        if len(values) < 3:
            return {"message": "Insufficient data for forecasting"}
        
        # Linear regression
        x = np.arange(len(values))
        coefficients = np.polyfit(x, values, 1)
        
        # Forecast future values
        future_x = np.arange(len(values), len(values) + forecast_days)
        forecast_values = np.polyval(coefficients, future_x)
        
        return {
            "method": "linear_regression",
            "forecast_periods": forecast_days,
            "forecasted_values": [round(float(v), 2) for v in forecast_values],
            "trend_slope": round(float(coefficients[0]), 3)
        }
    
    def _identify_change_points(self, values: List[float], dates: List[datetime.date]) -> List[Dict[str, Any]]:
        """Identify significant change points in the time series."""
        if len(values) < 5:
            return []
        
        change_points = []
        
        # Simple change point detection: look for large jumps
        for i in range(1, len(values) - 1):
            prev_avg = np.mean(values[max(0, i-2):i])
            next_avg = np.mean(values[i+1:min(len(values), i+3)])
            current_value = values[i]
            
            # Check if current value is significantly different
            if prev_avg > 0 and abs(current_value - prev_avg) / prev_avg > 0.2:  # 20% change
                change_points.append({
                    "date": dates[i].isoformat(),
                    "value": round(current_value, 2),
                    "previous_avg": round(prev_avg, 2),
                    "change_magnitude": round((current_value - prev_avg) / prev_avg, 3),
                    "change_type": "increase" if current_value > prev_avg else "decrease"
                })
        
        return change_points[:10]  # Limit to top 10 change points
    
    def _categorize_stability(self, stability_score: float) -> str:
        """Categorize stability score into levels."""
        if stability_score >= 0.8:
            return "highly_stable"
        elif stability_score >= 0.6:
            return "stable"
        elif stability_score >= 0.4:
            return "moderate"
        else:
            return "unstable"
    
    def _analyze_duration_trend(self, durations: List[float]) -> str:
        """Analyze trend in duration values."""
        if len(durations) < 3:
            return "insufficient_data"
        
        # Simple trend analysis
        recent_half = durations[len(durations)//2:]
        earlier_half = durations[:len(durations)//2]
        
        recent_avg = np.mean(recent_half)
        earlier_avg = np.mean(earlier_half)
        
        if recent_avg > earlier_avg * 1.1:  # 10% increase
            return "slowing_down"
        elif recent_avg < earlier_avg * 0.9:  # 10% decrease
            return "speeding_up"
        else:
            return "stable"
    
    def _generate_stability_recommendations(
        self, 
        stability_metrics: Dict[str, Any], 
        overall_stability: Dict[str, Any]
    ) -> List[str]:
        """Generate recommendations based on stability analysis."""
        recommendations = []
        
        unstable_tests = overall_stability.get("unstable_tests", 0)
        total_tests = len(stability_metrics)
        
        if total_tests > 0:
            unstable_percentage = unstable_tests / total_tests
            
            if unstable_percentage > 0.2:  # More than 20% unstable
                recommendations.append(
                    f"High instability detected: {unstable_tests}/{total_tests} tests are unstable. "
                    "Consider reviewing test implementation and environment factors."
                )
            
            avg_stability = overall_stability.get("average_stability_score", 0)
            if avg_stability < 0.6:
                recommendations.append(
                    "Overall stability is below recommended threshold. "
                    "Focus on reducing test execution variability."
                )
            
            # Identify specific problematic tests
            very_unstable = [
                test_id for test_id, metrics in stability_metrics.items()
                if metrics.get("stability_score", 1) < 0.3
            ]
            
            if very_unstable:
                recommendations.append(
                    f"Tests requiring immediate attention: {', '.join(map(str, very_unstable[:5]))}. "
                    "These tests show very high variability."
                )
        
        if not recommendations:
            recommendations.append("Test stability is within acceptable ranges. Continue monitoring.")
        
        return recommendations
    
    async def _compute_trend_from_raw_data(
        self, 
        metric_name: str, 
        days_back: int, 
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Compute trend analysis directly from raw metrics data."""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_back)
            
            stmt = select(TestExecutionMetric).where(
                TestExecutionMetric.created_at > cutoff_date
            )
            result = await db.execute(stmt)
            metrics = result.scalars().all()
            
            if not metrics:
                return {"error": "No raw data available"}
            
            # Group by day and calculate the requested metric
            df = pd.DataFrame([{
                "date": m.created_at.date(),
                "duration_ms": m.duration_ms,
                "retry_count": m.retry_count or 0
            } for m in metrics])
            
            daily_values = df.groupby("date").agg({
                "duration_ms": "mean",
                "retry_count": "sum"
            }).reset_index()
            
            if metric_name == "avg_duration_ms":
                values = daily_values["duration_ms"].values
            elif metric_name == "daily_retries":
                values = daily_values["retry_count"].values
            else:
                return {"error": f"Unsupported metric: {metric_name}"}
            
            dates = daily_values["date"].tolist()
            
            return {
                "metric_name": metric_name,
                "computed_from_raw_data": True,
                "period": {
                    "start_date": dates[0].isoformat(),
                    "end_date": dates[-1].isoformat(),
                    "data_points": len(values)
                },
                "trend": self._calculate_detailed_trend(values.tolist()),
                "data_series": list(zip([d.isoformat() for d in dates], values.tolist()))
            }
            
        except Exception as e:
            logger.error("Failed to compute trend from raw data", error=str(e))
            return {"error": str(e)}


# Global analytics service instance
analytics_service = AnalyticsService()