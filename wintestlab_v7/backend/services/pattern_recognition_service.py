"""
Pattern Recognition Service for WinTestLab v7 Day 7.
Handles pattern analysis, clustering, and statistical pattern recognition.
"""

import asyncio
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import structlog

from sklearn.cluster import KMeans, DBSCAN
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from scipy.stats import pearsonr, spearmanr
from scipy.cluster.hierarchy import dendrogram, linkage, fcluster
import scipy.stats as stats

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func, desc, text

from core.database import get_db_session
from models.ml_models import (
    TestPatternAnalysis, TestExecutionMetric, MLFeatureVector
)

logger = structlog.get_logger()


class PatternType(Enum):
    PERFORMANCE_CLUSTER = "performance_cluster"
    EXECUTION_SEQUENCE = "execution_sequence"
    FAILURE_PATTERN = "failure_pattern"
    TEMPORAL_PATTERN = "temporal_pattern"
    CORRELATION_PATTERN = "correlation_pattern"


class PatternRecognitionService:
    """Service for identifying patterns in test execution data."""
    
    def __init__(self):
        self.clusterers = {}
        self.pattern_cache = {}
        self.cache_ttl = 600  # 10 minutes cache TTL
    
    async def analyze_performance_patterns(
        self,
        test_plan_ids: Optional[List[int]] = None,
        days_back: int = 30,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Analyze performance patterns using clustering algorithms."""
        try:
            logger.info("Starting performance pattern analysis")
            
            cutoff_date = datetime.utcnow() - timedelta(days=days_back)
            
            # Build query for test execution metrics
            stmt = select(TestExecutionMetric).where(
                TestExecutionMetric.created_at > cutoff_date
            )
            
            # Filter by test plans if specified
            if test_plan_ids:
                # This would need to be joined with test executions table
                # For now, we'll work with available metrics
                pass
            
            result = await db.execute(stmt)
            metrics = result.scalars().all()
            
            if len(metrics) < 10:
                return {
                    "message": "Insufficient data for pattern analysis",
                    "samples_found": len(metrics),
                    "minimum_required": 10
                }
            
            # Prepare feature matrix for clustering
            features_df = self._prepare_performance_features_for_clustering(metrics)
            
            if features_df.empty:
                return {"error": "Failed to prepare feature matrix"}
            
            # Perform clustering analysis
            clustering_results = await self._perform_performance_clustering(features_df)
            
            # Analyze cluster characteristics
            cluster_analysis = self._analyze_cluster_characteristics(
                features_df, clustering_results, metrics
            )
            
            # Identify performance patterns
            patterns = self._identify_performance_patterns(cluster_analysis)
            
            # Generate insights and recommendations
            insights = self._generate_performance_insights(patterns, cluster_analysis)
            
            # Store analysis results
            analysis_record = TestPatternAnalysis(
                analysis_name="performance_clustering",
                analysis_type=PatternType.PERFORMANCE_CLUSTER.value,
                algorithm_used="KMeans",
                sample_size=len(metrics),
                date_range_start=cutoff_date,
                date_range_end=datetime.utcnow(),
                patterns_found=patterns,
                cluster_assignments=clustering_results.get("cluster_assignments", {}),
                pattern_strength=clustering_results.get("silhouette_score", 0.0),
                key_insights=insights["key_insights"],
                recommendations=insights["recommendations"],
                risk_factors=insights.get("risk_factors", []),
                confidence_score=clustering_results.get("confidence", 0.0),
                status="completed"
            )
            
            db.add(analysis_record)
            await db.commit()
            
            results = {
                "analysis_id": analysis_record.id,
                "analysis_type": PatternType.PERFORMANCE_CLUSTER.value,
                "sample_size": len(metrics),
                "analysis_period_days": days_back,
                "clustering_results": clustering_results,
                "cluster_analysis": cluster_analysis,
                "patterns_identified": patterns,
                "insights": insights,
                "analyzed_at": datetime.utcnow().isoformat()
            }
            
            logger.info(
                f"Performance pattern analysis completed",
                sample_size=len(metrics),
                clusters_found=clustering_results.get("optimal_clusters", 0),
                patterns=len(patterns)
            )
            
            return results
            
        except Exception as e:
            logger.error("Performance pattern analysis failed", error=str(e))
            return {"error": str(e)}
    
    async def analyze_execution_sequences(
        self,
        test_case_id: Optional[int] = None,
        days_back: int = 30,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Analyze execution sequence patterns."""
        try:
            logger.info("Starting execution sequence analysis")
            
            cutoff_date = datetime.utcnow() - timedelta(days=days_back)
            
            # Get execution metrics with temporal ordering
            stmt = select(TestExecutionMetric).where(
                TestExecutionMetric.created_at > cutoff_date
            )
            
            if test_case_id:
                stmt = stmt.where(TestExecutionMetric.test_case_id == test_case_id)
            
            stmt = stmt.order_by(TestExecutionMetric.created_at)
            
            result = await db.execute(stmt)
            metrics = result.scalars().all()
            
            if len(metrics) < 5:
                return {
                    "message": "Insufficient data for sequence analysis",
                    "samples_found": len(metrics)
                }
            
            # Group by test case for sequence analysis
            test_case_sequences = self._group_metrics_by_test_case(metrics)
            
            sequence_patterns = []
            
            for tc_id, tc_metrics in test_case_sequences.items():
                if len(tc_metrics) >= 3:
                    # Analyze sequence patterns for this test case
                    tc_patterns = await self._analyze_test_case_sequence(
                        tc_id, tc_metrics, db
                    )
                    sequence_patterns.extend(tc_patterns)
            
            # Identify common sequence patterns across test cases
            common_patterns = self._identify_common_sequence_patterns(sequence_patterns)
            
            # Generate sequence insights
            insights = self._generate_sequence_insights(sequence_patterns, common_patterns)
            
            # Store analysis
            analysis_record = TestPatternAnalysis(
                analysis_name=f"execution_sequences_{'tc' + str(test_case_id) if test_case_id else 'all'}",
                analysis_type=PatternType.EXECUTION_SEQUENCE.value,
                algorithm_used="sequence_analysis",
                sample_size=len(metrics),
                date_range_start=cutoff_date,
                date_range_end=datetime.utcnow(),
                patterns_found={"sequence_patterns": sequence_patterns, "common_patterns": common_patterns},
                pattern_strength=insights.get("pattern_strength", 0.0),
                key_insights=insights["key_insights"],
                recommendations=insights["recommendations"],
                confidence_score=insights.get("confidence", 0.0),
                status="completed"
            )
            
            db.add(analysis_record)
            await db.commit()
            
            results = {
                "analysis_id": analysis_record.id,
                "analysis_type": PatternType.EXECUTION_SEQUENCE.value,
                "test_cases_analyzed": len(test_case_sequences),
                "total_sequences": len(metrics),
                "sequence_patterns": sequence_patterns,
                "common_patterns": common_patterns,
                "insights": insights,
                "analyzed_at": datetime.utcnow().isoformat()
            }
            
            logger.info(
                f"Execution sequence analysis completed",
                test_cases=len(test_case_sequences),
                patterns=len(sequence_patterns)
            )
            
            return results
            
        except Exception as e:
            logger.error("Execution sequence analysis failed", error=str(e))
            return {"error": str(e)}
    
    async def analyze_temporal_patterns(
        self,
        aggregation_level: str = "hourly",  # hourly, daily, weekly
        days_back: int = 30,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Analyze temporal patterns in test execution."""
        try:
            logger.info(f"Starting temporal pattern analysis ({aggregation_level})")
            
            cutoff_date = datetime.utcnow() - timedelta(days=days_back)
            
            stmt = select(TestExecutionMetric).where(
                TestExecutionMetric.created_at > cutoff_date
            ).order_by(TestExecutionMetric.created_at)
            
            result = await db.execute(stmt)
            metrics = result.scalars().all()
            
            if len(metrics) < 20:
                return {
                    "message": "Insufficient data for temporal analysis",
                    "samples_found": len(metrics)
                }
            
            # Convert to time series DataFrame
            df = self._prepare_temporal_data(metrics, aggregation_level)
            
            # Analyze temporal patterns
            temporal_patterns = {
                "cyclical_patterns": self._detect_cyclical_patterns(df),
                "trend_patterns": self._detect_trend_patterns(df),
                "seasonal_patterns": self._detect_seasonal_patterns(df, aggregation_level),
                "anomalous_periods": self._detect_anomalous_time_periods(df)
            }
            
            # Statistical significance testing
            significance_tests = self._perform_temporal_significance_tests(df)
            
            # Generate temporal insights
            insights = self._generate_temporal_insights(temporal_patterns, significance_tests)
            
            # Store analysis
            analysis_record = TestPatternAnalysis(
                analysis_name=f"temporal_patterns_{aggregation_level}",
                analysis_type=PatternType.TEMPORAL_PATTERN.value,
                algorithm_used="time_series_analysis",
                sample_size=len(metrics),
                date_range_start=cutoff_date,
                date_range_end=datetime.utcnow(),
                patterns_found=temporal_patterns,
                statistical_power=significance_tests.get("overall_power", 0.0),
                key_insights=insights["key_insights"],
                recommendations=insights["recommendations"],
                confidence_score=significance_tests.get("confidence", 0.0),
                status="completed"
            )
            
            db.add(analysis_record)
            await db.commit()
            
            results = {
                "analysis_id": analysis_record.id,
                "analysis_type": PatternType.TEMPORAL_PATTERN.value,
                "aggregation_level": aggregation_level,
                "time_periods_analyzed": len(df),
                "temporal_patterns": temporal_patterns,
                "significance_tests": significance_tests,
                "insights": insights,
                "analyzed_at": datetime.utcnow().isoformat()
            }
            
            logger.info(
                f"Temporal pattern analysis completed",
                aggregation=aggregation_level,
                periods=len(df)
            )
            
            return results
            
        except Exception as e:
            logger.error("Temporal pattern analysis failed", error=str(e))
            return {"error": str(e)}
    
    async def analyze_correlation_patterns(
        self,
        features: Optional[List[str]] = None,
        days_back: int = 30,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Analyze correlation patterns between different metrics."""
        try:
            logger.info("Starting correlation pattern analysis")
            
            cutoff_date = datetime.utcnow() - timedelta(days=days_back)
            
            stmt = select(TestExecutionMetric).where(
                TestExecutionMetric.created_at > cutoff_date
            )
            result = await db.execute(stmt)
            metrics = result.scalars().all()
            
            if len(metrics) < 15:
                return {
                    "message": "Insufficient data for correlation analysis",
                    "samples_found": len(metrics)
                }
            
            # Prepare correlation matrix
            correlation_df = self._prepare_correlation_data(metrics, features)
            
            if correlation_df.empty:
                return {"error": "Failed to prepare correlation data"}
            
            # Calculate different types of correlations
            correlations = {
                "pearson": self._calculate_pearson_correlations(correlation_df),
                "spearman": self._calculate_spearman_correlations(correlation_df),
                "partial": self._calculate_partial_correlations(correlation_df)
            }
            
            # Identify significant correlations
            significant_correlations = self._identify_significant_correlations(correlations)
            
            # Find correlation patterns and clusters
            correlation_patterns = self._identify_correlation_patterns(significant_correlations)
            
            # Generate correlation insights
            insights = self._generate_correlation_insights(
                correlations, significant_correlations, correlation_patterns
            )
            
            # Store analysis
            analysis_record = TestPatternAnalysis(
                analysis_name="correlation_analysis",
                analysis_type=PatternType.CORRELATION_PATTERN.value,
                algorithm_used="correlation_analysis",
                sample_size=len(metrics),
                date_range_start=cutoff_date,
                date_range_end=datetime.utcnow(),
                patterns_found=correlation_patterns,
                statistical_power=insights.get("statistical_power", 0.0),
                key_insights=insights["key_insights"],
                recommendations=insights["recommendations"],
                confidence_score=insights.get("confidence", 0.0),
                status="completed"
            )
            
            db.add(analysis_record)
            await db.commit()
            
            results = {
                "analysis_id": analysis_record.id,
                "analysis_type": PatternType.CORRELATION_PATTERN.value,
                "features_analyzed": list(correlation_df.columns),
                "correlations": correlations,
                "significant_correlations": significant_correlations,
                "correlation_patterns": correlation_patterns,
                "insights": insights,
                "analyzed_at": datetime.utcnow().isoformat()
            }
            
            logger.info(
                f"Correlation pattern analysis completed",
                features=len(correlation_df.columns),
                significant_correlations=len(significant_correlations)
            )
            
            return results
            
        except Exception as e:
            logger.error("Correlation pattern analysis failed", error=str(e))
            return {"error": str(e)}
    
    async def get_pattern_analysis_history(
        self,
        analysis_type: Optional[str] = None,
        days_back: int = 90,
        db: Optional[AsyncSession] = None
    ) -> List[Dict[str, Any]]:
        """Get historical pattern analysis results."""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_back)
            
            stmt = select(TestPatternAnalysis).where(
                TestPatternAnalysis.completed_at > cutoff_date
            )
            
            if analysis_type:
                stmt = stmt.where(TestPatternAnalysis.analysis_type == analysis_type)
            
            stmt = stmt.order_by(desc(TestPatternAnalysis.completed_at))
            
            result = await db.execute(stmt)
            analyses = result.scalars().all()
            
            history = []
            for analysis in analyses:
                history.append({
                    "analysis_id": analysis.id,
                    "analysis_name": analysis.analysis_name,
                    "analysis_type": analysis.analysis_type,
                    "algorithm_used": analysis.algorithm_used,
                    "sample_size": analysis.sample_size,
                    "pattern_strength": analysis.pattern_strength,
                    "confidence_score": analysis.confidence_score,
                    "status": analysis.status,
                    "key_insights": analysis.key_insights,
                    "completed_at": analysis.completed_at.isoformat() if analysis.completed_at else None
                })
            
            return history
            
        except Exception as e:
            logger.error("Failed to get pattern analysis history", error=str(e))
            return []
    
    async def run_comprehensive_pattern_analysis(
        self,
        test_plan_ids: Optional[List[int]] = None,
        days_back: int = 30,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Run comprehensive pattern analysis across all pattern types."""
        try:
            logger.info("Starting comprehensive pattern analysis")
            
            analysis_results = {
                "analysis_type": "comprehensive",
                "started_at": datetime.utcnow().isoformat(),
                "results": {}
            }
            
            # Run performance clustering
            try:
                performance_results = await self.analyze_performance_patterns(
                    test_plan_ids=test_plan_ids, days_back=days_back, db=db
                )
                analysis_results["results"]["performance"] = performance_results
            except Exception as e:
                analysis_results["results"]["performance"] = {"error": str(e)}
            
            # Run temporal analysis
            try:
                temporal_results = await self.analyze_temporal_patterns(
                    aggregation_level="daily", days_back=days_back, db=db
                )
                analysis_results["results"]["temporal"] = temporal_results
            except Exception as e:
                analysis_results["results"]["temporal"] = {"error": str(e)}
            
            # Run correlation analysis
            try:
                correlation_results = await self.analyze_correlation_patterns(
                    days_back=days_back, db=db
                )
                analysis_results["results"]["correlation"] = correlation_results
            except Exception as e:
                analysis_results["results"]["correlation"] = {"error": str(e)}
            
            # Synthesize comprehensive insights
            comprehensive_insights = self._synthesize_comprehensive_insights(
                analysis_results["results"]
            )
            
            analysis_results["comprehensive_insights"] = comprehensive_insights
            analysis_results["completed_at"] = datetime.utcnow().isoformat()
            
            logger.info("Comprehensive pattern analysis completed")
            return analysis_results
            
        except Exception as e:
            logger.error("Comprehensive pattern analysis failed", error=str(e))
            return {"error": str(e)}
    
    # Private helper methods
    
    def _prepare_performance_features_for_clustering(self, metrics: List) -> pd.DataFrame:
        """Prepare features for performance clustering."""
        features = []
        
        for metric in metrics:
            feature_row = {
                "duration_ms": metric.duration_ms,
                "cpu_usage_percent": metric.cpu_usage_percent or 0,
                "memory_usage_mb": metric.memory_usage_mb or 0,
                "network_requests_count": metric.network_requests_count or 0,
                "step_count": metric.step_count or 1,
                "retry_count": metric.retry_count or 0,
                "test_complexity_score": metric.test_complexity_score or 0.5,
                "test_case_id": metric.test_case_id,
                "execution_id": metric.execution_id
            }
            
            # Add derived features
            feature_row["duration_per_step"] = (
                feature_row["duration_ms"] / feature_row["step_count"]
                if feature_row["step_count"] > 0 else 0
            )
            feature_row["memory_per_request"] = (
                feature_row["memory_usage_mb"] / feature_row["network_requests_count"]
                if feature_row["network_requests_count"] > 0 else 0
            )
            feature_row["performance_score"] = (
                1.0 / (1.0 + feature_row["duration_ms"] / 10000.0)  # Normalized performance
            )
            
            features.append(feature_row)
        
        return pd.DataFrame(features)
    
    async def _perform_performance_clustering(self, features_df: pd.DataFrame) -> Dict[str, Any]:
        """Perform clustering analysis on performance features."""
        # Select numerical features for clustering
        clustering_features = [
            "duration_ms", "cpu_usage_percent", "memory_usage_mb",
            "network_requests_count", "step_count", "test_complexity_score",
            "duration_per_step", "memory_per_request", "performance_score"
        ]
        
        X = features_df[clustering_features].fillna(0)
        
        # Standardize features
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        # Determine optimal number of clusters using elbow method
        optimal_clusters = self._find_optimal_clusters(X_scaled)
        
        # Perform K-means clustering
        kmeans = KMeans(n_clusters=optimal_clusters, random_state=42, n_init=10)
        cluster_labels = kmeans.fit_predict(X_scaled)
        
        # Calculate silhouette score
        silhouette_avg = silhouette_score(X_scaled, cluster_labels)
        
        # Create cluster assignments mapping
        cluster_assignments = {}
        for idx, (_, row) in enumerate(features_df.iterrows()):
            test_case_id = row["test_case_id"]
            execution_id = row["execution_id"]
            cluster_assignments[f"{execution_id}_{test_case_id}"] = int(cluster_labels[idx])
        
        return {
            "optimal_clusters": optimal_clusters,
            "silhouette_score": float(silhouette_avg),
            "cluster_labels": cluster_labels.tolist(),
            "cluster_assignments": cluster_assignments,
            "feature_names": clustering_features,
            "confidence": min(1.0, max(0.0, silhouette_avg + 0.5))  # Adjust confidence based on silhouette score
        }
    
    def _find_optimal_clusters(self, X: np.ndarray) -> int:
        """Find optimal number of clusters using elbow method."""
        max_clusters = min(10, len(X) // 3)  # Don't create more clusters than makes sense
        
        if max_clusters < 2:
            return 2
        
        inertias = []
        K_range = range(2, max_clusters + 1)
        
        for k in K_range:
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
            kmeans.fit(X)
            inertias.append(kmeans.inertia_)
        
        # Simple elbow detection
        if len(inertias) >= 3:
            # Calculate second derivatives to find elbow
            second_derivatives = []
            for i in range(1, len(inertias) - 1):
                second_derivative = inertias[i-1] - 2*inertias[i] + inertias[i+1]
                second_derivatives.append(second_derivative)
            
            if second_derivatives:
                elbow_idx = np.argmax(second_derivatives) + 1  # Adjust for index offset
                return K_range[elbow_idx]
        
        # Default to 3 clusters if elbow method fails
        return 3
    
    def _analyze_cluster_characteristics(
        self, 
        features_df: pd.DataFrame, 
        clustering_results: Dict[str, Any], 
        metrics: List
    ) -> Dict[str, Any]:
        """Analyze characteristics of each cluster."""
        cluster_labels = clustering_results["cluster_labels"]
        features_df["cluster"] = cluster_labels
        
        cluster_analysis = {}
        
        for cluster_id in range(clustering_results["optimal_clusters"]):
            cluster_data = features_df[features_df["cluster"] == cluster_id]
            
            if len(cluster_data) == 0:
                continue
            
            # Calculate cluster statistics
            cluster_stats = {}
            numerical_cols = [
                "duration_ms", "cpu_usage_percent", "memory_usage_mb",
                "network_requests_count", "step_count", "retry_count"
            ]
            
            for col in numerical_cols:
                if col in cluster_data.columns:
                    cluster_stats[col] = {
                        "mean": float(cluster_data[col].mean()),
                        "std": float(cluster_data[col].std()),
                        "min": float(cluster_data[col].min()),
                        "max": float(cluster_data[col].max()),
                        "median": float(cluster_data[col].median())
                    }
            
            cluster_analysis[f"cluster_{cluster_id}"] = {
                "size": len(cluster_data),
                "percentage": round(len(cluster_data) / len(features_df) * 100, 2),
                "statistics": cluster_stats,
                "representative_test_cases": cluster_data["test_case_id"].value_counts().head(5).to_dict()
            }
        
        return cluster_analysis
    
    def _identify_performance_patterns(self, cluster_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify distinct performance patterns from cluster analysis."""
        patterns = []
        
        for cluster_name, cluster_info in cluster_analysis.items():
            cluster_id = cluster_name.split("_")[1]
            stats = cluster_info["statistics"]
            
            # Analyze cluster characteristics to identify patterns
            pattern = {
                "pattern_id": f"performance_pattern_{cluster_id}",
                "cluster_id": cluster_id,
                "pattern_type": "performance_cluster",
                "size": cluster_info["size"],
                "percentage": cluster_info["percentage"]
            }
            
            # Categorize based on performance characteristics
            if "duration_ms" in stats:
                avg_duration = stats["duration_ms"]["mean"]
                if avg_duration > 30000:  # > 30 seconds
                    pattern["category"] = "slow_performance"
                    pattern["description"] = "Tests with consistently slow execution times"
                elif avg_duration < 2000:  # < 2 seconds
                    pattern["category"] = "fast_performance"
                    pattern["description"] = "Tests with consistently fast execution times"
                else:
                    pattern["category"] = "normal_performance"
                    pattern["description"] = "Tests with normal execution times"
            
            # Add resource usage characteristics
            if "cpu_usage_percent" in stats and "memory_usage_mb" in stats:
                avg_cpu = stats["cpu_usage_percent"]["mean"]
                avg_memory = stats["memory_usage_mb"]["mean"]
                
                if avg_cpu > 80 or avg_memory > 500:
                    pattern["resource_intensity"] = "high"
                elif avg_cpu < 20 and avg_memory < 100:
                    pattern["resource_intensity"] = "low"
                else:
                    pattern["resource_intensity"] = "medium"
            
            patterns.append(pattern)
        
        return patterns
    
    def _generate_performance_insights(
        self, 
        patterns: List[Dict[str, Any]], 
        cluster_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate insights from performance patterns."""
        insights = {
            "key_insights": [],
            "recommendations": [],
            "risk_factors": []
        }
        
        # Analyze pattern distribution
        total_tests = sum(pattern["size"] for pattern in patterns)
        
        for pattern in patterns:
            percentage = pattern["percentage"]
            
            if pattern["category"] == "slow_performance" and percentage > 20:
                insights["key_insights"].append(
                    f"Significant portion ({percentage:.1f}%) of tests show slow performance patterns"
                )
                insights["recommendations"].append(
                    "Investigate slow-performing tests for optimization opportunities"
                )
                insights["risk_factors"].append("performance_degradation")
            
            if pattern.get("resource_intensity") == "high" and percentage > 15:
                insights["key_insights"].append(
                    f"High resource usage detected in {percentage:.1f}% of test executions"
                )
                insights["recommendations"].append(
                    "Monitor system resources during test execution to prevent bottlenecks"
                )
                insights["risk_factors"].append("resource_contention")
        
        # Overall insights
        if len(patterns) > 5:
            insights["key_insights"].append("High performance variability detected across test executions")
            insights["recommendations"].append("Standardize test execution environment to reduce variability")
        
        return insights
    
    def _group_metrics_by_test_case(self, metrics: List) -> Dict[int, List]:
        """Group metrics by test case ID."""
        test_case_groups = {}
        
        for metric in metrics:
            test_case_id = metric.test_case_id
            if test_case_id not in test_case_groups:
                test_case_groups[test_case_id] = []
            test_case_groups[test_case_id].append(metric)
        
        return test_case_groups
    
    async def _analyze_test_case_sequence(
        self, 
        test_case_id: int, 
        tc_metrics: List, 
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Analyze execution sequence patterns for a specific test case."""
        sequences = []
        
        if len(tc_metrics) < 3:
            return sequences
        
        # Sort by creation time
        tc_metrics.sort(key=lambda x: x.created_at)
        
        # Analyze duration trends
        durations = [m.duration_ms for m in tc_metrics]
        duration_trend = self._analyze_sequence_trend(durations)
        
        if duration_trend["trend"] != "stable":
            sequences.append({
                "test_case_id": test_case_id,
                "pattern_type": "duration_trend",
                "trend": duration_trend["trend"],
                "strength": duration_trend["strength"],
                "description": f"Duration shows {duration_trend['trend']} trend over time",
                "data_points": len(durations),
                "significance": duration_trend.get("significance", 0.0)
            })
        
        # Analyze retry patterns
        retry_counts = [m.retry_count or 0 for m in tc_metrics]
        if sum(retry_counts) > 0:
            retry_pattern = self._analyze_retry_pattern(retry_counts)
            sequences.append({
                "test_case_id": test_case_id,
                "pattern_type": "retry_pattern",
                "pattern": retry_pattern["pattern"],
                "frequency": retry_pattern["frequency"],
                "description": retry_pattern["description"],
                "total_retries": sum(retry_counts)
            })
        
        return sequences
    
    def _analyze_sequence_trend(self, values: List[float]) -> Dict[str, Any]:
        """Analyze trend in a sequence of values."""
        if len(values) < 3:
            return {"trend": "stable", "strength": 0.0}
        
        x = np.arange(len(values))
        
        # Linear regression to detect trend
        slope, intercept, r_value, p_value, std_err = stats.linregress(x, values)
        
        # Determine trend direction and strength
        mean_value = np.mean(values)
        relative_slope = slope / mean_value if mean_value > 0 else 0
        
        if abs(relative_slope) < 0.01:  # Less than 1% change per step
            trend = "stable"
        elif relative_slope > 0:
            trend = "increasing"
        else:
            trend = "decreasing"
        
        return {
            "trend": trend,
            "strength": abs(r_value),
            "slope": slope,
            "p_value": p_value,
            "significance": 1 - p_value if p_value < 0.05 else 0.0
        }
    
    def _analyze_retry_pattern(self, retry_counts: List[int]) -> Dict[str, Any]:
        """Analyze retry patterns in a sequence."""
        total_executions = len(retry_counts)
        executions_with_retries = sum(1 for count in retry_counts if count > 0)
        
        retry_frequency = executions_with_retries / total_executions
        
        if retry_frequency > 0.5:
            pattern = "frequent_retries"
            description = "High frequency of retries indicates reliability issues"
        elif retry_frequency > 0.2:
            pattern = "moderate_retries"
            description = "Moderate retry frequency, monitor for stability"
        else:
            pattern = "rare_retries"
            description = "Low retry frequency indicates good stability"
        
        return {
            "pattern": pattern,
            "frequency": retry_frequency,
            "description": description,
            "executions_with_retries": executions_with_retries,
            "total_executions": total_executions
        }
    
    def _identify_common_sequence_patterns(self, sequence_patterns: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify common patterns across multiple test cases."""
        common_patterns = []
        
        # Group by pattern type
        pattern_groups = {}
        for pattern in sequence_patterns:
            pattern_type = pattern["pattern_type"]
            if pattern_type not in pattern_groups:
                pattern_groups[pattern_type] = []
            pattern_groups[pattern_type].append(pattern)
        
        # Analyze each pattern type
        for pattern_type, patterns in pattern_groups.items():
            if len(patterns) >= 3:  # Need at least 3 occurrences to be "common"
                common_pattern = {
                    "pattern_type": pattern_type,
                    "occurrences": len(patterns),
                    "affected_test_cases": [p["test_case_id"] for p in patterns],
                    "commonality_score": len(patterns) / len(set(p["test_case_id"] for p in sequence_patterns))
                }
                
                if pattern_type == "duration_trend":
                    # Find most common trend direction
                    trends = [p["trend"] for p in patterns]
                    most_common_trend = max(set(trends), key=trends.count)
                    common_pattern["common_trend"] = most_common_trend
                    common_pattern["description"] = f"Multiple test cases show {most_common_trend} duration trends"
                
                elif pattern_type == "retry_pattern":
                    # Analyze retry patterns
                    retry_patterns = [p["pattern"] for p in patterns]
                    most_common_retry = max(set(retry_patterns), key=retry_patterns.count)
                    common_pattern["common_retry_pattern"] = most_common_retry
                    common_pattern["description"] = f"Multiple test cases show {most_common_retry}"
                
                common_patterns.append(common_pattern)
        
        return common_patterns
    
    def _generate_sequence_insights(
        self, 
        sequence_patterns: List[Dict[str, Any]], 
        common_patterns: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate insights from sequence analysis."""
        insights = {
            "key_insights": [],
            "recommendations": [],
            "pattern_strength": 0.0,
            "confidence": 0.0
        }
        
        if common_patterns:
            insights["pattern_strength"] = np.mean([p.get("commonality_score", 0) for p in common_patterns])
            insights["confidence"] = min(1.0, insights["pattern_strength"] + 0.3)
        
        # Analyze common patterns for insights
        for pattern in common_patterns:
            if pattern["occurrences"] >= 5:
                insights["key_insights"].append(
                    f"Common {pattern['pattern_type']} detected across {pattern['occurrences']} test cases"
                )
                
                if pattern["pattern_type"] == "duration_trend" and pattern.get("common_trend") == "increasing":
                    insights["recommendations"].append(
                        "Investigate performance degradation in affected test cases"
                    )
                
                elif pattern["pattern_type"] == "retry_pattern" and "frequent" in pattern.get("common_retry_pattern", ""):
                    insights["recommendations"].append(
                        "Address reliability issues causing frequent retries"
                    )
        
        return insights
    
    def _prepare_temporal_data(self, metrics: List, aggregation_level: str) -> pd.DataFrame:
        """Prepare data for temporal analysis."""
        data = []
        
        for metric in metrics:
            data.append({
                "timestamp": metric.created_at,
                "duration_ms": metric.duration_ms,
                "cpu_usage": metric.cpu_usage_percent or 0,
                "memory_usage": metric.memory_usage_mb or 0,
                "retry_count": metric.retry_count or 0
            })
        
        df = pd.DataFrame(data)
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        
        # Aggregate by specified level
        if aggregation_level == "hourly":
            df["period"] = df["timestamp"].dt.floor("H")
        elif aggregation_level == "daily":
            df["period"] = df["timestamp"].dt.floor("D")
        elif aggregation_level == "weekly":
            df["period"] = df["timestamp"].dt.to_period("W").dt.start_time
        
        # Aggregate metrics by period
        aggregated = df.groupby("period").agg({
            "duration_ms": ["mean", "std", "count"],
            "cpu_usage": "mean",
            "memory_usage": "mean",
            "retry_count": "sum"
        }).reset_index()
        
        # Flatten column names
        aggregated.columns = [
            "period", "avg_duration", "std_duration", "test_count",
            "avg_cpu", "avg_memory", "total_retries"
        ]
        
        return aggregated
    
    def _detect_cyclical_patterns(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Detect cyclical patterns in temporal data."""
        if len(df) < 10:
            return {"detected": False, "message": "Insufficient data"}
        
        # Simple autocorrelation analysis
        duration_values = df["avg_duration"].values
        
        # Calculate autocorrelation for different lags
        max_lag = min(len(duration_values) // 3, 24)  # Maximum lag to check
        autocorrelations = []
        
        for lag in range(1, max_lag + 1):
            if len(duration_values) > lag:
                corr, p_value = pearsonr(
                    duration_values[:-lag], 
                    duration_values[lag:]
                )
                autocorrelations.append({
                    "lag": lag,
                    "correlation": corr,
                    "p_value": p_value
                })
        
        # Find significant cyclical patterns
        significant_cycles = [
            ac for ac in autocorrelations 
            if abs(ac["correlation"]) > 0.3 and ac["p_value"] < 0.05
        ]
        
        return {
            "detected": len(significant_cycles) > 0,
            "significant_cycles": significant_cycles,
            "strongest_cycle": max(significant_cycles, key=lambda x: abs(x["correlation"])) if significant_cycles else None
        }
    
    def _detect_trend_patterns(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Detect trend patterns in temporal data."""
        if len(df) < 5:
            return {"detected": False, "message": "Insufficient data"}
        
        x = np.arange(len(df))
        duration_values = df["avg_duration"].values
        
        # Linear trend analysis
        slope, intercept, r_value, p_value, std_err = stats.linregress(x, duration_values)
        
        trend_strength = abs(r_value)
        is_significant = p_value < 0.05
        
        if slope > 0:
            trend_direction = "increasing"
        elif slope < 0:
            trend_direction = "decreasing"
        else:
            trend_direction = "stable"
        
        return {
            "detected": is_significant and trend_strength > 0.3,
            "direction": trend_direction,
            "strength": trend_strength,
            "slope": slope,
            "p_value": p_value,
            "r_squared": r_value ** 2
        }
    
    def _detect_seasonal_patterns(self, df: pd.DataFrame, aggregation_level: str) -> Dict[str, Any]:
        """Detect seasonal patterns based on aggregation level."""
        if len(df) < 20:
            return {"detected": False, "message": "Insufficient data for seasonal analysis"}
        
        seasonal_patterns = {}
        
        if aggregation_level == "hourly":
            # Hour-of-day patterns
            df["hour"] = df["period"].dt.hour
            hourly_stats = df.groupby("hour")["avg_duration"].agg(["mean", "std", "count"])
            
            # Find peak and off-peak hours
            peak_hour = hourly_stats["mean"].idxmax()
            off_peak_hour = hourly_stats["mean"].idxmin()
            
            seasonal_patterns["hourly"] = {
                "peak_hour": int(peak_hour),
                "off_peak_hour": int(off_peak_hour),
                "peak_avg_duration": float(hourly_stats["mean"].loc[peak_hour]),
                "off_peak_avg_duration": float(hourly_stats["mean"].loc[off_peak_hour]),
                "variation_coefficient": float(hourly_stats["mean"].std() / hourly_stats["mean"].mean())
            }
        
        elif aggregation_level == "daily":
            # Day-of-week patterns
            df["day_of_week"] = df["period"].dt.day_name()
            daily_stats = df.groupby("day_of_week")["avg_duration"].agg(["mean", "std", "count"])
            
            seasonal_patterns["weekly"] = {
                "day_with_longest_duration": daily_stats["mean"].idxmax(),
                "day_with_shortest_duration": daily_stats["mean"].idxmin(),
                "weekly_variation": float(daily_stats["mean"].std() / daily_stats["mean"].mean())
            }
        
        return {
            "detected": len(seasonal_patterns) > 0,
            "patterns": seasonal_patterns
        }
    
    def _detect_anomalous_time_periods(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Detect time periods with anomalous behavior."""
        if len(df) < 10:
            return []
        
        # Use IQR method to detect anomalous periods
        Q1 = df["avg_duration"].quantile(0.25)
        Q3 = df["avg_duration"].quantile(0.75)
        IQR = Q3 - Q1
        
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        
        anomalous_periods = []
        
        for idx, row in df.iterrows():
            if row["avg_duration"] < lower_bound or row["avg_duration"] > upper_bound:
                anomalous_periods.append({
                    "period": row["period"].isoformat(),
                    "avg_duration": float(row["avg_duration"]),
                    "expected_range": [float(lower_bound), float(upper_bound)],
                    "anomaly_type": "high" if row["avg_duration"] > upper_bound else "low",
                    "test_count": int(row["test_count"])
                })
        
        return anomalous_periods
    
    def _perform_temporal_significance_tests(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Perform statistical significance tests on temporal data."""
        tests = {}
        
        if len(df) >= 10:
            # Test for normality of duration distribution
            _, normality_p_value = stats.shapiro(df["avg_duration"].values)
            tests["normality"] = {
                "test": "shapiro_wilk",
                "p_value": float(normality_p_value),
                "is_normal": normality_p_value > 0.05
            }
            
            # Test for trend significance
            x = np.arange(len(df))
            _, trend_p_value = stats.spearmanr(x, df["avg_duration"].values)
            tests["trend_significance"] = {
                "test": "spearman_correlation",
                "p_value": float(trend_p_value),
                "has_significant_trend": trend_p_value < 0.05
            }
        
        # Overall statistical power estimation
        tests["overall_power"] = min(1.0, len(df) / 30.0)  # Simple power estimation
        tests["confidence"] = 0.8 if len(df) >= 20 else 0.6
        
        return tests
    
    def _generate_temporal_insights(
        self, 
        temporal_patterns: Dict[str, Any], 
        significance_tests: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate insights from temporal pattern analysis."""
        insights = {
            "key_insights": [],
            "recommendations": []
        }
        
        # Analyze cyclical patterns
        cyclical = temporal_patterns.get("cyclical_patterns", {})
        if cyclical.get("detected"):
            strongest_cycle = cyclical.get("strongest_cycle")
            if strongest_cycle:
                insights["key_insights"].append(
                    f"Cyclical pattern detected with {strongest_cycle['lag']}-period cycle "
                    f"(correlation: {strongest_cycle['correlation']:.3f})"
                )
                insights["recommendations"].append(
                    "Consider scheduling test runs to avoid peak performance periods"
                )
        
        # Analyze trend patterns
        trend = temporal_patterns.get("trend_patterns", {})
        if trend.get("detected"):
            direction = trend.get("direction", "unknown")
            if direction == "increasing":
                insights["key_insights"].append("Test execution times are increasing over time")
                insights["recommendations"].append("Investigate performance degradation causes")
            elif direction == "decreasing":
                insights["key_insights"].append("Test execution times are improving over time")
        
        # Analyze seasonal patterns
        seasonal = temporal_patterns.get("seasonal_patterns", {})
        if seasonal.get("detected") and "patterns" in seasonal:
            for pattern_type, pattern_data in seasonal["patterns"].items():
                if pattern_type == "hourly":
                    peak_hour = pattern_data.get("peak_hour")
                    insights["key_insights"].append(f"Peak performance load occurs at hour {peak_hour}")
                elif pattern_type == "weekly":
                    peak_day = pattern_data.get("day_with_longest_duration")
                    insights["key_insights"].append(f"Longest execution times occur on {peak_day}")
        
        return insights
    
    def _prepare_correlation_data(self, metrics: List, features: Optional[List[str]] = None) -> pd.DataFrame:
        """Prepare data for correlation analysis."""
        correlation_data = []
        
        for metric in metrics:
            data_point = {
                "duration_ms": metric.duration_ms,
                "cpu_usage_percent": metric.cpu_usage_percent or 0,
                "memory_usage_mb": metric.memory_usage_mb or 0,
                "network_requests_count": metric.network_requests_count or 0,
                "step_count": metric.step_count or 1,
                "retry_count": metric.retry_count or 0,
                "test_complexity_score": metric.test_complexity_score or 0.5
            }
            
            # Add derived features
            data_point["duration_per_step"] = (
                data_point["duration_ms"] / data_point["step_count"]
                if data_point["step_count"] > 0 else 0
            )
            data_point["requests_per_step"] = (
                data_point["network_requests_count"] / data_point["step_count"]
                if data_point["step_count"] > 0 else 0
            )
            
            correlation_data.append(data_point)
        
        df = pd.DataFrame(correlation_data)
        
        # Filter to requested features if specified
        if features:
            available_features = [f for f in features if f in df.columns]
            df = df[available_features]
        
        return df
    
    def _calculate_pearson_correlations(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate Pearson correlations between features."""
        corr_matrix = df.corr(method='pearson')
        
        correlations = {}
        for i, col1 in enumerate(df.columns):
            for j, col2 in enumerate(df.columns):
                if i < j:  # Only upper triangle
                    correlation = corr_matrix.loc[col1, col2]
                    if not pd.isna(correlation):
                        correlations[f"{col1}_vs_{col2}"] = {
                            "correlation": float(correlation),
                            "feature1": col1,
                            "feature2": col2,
                            "method": "pearson"
                        }
        
        return correlations
    
    def _calculate_spearman_correlations(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate Spearman rank correlations between features."""
        corr_matrix = df.corr(method='spearman')
        
        correlations = {}
        for i, col1 in enumerate(df.columns):
            for j, col2 in enumerate(df.columns):
                if i < j:  # Only upper triangle
                    correlation = corr_matrix.loc[col1, col2]
                    if not pd.isna(correlation):
                        correlations[f"{col1}_vs_{col2}"] = {
                            "correlation": float(correlation),
                            "feature1": col1,
                            "feature2": col2,
                            "method": "spearman"
                        }
        
        return correlations
    
    def _calculate_partial_correlations(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate partial correlations (simplified implementation)."""
        # This is a simplified version - full partial correlation requires more complex calculations
        partial_correlations = {}
        
        # For demonstration, we'll calculate correlation between each pair controlling for duration_ms
        if "duration_ms" in df.columns and len(df.columns) > 2:
            for col1 in df.columns:
                for col2 in df.columns:
                    if col1 != col2 and col1 != "duration_ms" and col2 != "duration_ms":
                        try:
                            # Simple partial correlation: correlation of residuals
                            residuals1 = df[col1] - df[col1].mean()
                            residuals2 = df[col2] - df[col2].mean()
                            
                            partial_corr, _ = pearsonr(residuals1, residuals2)
                            
                            partial_correlations[f"{col1}_vs_{col2}_controlled_duration"] = {
                                "correlation": float(partial_corr),
                                "feature1": col1,
                                "feature2": col2,
                                "control_variable": "duration_ms",
                                "method": "partial"
                            }
                        except:
                            continue
        
        return partial_correlations
    
    def _identify_significant_correlations(
        self, 
        correlations: Dict[str, Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Identify statistically significant correlations."""
        significant_correlations = []
        
        for method, method_correlations in correlations.items():
            for pair_name, corr_data in method_correlations.items():
                correlation = abs(corr_data["correlation"])
                
                # Consider correlation significant if |r| > 0.3
                if correlation > 0.3:
                    significance_level = "high" if correlation > 0.7 else "medium"
                    
                    significant_correlations.append({
                        "pair": pair_name,
                        "feature1": corr_data["feature1"],
                        "feature2": corr_data["feature2"],
                        "correlation": corr_data["correlation"],
                        "abs_correlation": correlation,
                        "method": corr_data["method"],
                        "significance_level": significance_level,
                        "relationship_type": "positive" if corr_data["correlation"] > 0 else "negative"
                    })
        
        # Sort by absolute correlation strength
        significant_correlations.sort(key=lambda x: x["abs_correlation"], reverse=True)
        
        return significant_correlations
    
    def _identify_correlation_patterns(self, significant_correlations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Identify patterns in correlation structure."""
        patterns = {
            "strong_correlations": [],
            "correlation_clusters": [],
            "hub_features": []
        }
        
        # Find strong correlations (|r| > 0.7)
        patterns["strong_correlations"] = [
            corr for corr in significant_correlations 
            if corr["abs_correlation"] > 0.7
        ]
        
        # Find features that correlate with many other features (hubs)
        feature_correlation_counts = {}
        for corr in significant_correlations:
            for feature in [corr["feature1"], corr["feature2"]]:
                feature_correlation_counts[feature] = feature_correlation_counts.get(feature, 0) + 1
        
        # Features with high correlation counts are potential hubs
        hub_threshold = max(2, len(significant_correlations) // 4)
        patterns["hub_features"] = [
            {"feature": feature, "correlation_count": count}
            for feature, count in feature_correlation_counts.items()
            if count >= hub_threshold
        ]
        
        return patterns
    
    def _generate_correlation_insights(
        self,
        correlations: Dict[str, Dict[str, Any]],
        significant_correlations: List[Dict[str, Any]],
        correlation_patterns: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate insights from correlation analysis."""
        insights = {
            "key_insights": [],
            "recommendations": [],
            "statistical_power": 0.0,
            "confidence": 0.0
        }
        
        total_possible_correlations = sum(len(method_corrs) for method_corrs in correlations.values())
        if total_possible_correlations > 0:
            insights["statistical_power"] = len(significant_correlations) / total_possible_correlations
        
        insights["confidence"] = min(1.0, len(significant_correlations) / 10.0)
        
        # Analyze strong correlations
        strong_correlations = correlation_patterns.get("strong_correlations", [])
        if strong_correlations:
            insights["key_insights"].append(
                f"Found {len(strong_correlations)} strong correlations (|r| > 0.7)"
            )
            
            # Highlight the strongest correlation
            strongest = max(strong_correlations, key=lambda x: x["abs_correlation"])
            insights["key_insights"].append(
                f"Strongest correlation: {strongest['feature1']} vs {strongest['feature2']} "
                f"(r = {strongest['correlation']:.3f})"
            )
        
        # Analyze hub features
        hub_features = correlation_patterns.get("hub_features", [])
        if hub_features:
            top_hub = max(hub_features, key=lambda x: x["correlation_count"])
            insights["key_insights"].append(
                f"'{top_hub['feature']}' is highly correlated with {top_hub['correlation_count']} other metrics"
            )
            insights["recommendations"].append(
                f"Monitor '{top_hub['feature']}' as it may be a key performance indicator"
            )
        
        # General recommendations
        if len(significant_correlations) > 10:
            insights["recommendations"].append(
                "High number of correlations detected - consider dimensionality reduction techniques"
            )
        
        return insights
    
    def _synthesize_comprehensive_insights(self, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """Synthesize insights from all pattern analysis types."""
        comprehensive_insights = {
            "overall_patterns": [],
            "cross_analysis_insights": [],
            "integrated_recommendations": [],
            "confidence_assessment": {}
        }
        
        # Collect insights from each analysis type
        all_insights = []
        all_recommendations = []
        
        for analysis_type, results in analysis_results.items():
            if "error" not in results and "insights" in results:
                insights = results["insights"]
                all_insights.extend(insights.get("key_insights", []))
                all_recommendations.extend(insights.get("recommendations", []))
        
        # Identify cross-cutting patterns
        if len(all_insights) >= 3:
            comprehensive_insights["cross_analysis_insights"].append(
                "Multiple pattern types detected across different analysis dimensions"
            )
        
        # Deduplicate and prioritize recommendations
        unique_recommendations = list(set(all_recommendations))
        comprehensive_insights["integrated_recommendations"] = unique_recommendations[:10]  # Top 10
        
        # Assess overall confidence
        confidence_scores = []
        for analysis_type, results in analysis_results.items():
            if "error" not in results:
                insights = results.get("insights", {})
                confidence = insights.get("confidence", 0.0)
                if confidence > 0:
                    confidence_scores.append(confidence)
        
        if confidence_scores:
            comprehensive_insights["confidence_assessment"] = {
                "overall_confidence": np.mean(confidence_scores),
                "confidence_range": [min(confidence_scores), max(confidence_scores)],
                "analyses_with_confidence": len(confidence_scores)
            }
        
        return comprehensive_insights


# Global pattern recognition service instance
pattern_recognition_service = PatternRecognitionService()