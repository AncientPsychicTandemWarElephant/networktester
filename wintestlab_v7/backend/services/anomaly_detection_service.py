"""
Anomaly Detection Service for WinTestLab v7 Day 7.
Automated anomaly detection using Isolation Forest and statistical methods.
"""

import asyncio
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import structlog

from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import DBSCAN
from scipy import stats

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func, desc

from core.database import get_db_session
from models.ml_models import (
    AnomalyDetectionResult, TestExecutionMetric, MLPrediction
)
from services.ml_service import ml_service

logger = structlog.get_logger()


class AnomalyType(Enum):
    PERFORMANCE = "performance"
    BEHAVIOR = "behavior"
    PATTERN = "pattern"
    ENVIRONMENT = "environment"
    STATISTICAL = "statistical"


class AnomalyDetectionService:
    """Service for automated anomaly detection in test execution data."""
    
    def __init__(self):
        self.isolation_forest_models = {}
        self.baseline_cache = {}
        self.detection_thresholds = {
            "performance": {
                "contamination": 0.1,
                "sensitivity": 0.8
            },
            "behavior": {
                "contamination": 0.05,
                "sensitivity": 0.9
            },
            "statistical": {
                "z_score_threshold": 3.0,
                "iqr_multiplier": 1.5
            }
        }
    
    async def detect_performance_anomalies(
        self,
        execution_id: Optional[int] = None,
        test_case_ids: Optional[List[int]] = None,
        hours_back: int = 24,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Detect performance anomalies using Isolation Forest."""
        try:
            logger.info("Starting performance anomaly detection")
            
            cutoff_time = datetime.utcnow() - timedelta(hours=hours_back)
            
            # Build query
            stmt = select(TestExecutionMetric).where(
                TestExecutionMetric.created_at > cutoff_time
            )
            
            if execution_id:
                stmt = stmt.where(TestExecutionMetric.execution_id == execution_id)
            
            if test_case_ids:
                stmt = stmt.where(TestExecutionMetric.test_case_id.in_(test_case_ids))
            
            result = await db.execute(stmt)
            metrics = result.scalars().all()
            
            if len(metrics) < 10:  # Need minimum samples for anomaly detection
                return {
                    "message": "Insufficient data for anomaly detection",
                    "samples_found": len(metrics),
                    "minimum_required": 10
                }
            
            # Prepare feature matrix
            features_df = self._prepare_performance_features(metrics)
            
            if features_df.empty:
                return {"error": "Failed to prepare feature matrix"}
            
            # Train/use Isolation Forest
            detector_name = "performance_anomaly_detector"
            anomaly_scores, predictions = await self._detect_with_isolation_forest(
                features_df.values, detector_name
            )
            
            # Analyze results
            anomalies = []
            baseline_stats = self._calculate_baseline_statistics(features_df)
            
            for i, (is_anomaly, score) in enumerate(zip(predictions, anomaly_scores)):
                if is_anomaly == -1:  # Isolation Forest returns -1 for anomalies
                    metric = metrics[i]
                    
                    # Determine what makes this anomalous
                    anomaly_details = self._analyze_performance_anomaly(
                        features_df.iloc[i], baseline_stats
                    )
                    
                    anomaly_result = {
                        "metric_id": metric.id,
                        "execution_id": metric.execution_id,
                        "test_case_id": metric.test_case_id,
                        "anomaly_score": float(abs(score)),  # Convert to positive score
                        "confidence_level": self._calculate_confidence(abs(score)),
                        "anomaly_type": AnomalyType.PERFORMANCE.value,
                        "description": anomaly_details["description"],
                        "affected_metrics": anomaly_details["affected_metrics"],
                        "baseline_comparison": anomaly_details["baseline_comparison"],
                        "detected_at": datetime.utcnow()
                    }
                    
                    # Store in database
                    db_anomaly = AnomalyDetectionResult(
                        execution_id=metric.execution_id,
                        test_case_id=metric.test_case_id,
                        detector_name=detector_name,
                        detector_version="1.0",
                        is_anomaly=True,
                        anomaly_score=anomaly_result["anomaly_score"],
                        confidence_level=anomaly_result["confidence_level"],
                        anomaly_type=AnomalyType.PERFORMANCE.value,
                        anomaly_description=anomaly_details["description"],
                        affected_metrics=anomaly_details["affected_metrics"],
                        baseline_data=baseline_stats,
                        observed_data=features_df.iloc[i].to_dict(),
                        deviation_magnitude=anomaly_details.get("deviation_magnitude", 0.0),
                        detected_at=datetime.utcnow()
                    )
                    
                    db.add(db_anomaly)
                    anomalies.append(anomaly_result)
            
            await db.commit()
            
            results = {
                "detector": "isolation_forest_performance",
                "analysis_period_hours": hours_back,
                "total_samples_analyzed": len(metrics),
                "anomalies_detected": len(anomalies),
                "anomaly_rate": round(len(anomalies) / len(metrics), 3),
                "anomalies": anomalies,
                "baseline_statistics": baseline_stats,
                "detection_summary": self._summarize_anomaly_types(anomalies),
                "detected_at": datetime.utcnow().isoformat()
            }
            
            logger.info(
                f"Performance anomaly detection completed",
                total_samples=len(metrics),
                anomalies_found=len(anomalies),
                anomaly_rate=results["anomaly_rate"]
            )
            
            return results
            
        except Exception as e:
            logger.error("Performance anomaly detection failed", error=str(e))
            return {"error": str(e)}
    
    async def detect_behavioral_anomalies(
        self,
        test_case_id: int,
        execution_context: Dict[str, Any],
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Detect behavioral anomalies for a specific test case."""
        try:
            logger.info(f"Detecting behavioral anomalies for test case {test_case_id}")
            
            # Get historical data for this test case (last 30 days)
            cutoff_date = datetime.utcnow() - timedelta(days=30)
            
            stmt = select(TestExecutionMetric).where(
                and_(
                    TestExecutionMetric.test_case_id == test_case_id,
                    TestExecutionMetric.created_at > cutoff_date
                )
            ).order_by(desc(TestExecutionMetric.created_at))
            
            result = await db.execute(stmt)
            historical_metrics = result.scalars().all()
            
            if len(historical_metrics) < 5:
                return {
                    "message": "Insufficient historical data for behavioral analysis",
                    "test_case_id": test_case_id,
                    "historical_samples": len(historical_metrics)
                }
            
            # Analyze current execution against historical pattern
            current_features = self._extract_behavioral_features(execution_context)
            historical_features = [
                self._extract_behavioral_features_from_metric(m) 
                for m in historical_metrics
            ]
            
            # Statistical anomaly detection
            anomalies = []
            
            # Z-score analysis for each feature
            for feature_name, current_value in current_features.items():
                historical_values = [
                    hf.get(feature_name, 0) for hf in historical_features 
                    if hf.get(feature_name) is not None
                ]
                
                if len(historical_values) >= 3:
                    z_score, p_value = self._calculate_z_score_anomaly(
                        current_value, historical_values
                    )
                    
                    threshold = self.detection_thresholds["statistical"]["z_score_threshold"]
                    if abs(z_score) > threshold:
                        anomalies.append({
                            "feature": feature_name,
                            "current_value": current_value,
                            "historical_mean": np.mean(historical_values),
                            "historical_std": np.std(historical_values),
                            "z_score": z_score,
                            "p_value": p_value,
                            "severity": self._categorize_z_score_severity(abs(z_score))
                        })
            
            # Pattern-based anomaly detection
            pattern_anomalies = await self._detect_pattern_anomalies(
                test_case_id, current_features, historical_features, db
            )
            
            # Combine results
            all_anomalies = anomalies + pattern_anomalies
            
            # Store significant anomalies in database
            for anomaly in all_anomalies:
                if anomaly.get("severity", "low") in ["high", "critical"]:
                    db_anomaly = AnomalyDetectionResult(
                        test_case_id=test_case_id,
                        detector_name="behavioral_anomaly_detector",
                        detector_version="1.0",
                        is_anomaly=True,
                        anomaly_score=abs(anomaly.get("z_score", 0)),
                        confidence_level=1.0 - anomaly.get("p_value", 0.5),
                        anomaly_type=AnomalyType.BEHAVIOR.value,
                        anomaly_description=f"Behavioral anomaly in {anomaly.get('feature', 'unknown')}",
                        affected_metrics=[anomaly.get("feature", "unknown")],
                        baseline_data={"historical_mean": anomaly.get("historical_mean")},
                        observed_data={"current_value": anomaly.get("current_value")},
                        deviation_magnitude=abs(anomaly.get("z_score", 0)),
                        detected_at=datetime.utcnow()
                    )
                    db.add(db_anomaly)
            
            await db.commit()
            
            results = {
                "detector": "behavioral_anomaly_detector",
                "test_case_id": test_case_id,
                "historical_samples": len(historical_metrics),
                "anomalies_detected": len(all_anomalies),
                "statistical_anomalies": len(anomalies),
                "pattern_anomalies": len(pattern_anomalies),
                "anomalies": all_anomalies,
                "severity_distribution": self._analyze_severity_distribution(all_anomalies),
                "detected_at": datetime.utcnow().isoformat()
            }
            
            logger.info(
                f"Behavioral anomaly detection completed",
                test_case_id=test_case_id,
                anomalies_found=len(all_anomalies)
            )
            
            return results
            
        except Exception as e:
            logger.error(f"Behavioral anomaly detection failed", test_case_id=test_case_id, error=str(e))
            return {"error": str(e), "test_case_id": test_case_id}
    
    async def detect_environment_anomalies(
        self,
        environment_context: Dict[str, Any],
        hours_back: int = 6,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Detect environment-related anomalies."""
        try:
            logger.info("Detecting environment anomalies")
            
            cutoff_time = datetime.utcnow() - timedelta(hours=hours_back)
            
            # Get recent test execution metrics
            stmt = select(TestExecutionMetric).where(
                TestExecutionMetric.created_at > cutoff_time
            )
            result = await db.execute(stmt)
            metrics = result.scalars().all()
            
            if len(metrics) < 10:
                return {
                    "message": "Insufficient data for environment anomaly detection",
                    "samples": len(metrics)
                }
            
            # Group by environment factors
            environment_groups = self._group_by_environment(metrics, environment_context)
            
            anomalies = []
            
            for env_key, env_metrics in environment_groups.items():
                if len(env_metrics) < 3:
                    continue
                
                # Analyze this environment group
                env_anomalies = await self._analyze_environment_group(
                    env_key, env_metrics, db
                )
                
                anomalies.extend(env_anomalies)
            
            # Store environment anomalies
            for anomaly in anomalies:
                if anomaly.get("significance", 0) > 0.7:  # Only store significant anomalies
                    db_anomaly = AnomalyDetectionResult(
                        detector_name="environment_anomaly_detector",
                        detector_version="1.0",
                        is_anomaly=True,
                        anomaly_score=anomaly.get("significance", 0),
                        confidence_level=anomaly.get("confidence", 0),
                        anomaly_type=AnomalyType.ENVIRONMENT.value,
                        anomaly_description=anomaly.get("description", "Environment anomaly"),
                        affected_metrics=anomaly.get("affected_metrics", []),
                        baseline_data=anomaly.get("baseline_data", {}),
                        observed_data=anomaly.get("observed_data", {}),
                        detected_at=datetime.utcnow()
                    )
                    db.add(db_anomaly)
            
            await db.commit()
            
            results = {
                "detector": "environment_anomaly_detector",
                "analysis_period_hours": hours_back,
                "environment_groups_analyzed": len(environment_groups),
                "total_samples": len(metrics),
                "anomalies_detected": len(anomalies),
                "anomalies": anomalies,
                "environment_summary": self._summarize_environment_analysis(environment_groups),
                "detected_at": datetime.utcnow().isoformat()
            }
            
            logger.info(
                f"Environment anomaly detection completed",
                groups_analyzed=len(environment_groups),
                anomalies_found=len(anomalies)
            )
            
            return results
            
        except Exception as e:
            logger.error("Environment anomaly detection failed", error=str(e))
            return {"error": str(e)}
    
    async def run_comprehensive_anomaly_scan(
        self,
        hours_back: int = 24,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Run a comprehensive anomaly detection scan across all detection types."""
        try:
            logger.info("Starting comprehensive anomaly detection scan")
            
            scan_results = {
                "scan_type": "comprehensive",
                "scan_period_hours": hours_back,
                "started_at": datetime.utcnow().isoformat(),
                "results": {}
            }
            
            # Run performance anomaly detection
            try:
                performance_results = await self.detect_performance_anomalies(
                    hours_back=hours_back, db=db
                )
                scan_results["results"]["performance"] = performance_results
            except Exception as e:
                scan_results["results"]["performance"] = {"error": str(e)}
            
            # Run environment anomaly detection
            try:
                environment_results = await self.detect_environment_anomalies(
                    environment_context={}, hours_back=hours_back, db=db
                )
                scan_results["results"]["environment"] = environment_results
            except Exception as e:
                scan_results["results"]["environment"] = {"error": str(e)}
            
            # Run statistical anomaly detection
            try:
                statistical_results = await self._detect_statistical_anomalies(
                    hours_back=hours_back, db=db
                )
                scan_results["results"]["statistical"] = statistical_results
            except Exception as e:
                scan_results["results"]["statistical"] = {"error": str(e)}
            
            # Summarize all results
            scan_results["summary"] = self._summarize_comprehensive_scan(scan_results["results"])
            scan_results["completed_at"] = datetime.utcnow().isoformat()
            
            logger.info(
                f"Comprehensive anomaly scan completed",
                total_anomalies=scan_results["summary"].get("total_anomalies", 0)
            )
            
            return scan_results
            
        except Exception as e:
            logger.error("Comprehensive anomaly scan failed", error=str(e))
            return {"error": str(e)}
    
    async def get_anomaly_investigation_queue(
        self,
        status: str = "pending",
        priority: str = "high",
        db: Optional[AsyncSession] = None
    ) -> List[Dict[str, Any]]:
        """Get anomalies that need investigation."""
        try:
            stmt = select(AnomalyDetectionResult).where(
                AnomalyDetectionResult.investigation_status == status
            )
            
            if priority == "high":
                stmt = stmt.where(AnomalyDetectionResult.anomaly_score > 0.7)
            
            stmt = stmt.order_by(desc(AnomalyDetectionResult.anomaly_score))
            
            result = await db.execute(stmt)
            anomalies = result.scalars().all()
            
            investigation_queue = []
            for anomaly in anomalies:
                investigation_queue.append({
                    "anomaly_id": anomaly.id,
                    "test_case_id": anomaly.test_case_id,
                    "execution_id": anomaly.execution_id,
                    "detector_name": anomaly.detector_name,
                    "anomaly_type": anomaly.anomaly_type,
                    "anomaly_score": anomaly.anomaly_score,
                    "confidence_level": anomaly.confidence_level,
                    "description": anomaly.anomaly_description,
                    "affected_metrics": anomaly.affected_metrics,
                    "detected_at": anomaly.detected_at.isoformat(),
                    "priority": self._calculate_investigation_priority(anomaly)
                })
            
            return investigation_queue
            
        except Exception as e:
            logger.error("Failed to get anomaly investigation queue", error=str(e))
            return []
    
    async def update_anomaly_investigation(
        self,
        anomaly_id: int,
        status: str,
        notes: str,
        investigated_by: Optional[int] = None,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Update anomaly investigation status."""
        try:
            stmt = select(AnomalyDetectionResult).where(
                AnomalyDetectionResult.id == anomaly_id
            )
            result = await db.execute(stmt)
            anomaly = result.scalar_one_or_none()
            
            if not anomaly:
                return {"error": "Anomaly not found", "anomaly_id": anomaly_id}
            
            # Update investigation details
            anomaly.investigation_status = status
            anomaly.investigation_notes = notes
            anomaly.investigated_by = investigated_by
            
            if status in ["confirmed", "false_positive", "resolved"]:
                anomaly.investigated_at = datetime.utcnow()
            
            if status == "resolved":
                anomaly.resolved_at = datetime.utcnow()
            
            await db.commit()
            
            result = {
                "anomaly_id": anomaly_id,
                "status": status,
                "updated_at": datetime.utcnow().isoformat(),
                "investigated_by": investigated_by
            }
            
            logger.info(f"Anomaly investigation updated", anomaly_id=anomaly_id, status=status)
            return result
            
        except Exception as e:
            logger.error(f"Failed to update anomaly investigation", anomaly_id=anomaly_id, error=str(e))
            return {"error": str(e), "anomaly_id": anomaly_id}
    
    # Private helper methods
    
    def _prepare_performance_features(self, metrics: List) -> pd.DataFrame:
        """Prepare feature matrix for performance anomaly detection."""
        features = []
        
        for metric in metrics:
            feature_row = {
                "duration_ms": metric.duration_ms,
                "cpu_usage_percent": metric.cpu_usage_percent or 0,
                "memory_usage_mb": metric.memory_usage_mb or 0,
                "network_requests_count": metric.network_requests_count or 0,
                "step_count": metric.step_count or 1,
                "retry_count": metric.retry_count or 0,
                "test_complexity_score": metric.test_complexity_score or 0.5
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
            
            features.append(feature_row)
        
        return pd.DataFrame(features)
    
    async def _detect_with_isolation_forest(
        self, 
        feature_matrix: np.ndarray, 
        detector_name: str
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Detect anomalies using Isolation Forest."""
        # Check if we have a cached model
        if detector_name not in self.isolation_forest_models:
            # Create new Isolation Forest model
            config = self.detection_thresholds.get("performance", {})
            contamination = config.get("contamination", 0.1)
            
            model = IsolationForest(
                contamination=contamination,
                random_state=42,
                n_estimators=100
            )
            
            # Fit the model
            scaler = StandardScaler()
            scaled_features = scaler.fit_transform(feature_matrix)
            model.fit(scaled_features)
            
            # Cache the model and scaler
            self.isolation_forest_models[detector_name] = {
                "model": model,
                "scaler": scaler,
                "fitted_at": datetime.utcnow()
            }
        
        # Use cached model
        cached = self.isolation_forest_models[detector_name]
        model = cached["model"]
        scaler = cached["scaler"]
        
        # Scale features and predict
        scaled_features = scaler.transform(feature_matrix)
        predictions = model.predict(scaled_features)
        anomaly_scores = model.decision_function(scaled_features)
        
        return anomaly_scores, predictions
    
    def _calculate_baseline_statistics(self, features_df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate baseline statistics for comparison."""
        baseline = {}
        
        for column in features_df.columns:
            if features_df[column].dtype in ['int64', 'float64']:
                baseline[column] = {
                    "mean": float(features_df[column].mean()),
                    "std": float(features_df[column].std()),
                    "median": float(features_df[column].median()),
                    "q25": float(features_df[column].quantile(0.25)),
                    "q75": float(features_df[column].quantile(0.75)),
                    "min": float(features_df[column].min()),
                    "max": float(features_df[column].max())
                }
        
        return baseline
    
    def _analyze_performance_anomaly(
        self, 
        anomaly_features: pd.Series, 
        baseline_stats: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze what makes a data point anomalous."""
        affected_metrics = []
        baseline_comparison = {}
        deviations = []
        
        for feature, value in anomaly_features.items():
            if feature in baseline_stats:
                baseline = baseline_stats[feature]
                mean = baseline["mean"]
                std = baseline["std"]
                
                if std > 0:
                    z_score = (value - mean) / std
                    
                    if abs(z_score) > 2:  # Significant deviation
                        affected_metrics.append(feature)
                        baseline_comparison[feature] = {
                            "current_value": float(value),
                            "baseline_mean": mean,
                            "z_score": float(z_score),
                            "deviation_type": "high" if z_score > 0 else "low"
                        }
                        deviations.append(abs(z_score))
        
        # Create description
        if affected_metrics:
            primary_metric = max(baseline_comparison.keys(), 
                               key=lambda x: abs(baseline_comparison[x]["z_score"]))
            primary_deviation = baseline_comparison[primary_metric]
            
            description = (
                f"Performance anomaly detected: {primary_metric} is "
                f"{'significantly higher' if primary_deviation['deviation_type'] == 'high' else 'significantly lower'} "
                f"than baseline (z-score: {primary_deviation['z_score']:.2f})"
            )
        else:
            description = "General performance anomaly detected"
        
        return {
            "description": description,
            "affected_metrics": affected_metrics,
            "baseline_comparison": baseline_comparison,
            "deviation_magnitude": max(deviations) if deviations else 0.0
        }
    
    def _calculate_confidence(self, anomaly_score: float) -> float:
        """Calculate confidence level based on anomaly score."""
        # Isolation Forest scores are typically between -0.5 and 0.5
        # Convert to confidence between 0.5 and 1.0
        normalized_score = min(abs(anomaly_score), 0.5) / 0.5
        return 0.5 + (normalized_score * 0.5)
    
    def _extract_behavioral_features(self, execution_context: Dict[str, Any]) -> Dict[str, Any]:
        """Extract behavioral features from execution context."""
        features = {
            "duration_ms": execution_context.get("duration_ms", 0),
            "step_count": execution_context.get("step_count", 1),
            "retry_count": execution_context.get("retry_count", 0),
            "browser_type": execution_context.get("browser_type", "chromium"),
            "viewport_width": execution_context.get("viewport_width", 1920),
            "viewport_height": execution_context.get("viewport_height", 1080),
            "network_requests": execution_context.get("network_requests", 0),
            "javascript_errors": execution_context.get("javascript_errors", 0),
            "page_load_time": execution_context.get("page_load_time", 0)
        }
        
        # Add derived features
        features["viewport_area"] = features["viewport_width"] * features["viewport_height"]
        features["duration_per_step"] = (
            features["duration_ms"] / features["step_count"] 
            if features["step_count"] > 0 else 0
        )
        
        return features
    
    def _extract_behavioral_features_from_metric(self, metric) -> Dict[str, Any]:
        """Extract behavioral features from stored metric."""
        return {
            "duration_ms": metric.duration_ms,
            "step_count": metric.step_count or 1,
            "retry_count": metric.retry_count or 0,
            "cpu_usage_percent": metric.cpu_usage_percent or 0,
            "memory_usage_mb": metric.memory_usage_mb or 0,
            "network_requests": metric.network_requests_count or 0,
            "viewport_width": metric.viewport_width or 1920,
            "viewport_height": metric.viewport_height or 1080,
            "viewport_area": (metric.viewport_width or 1920) * (metric.viewport_height or 1080),
            "duration_per_step": (
                metric.duration_ms / (metric.step_count or 1)
                if (metric.step_count or 1) > 0 else 0
            )
        }
    
    def _calculate_z_score_anomaly(
        self, 
        current_value: float, 
        historical_values: List[float]
    ) -> Tuple[float, float]:
        """Calculate z-score and p-value for anomaly detection."""
        if len(historical_values) < 3:
            return 0.0, 1.0
        
        mean = np.mean(historical_values)
        std = np.std(historical_values, ddof=1)
        
        if std == 0:
            return 0.0, 1.0
        
        z_score = (current_value - mean) / std
        p_value = 2 * (1 - stats.norm.cdf(abs(z_score)))  # Two-tailed test
        
        return float(z_score), float(p_value)
    
    def _categorize_z_score_severity(self, abs_z_score: float) -> str:
        """Categorize anomaly severity based on z-score."""
        if abs_z_score > 5:
            return "critical"
        elif abs_z_score > 3:
            return "high"
        elif abs_z_score > 2:
            return "medium"
        else:
            return "low"
    
    async def _detect_pattern_anomalies(
        self,
        test_case_id: int,
        current_features: Dict[str, Any],
        historical_features: List[Dict[str, Any]],
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Detect pattern-based anomalies."""
        pattern_anomalies = []
        
        # Check for execution time patterns
        historical_durations = [hf.get("duration_ms", 0) for hf in historical_features]
        if len(historical_durations) >= 5:
            # Check for sudden increase in duration
            recent_avg = np.mean(historical_durations[:5])  # Last 5 executions
            older_avg = np.mean(historical_durations[5:])   # Earlier executions
            
            if len(historical_durations) > 5 and recent_avg > older_avg * 1.5:
                pattern_anomalies.append({
                    "type": "performance_degradation",
                    "feature": "duration_ms",
                    "current_value": current_features.get("duration_ms", 0),
                    "recent_avg": recent_avg,
                    "historical_avg": older_avg,
                    "severity": "high" if recent_avg > older_avg * 2 else "medium",
                    "description": "Test execution time has significantly increased recently"
                })
        
        # Check for retry pattern anomalies
        historical_retries = [hf.get("retry_count", 0) for hf in historical_features]
        recent_retry_rate = np.mean(historical_retries[:5]) if len(historical_retries) >= 5 else 0
        
        if recent_retry_rate > 0.5:  # More than 50% of recent tests had retries
            pattern_anomalies.append({
                "type": "reliability_issue",
                "feature": "retry_count",
                "current_value": current_features.get("retry_count", 0),
                "recent_retry_rate": recent_retry_rate,
                "severity": "high",
                "description": "Increased retry rate indicates reliability issues"
            })
        
        return pattern_anomalies
    
    def _analyze_severity_distribution(self, anomalies: List[Dict[str, Any]]) -> Dict[str, int]:
        """Analyze distribution of anomaly severities."""
        severity_count = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        
        for anomaly in anomalies:
            severity = anomaly.get("severity", "low")
            if severity in severity_count:
                severity_count[severity] += 1
        
        return severity_count
    
    def _group_by_environment(
        self, 
        metrics: List, 
        environment_context: Dict[str, Any]
    ) -> Dict[str, List]:
        """Group metrics by environment factors."""
        groups = {}
        
        for metric in metrics:
            # Create environment key
            browser = metric.browser_type or "unknown"
            viewport = f"{metric.viewport_width or 1920}x{metric.viewport_height or 1080}"
            
            env_key = f"{browser}_{viewport}"
            
            if env_key not in groups:
                groups[env_key] = []
            
            groups[env_key].append(metric)
        
        return groups
    
    async def _analyze_environment_group(
        self, 
        env_key: str, 
        env_metrics: List, 
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Analyze a specific environment group for anomalies."""
        anomalies = []
        
        if len(env_metrics) < 3:
            return anomalies
        
        # Extract performance metrics
        durations = [m.duration_ms for m in env_metrics]
        cpu_usages = [m.cpu_usage_percent or 0 for m in env_metrics]
        memory_usages = [m.memory_usage_mb or 0 for m in env_metrics]
        
        # Statistical analysis
        duration_mean = np.mean(durations)
        duration_std = np.std(durations)
        
        # Compare with other environments (simplified)
        # In a real implementation, you'd compare with baseline from other environments
        global_threshold = 10000  # 10 seconds as example threshold
        
        if duration_mean > global_threshold:
            anomalies.append({
                "environment": env_key,
                "anomaly_type": "slow_performance",
                "description": f"Environment {env_key} shows consistently slow performance",
                "significance": min(duration_mean / global_threshold, 2.0),
                "confidence": 0.8,
                "affected_metrics": ["duration_ms"],
                "baseline_data": {"global_threshold": global_threshold},
                "observed_data": {
                    "mean_duration": duration_mean,
                    "sample_count": len(env_metrics)
                }
            })
        
        return anomalies
    
    def _summarize_environment_analysis(self, environment_groups: Dict[str, List]) -> Dict[str, Any]:
        """Summarize environment analysis results."""
        summary = {
            "total_environments": len(environment_groups),
            "environment_details": {}
        }
        
        for env_key, metrics in environment_groups.items():
            durations = [m.duration_ms for m in metrics]
            summary["environment_details"][env_key] = {
                "sample_count": len(metrics),
                "avg_duration_ms": round(np.mean(durations), 2),
                "duration_std": round(np.std(durations), 2)
            }
        
        return summary
    
    async def _detect_statistical_anomalies(
        self, 
        hours_back: int, 
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Detect statistical anomalies using traditional statistical methods."""
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=hours_back)
            
            stmt = select(TestExecutionMetric).where(
                TestExecutionMetric.created_at > cutoff_time
            )
            result = await db.execute(stmt)
            metrics = result.scalars().all()
            
            if len(metrics) < 10:
                return {"message": "Insufficient data for statistical analysis"}
            
            # Convert to DataFrame
            df = pd.DataFrame([{
                "duration_ms": m.duration_ms,
                "cpu_usage_percent": m.cpu_usage_percent or 0,
                "memory_usage_mb": m.memory_usage_mb or 0
            } for m in metrics])
            
            statistical_anomalies = []
            
            # IQR-based outlier detection
            for column in ["duration_ms", "cpu_usage_percent", "memory_usage_mb"]:
                Q1 = df[column].quantile(0.25)
                Q3 = df[column].quantile(0.75)
                IQR = Q3 - Q1
                
                lower_bound = Q1 - 1.5 * IQR
                upper_bound = Q3 + 1.5 * IQR
                
                outliers = df[(df[column] < lower_bound) | (df[column] > upper_bound)]
                
                for idx, outlier in outliers.iterrows():
                    statistical_anomalies.append({
                        "method": "IQR",
                        "metric": column,
                        "value": float(outlier[column]),
                        "lower_bound": float(lower_bound),
                        "upper_bound": float(upper_bound),
                        "severity": "high" if (
                            outlier[column] < lower_bound - IQR or 
                            outlier[column] > upper_bound + IQR
                        ) else "medium"
                    })
            
            return {
                "detector": "statistical_anomaly_detector",
                "method": ["IQR"],
                "total_samples": len(metrics),
                "anomalies_detected": len(statistical_anomalies),
                "anomalies": statistical_anomalies[:20]  # Limit results
            }
            
        except Exception as e:
            logger.error("Statistical anomaly detection failed", error=str(e))
            return {"error": str(e)}
    
    def _summarize_anomaly_types(self, anomalies: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Summarize detected anomalies by type."""
        summary = {
            "by_severity": {"critical": 0, "high": 0, "medium": 0, "low": 0},
            "by_metric": {},
            "top_affected_metrics": []
        }
        
        metric_counts = {}
        
        for anomaly in anomalies:
            # Count by severity (if available)
            severity = "medium"  # Default
            if "severity" in anomaly:
                severity = anomaly["severity"]
            elif anomaly.get("anomaly_score", 0) > 0.8:
                severity = "high"
            
            if severity in summary["by_severity"]:
                summary["by_severity"][severity] += 1
            
            # Count by affected metrics
            affected = anomaly.get("affected_metrics", [])
            for metric in affected:
                metric_counts[metric] = metric_counts.get(metric, 0) + 1
        
        # Top affected metrics
        summary["top_affected_metrics"] = sorted(
            metric_counts.items(), key=lambda x: x[1], reverse=True
        )[:5]
        
        return summary
    
    def _summarize_comprehensive_scan(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Summarize results from comprehensive anomaly scan."""
        total_anomalies = 0
        scan_errors = 0
        
        for scan_type, scan_result in results.items():
            if "error" in scan_result:
                scan_errors += 1
            else:
                anomaly_count = scan_result.get("anomalies_detected", 0)
                total_anomalies += anomaly_count
        
        return {
            "total_anomalies": total_anomalies,
            "scan_types_completed": len(results) - scan_errors,
            "scan_errors": scan_errors,
            "scan_success_rate": (len(results) - scan_errors) / len(results) if results else 0
        }
    
    def _calculate_investigation_priority(self, anomaly) -> str:
        """Calculate investigation priority for an anomaly."""
        score = anomaly.anomaly_score
        confidence = anomaly.confidence_level or 0
        
        # Combine score and confidence
        priority_score = score * confidence
        
        if priority_score > 0.8:
            return "critical"
        elif priority_score > 0.6:
            return "high"
        elif priority_score > 0.4:
            return "medium"
        else:
            return "low"


# Global anomaly detection service instance
anomaly_detection_service = AnomalyDetectionService()