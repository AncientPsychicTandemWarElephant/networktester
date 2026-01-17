"""
Feature Extraction Service for WinTestLab v7 Day 7.
Processes test execution data to extract features for ML models.
"""

import asyncio
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
import json
import structlog

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func, desc, text

from core.database import get_db_session
from models.ml_models import MLFeatureVector, TestExecutionMetric

logger = structlog.get_logger()


class FeatureExtractionService:
    """Service for extracting features from test execution data for ML models."""
    
    def __init__(self):
        self.feature_cache = {}
        self.cache_ttl = 300  # 5 minutes cache TTL
        
        # Feature extraction configurations
        self.feature_configs = {
            "basic_performance": [
                "duration_ms", "cpu_usage_percent", "memory_usage_mb",
                "network_requests_count", "step_count", "retry_count"
            ],
            "derived_performance": [
                "duration_per_step", "memory_per_request", "cpu_efficiency",
                "network_intensity", "retry_rate"
            ],
            "historical_features": [
                "avg_historical_duration", "duration_trend", "success_rate_7d",
                "recent_failure_count", "performance_stability"
            ],
            "contextual_features": [
                "browser_type_encoded", "viewport_area", "time_of_day",
                "day_of_week", "test_complexity_score"
            ]
        }
    
    async def extract_test_features(
        self,
        test_case_id: int,
        execution_context: Dict[str, Any],
        db: Optional[AsyncSession] = None,
        feature_sets: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Extract comprehensive features for a specific test case."""
        try:
            logger.info(f"Extracting features for test case {test_case_id}")
            
            # Default to all feature sets if not specified
            if feature_sets is None:
                feature_sets = list(self.feature_configs.keys())
            
            # Check cache first
            cache_key = f"features_{test_case_id}_{hash(str(sorted(execution_context.items())))}"
            if cache_key in self.feature_cache:
                cache_entry = self.feature_cache[cache_key]
                if datetime.utcnow().timestamp() - cache_entry["timestamp"] < self.cache_ttl:
                    return cache_entry["features"]
            
            features = {}
            
            # Extract basic performance features
            if "basic_performance" in feature_sets:
                basic_features = self._extract_basic_performance_features(execution_context)
                features.update(basic_features)
            
            # Extract derived performance features
            if "derived_performance" in feature_sets:
                derived_features = self._extract_derived_performance_features(features, execution_context)
                features.update(derived_features)
            
            # Extract historical features
            if "historical_features" in feature_sets:
                historical_features = await self._extract_historical_features(test_case_id, db)
                features.update(historical_features)
            
            # Extract contextual features
            if "contextual_features" in feature_sets:
                contextual_features = self._extract_contextual_features(execution_context)
                features.update(contextual_features)
            
            # Add metadata
            features["extraction_timestamp"] = datetime.utcnow().isoformat()
            features["feature_version"] = "1.0"
            features["test_case_id"] = test_case_id
            
            # Cache the results
            self.feature_cache[cache_key] = {
                "features": features,
                "timestamp": datetime.utcnow().timestamp()
            }
            
            logger.info(
                f"Feature extraction completed",
                test_case_id=test_case_id,
                feature_count=len(features)
            )
            
            return features
            
        except Exception as e:
            logger.error(f"Feature extraction failed", test_case_id=test_case_id, error=str(e))
            return {}
    
    async def extract_batch_features(
        self,
        test_cases: List[Tuple[int, Dict[str, Any]]],  # [(test_case_id, execution_context)]
        db: Optional[AsyncSession] = None,
        feature_sets: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """Extract features for multiple test cases in batch."""
        try:
            logger.info(f"Extracting batch features for {len(test_cases)} test cases")
            
            batch_features = []
            
            # Process in parallel where possible
            tasks = []
            for test_case_id, execution_context in test_cases:
                task = self.extract_test_features(test_case_id, execution_context, db, feature_sets)
                tasks.append(task)
            
            # Execute all extractions
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(f"Batch feature extraction failed for index {i}", error=str(result))
                    batch_features.append({})
                else:
                    batch_features.append(result)
            
            logger.info(f"Batch feature extraction completed", total=len(batch_features))
            return batch_features
            
        except Exception as e:
            logger.error("Batch feature extraction failed", error=str(e))
            return []
    
    async def store_feature_vector(
        self,
        test_case_id: int,
        execution_id: Optional[int],
        features: Dict[str, Any],
        feature_set_name: str = "default",
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Store extracted features as a feature vector in the database."""
        try:
            # Process features for storage
            processed_features = self._process_features_for_storage(features)
            
            # Calculate feature quality metrics
            quality_metrics = self._calculate_feature_quality(features)
            
            # Create feature vector record
            feature_vector = MLFeatureVector(
                test_case_id=test_case_id,
                execution_id=execution_id,
                feature_set_name=feature_set_name,
                feature_set_version="1.0",
                raw_features=features,
                processed_features=processed_features,
                feature_count=len(features),
                missing_features=quality_metrics["missing_features"],
                feature_quality_score=quality_metrics["quality_score"],
                processing_pipeline=quality_metrics["processing_steps"],
                created_at=datetime.utcnow()
            )
            
            db.add(feature_vector)
            await db.commit()
            
            result = {
                "feature_vector_id": feature_vector.id,
                "test_case_id": test_case_id,
                "execution_id": execution_id,
                "feature_count": len(features),
                "quality_score": quality_metrics["quality_score"],
                "stored_at": feature_vector.created_at.isoformat()
            }
            
            logger.info(
                f"Feature vector stored",
                feature_vector_id=feature_vector.id,
                test_case_id=test_case_id,
                feature_count=len(features)
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to store feature vector", test_case_id=test_case_id, error=str(e))
            return {"error": str(e)}
    
    async def get_feature_vectors(
        self,
        test_case_ids: Optional[List[int]] = None,
        feature_set_name: Optional[str] = None,
        days_back: int = 30,
        db: Optional[AsyncSession] = None
    ) -> List[Dict[str, Any]]:
        """Retrieve stored feature vectors."""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_back)
            
            stmt = select(MLFeatureVector).where(
                MLFeatureVector.created_at > cutoff_date
            )
            
            if test_case_ids:
                stmt = stmt.where(MLFeatureVector.test_case_id.in_(test_case_ids))
            
            if feature_set_name:
                stmt = stmt.where(MLFeatureVector.feature_set_name == feature_set_name)
            
            stmt = stmt.order_by(desc(MLFeatureVector.created_at))
            
            result = await db.execute(stmt)
            feature_vectors = result.scalars().all()
            
            vectors = []
            for fv in feature_vectors:
                vectors.append({
                    "feature_vector_id": fv.id,
                    "test_case_id": fv.test_case_id,
                    "execution_id": fv.execution_id,
                    "feature_set_name": fv.feature_set_name,
                    "feature_set_version": fv.feature_set_version,
                    "raw_features": fv.raw_features,
                    "processed_features": fv.processed_features,
                    "feature_count": fv.feature_count,
                    "feature_quality_score": fv.feature_quality_score,
                    "created_at": fv.created_at.isoformat()
                })
            
            return vectors
            
        except Exception as e:
            logger.error("Failed to get feature vectors", error=str(e))
            return []
    
    async def analyze_feature_importance(
        self,
        feature_vectors: List[Dict[str, Any]],
        target_metric: str = "duration_ms",
        method: str = "correlation"
    ) -> Dict[str, Any]:
        """Analyze the importance of different features for predicting a target metric."""
        try:
            logger.info(f"Analyzing feature importance for {target_metric}")
            
            if len(feature_vectors) < 10:
                return {
                    "error": "Insufficient data for feature importance analysis",
                    "samples": len(feature_vectors)
                }
            
            # Prepare data for analysis
            df = self._prepare_feature_importance_data(feature_vectors, target_metric)
            
            if df.empty:
                return {"error": "Failed to prepare data for analysis"}
            
            importance_results = {}
            
            if method == "correlation":
                importance_results = self._analyze_correlation_importance(df, target_metric)
            elif method == "mutual_information":
                importance_results = self._analyze_mutual_information_importance(df, target_metric)
            else:
                # Default to correlation
                importance_results = self._analyze_correlation_importance(df, target_metric)
            
            # Add summary statistics
            importance_results["analysis_summary"] = {
                "samples_analyzed": len(df),
                "features_analyzed": len(df.columns) - 1,  # Subtract target column
                "target_metric": target_metric,
                "method": method,
                "analyzed_at": datetime.utcnow().isoformat()
            }
            
            logger.info(
                f"Feature importance analysis completed",
                target_metric=target_metric,
                features_analyzed=len(df.columns) - 1
            )
            
            return importance_results
            
        except Exception as e:
            logger.error(f"Feature importance analysis failed", target_metric=target_metric, error=str(e))
            return {"error": str(e)}
    
    async def create_feature_engineering_pipeline(
        self,
        base_features: Dict[str, Any],
        engineering_steps: List[str]
    ) -> Dict[str, Any]:
        """Create an advanced feature engineering pipeline."""
        try:
            logger.info("Creating feature engineering pipeline")
            
            engineered_features = base_features.copy()
            processing_steps = []
            
            for step in engineering_steps:
                if step == "polynomial_features":
                    poly_features = self._create_polynomial_features(engineered_features)
                    engineered_features.update(poly_features)
                    processing_steps.append("polynomial_expansion")
                
                elif step == "interaction_features":
                    interaction_features = self._create_interaction_features(engineered_features)
                    engineered_features.update(interaction_features)
                    processing_steps.append("feature_interactions")
                
                elif step == "time_based_features":
                    time_features = self._create_time_based_features()
                    engineered_features.update(time_features)
                    processing_steps.append("temporal_features")
                
                elif step == "statistical_features":
                    stat_features = self._create_statistical_features(engineered_features)
                    engineered_features.update(stat_features)
                    processing_steps.append("statistical_aggregations")
                
                elif step == "normalization":
                    normalized_features = self._normalize_features(engineered_features)
                    engineered_features.update(normalized_features)
                    processing_steps.append("feature_normalization")
            
            pipeline_result = {
                "original_feature_count": len(base_features),
                "engineered_feature_count": len(engineered_features),
                "features_added": len(engineered_features) - len(base_features),
                "processing_steps": processing_steps,
                "engineered_features": engineered_features
            }
            
            logger.info(
                f"Feature engineering completed",
                original_features=len(base_features),
                engineered_features=len(engineered_features)
            )
            
            return pipeline_result
            
        except Exception as e:
            logger.error("Feature engineering pipeline failed", error=str(e))
            return {"error": str(e)}
    
    # Private helper methods
    
    def _extract_basic_performance_features(self, execution_context: Dict[str, Any]) -> Dict[str, Any]:
        """Extract basic performance features from execution context."""
        features = {}
        
        # Direct mappings from execution context
        basic_mappings = {
            "duration_ms": "duration_ms",
            "cpu_usage_percent": "cpu_usage_percent",
            "memory_usage_mb": "memory_usage_mb",
            "network_requests_count": "network_requests_count",
            "step_count": "step_count",
            "retry_count": "retry_count"
        }
        
        for feature_name, context_key in basic_mappings.items():
            value = execution_context.get(context_key, 0)
            features[feature_name] = float(value) if value is not None else 0.0
        
        # Additional basic features
        features["test_complexity_score"] = float(execution_context.get("test_complexity_score", 0.5))
        features["assertion_count"] = float(execution_context.get("assertion_count", 1))
        
        return features
    
    def _extract_derived_performance_features(
        self, 
        base_features: Dict[str, Any], 
        execution_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract derived performance features."""
        derived = {}
        
        # Duration-based derived features
        duration = base_features.get("duration_ms", 0)
        step_count = base_features.get("step_count", 1)
        
        derived["duration_per_step"] = duration / step_count if step_count > 0 else 0
        derived["duration_log"] = np.log1p(duration)  # log(1 + duration) for stability
        
        # Resource efficiency features
        cpu_usage = base_features.get("cpu_usage_percent", 0)
        memory_usage = base_features.get("memory_usage_mb", 0)
        
        derived["cpu_efficiency"] = duration / (cpu_usage + 1) if cpu_usage >= 0 else 0
        derived["memory_efficiency"] = duration / (memory_usage + 1) if memory_usage >= 0 else 0
        
        # Network-related derived features
        network_requests = base_features.get("network_requests_count", 0)
        derived["memory_per_request"] = memory_usage / network_requests if network_requests > 0 else 0
        derived["network_intensity"] = network_requests / step_count if step_count > 0 else 0
        
        # Retry and reliability features
        retry_count = base_features.get("retry_count", 0)
        derived["retry_rate"] = retry_count / step_count if step_count > 0 else 0
        derived["has_retries"] = 1.0 if retry_count > 0 else 0.0
        
        # Complexity-based features
        complexity = base_features.get("test_complexity_score", 0.5)
        derived["complexity_duration_ratio"] = duration / (complexity * 10000 + 1)  # Normalize complexity
        derived["steps_per_complexity"] = step_count / (complexity + 0.1)
        
        return derived
    
    async def _extract_historical_features(self, test_case_id: int, db: AsyncSession) -> Dict[str, Any]:
        """Extract historical features for a test case."""
        historical = {}
        
        try:
            # Get historical metrics for this test case (last 30 days)
            cutoff_date = datetime.utcnow() - timedelta(days=30)
            
            stmt = select(TestExecutionMetric).where(
                and_(
                    TestExecutionMetric.test_case_id == test_case_id,
                    TestExecutionMetric.created_at > cutoff_date
                )
            ).order_by(desc(TestExecutionMetric.created_at)).limit(50)  # Limit to recent 50 executions
            
            result = await db.execute(stmt)
            historical_metrics = result.scalars().all()
            
            if historical_metrics:
                durations = [m.duration_ms for m in historical_metrics]
                retry_counts = [m.retry_count or 0 for m in historical_metrics]
                
                # Historical duration features
                historical["avg_historical_duration"] = np.mean(durations)
                historical["median_historical_duration"] = np.median(durations)
                historical["std_historical_duration"] = np.std(durations)
                historical["min_historical_duration"] = np.min(durations)
                historical["max_historical_duration"] = np.max(durations)
                
                # Duration trend analysis
                if len(durations) >= 5:
                    recent_avg = np.mean(durations[:5])  # Last 5 executions
                    older_avg = np.mean(durations[5:]) if len(durations) > 5 else recent_avg
                    
                    historical["duration_trend"] = (recent_avg - older_avg) / older_avg if older_avg > 0 else 0
                else:
                    historical["duration_trend"] = 0.0
                
                # Success rate estimation (based on retries as proxy)
                success_executions = sum(1 for count in retry_counts if count == 0)
                historical["success_rate_historical"] = success_executions / len(retry_counts)
                
                # Recent failure analysis
                recent_failures = sum(1 for count in retry_counts[:10] if count > 0)  # Last 10 executions
                historical["recent_failure_count"] = recent_failures
                historical["recent_failure_rate"] = recent_failures / min(10, len(retry_counts))
                
                # Performance stability
                cv = np.std(durations) / np.mean(durations) if np.mean(durations) > 0 else 0
                historical["performance_stability"] = max(0, 1 - cv)  # Higher = more stable
                
                # Execution frequency
                if len(historical_metrics) > 1:
                    time_diffs = [
                        (historical_metrics[i-1].created_at - historical_metrics[i].created_at).total_seconds()
                        for i in range(1, len(historical_metrics))
                    ]
                    historical["avg_execution_interval_hours"] = np.mean(time_diffs) / 3600
                else:
                    historical["avg_execution_interval_hours"] = 24.0  # Default
            else:
                # Default values when no historical data
                historical.update({
                    "avg_historical_duration": 5000.0,  # 5 seconds default
                    "median_historical_duration": 5000.0,
                    "std_historical_duration": 1000.0,
                    "min_historical_duration": 1000.0,
                    "max_historical_duration": 10000.0,
                    "duration_trend": 0.0,
                    "success_rate_historical": 0.9,
                    "recent_failure_count": 0.0,
                    "recent_failure_rate": 0.0,
                    "performance_stability": 0.5,
                    "avg_execution_interval_hours": 24.0
                })
            
        except Exception as e:
            logger.error(f"Failed to extract historical features", test_case_id=test_case_id, error=str(e))
            # Return default values on error
            historical.update({
                "avg_historical_duration": 5000.0,
                "duration_trend": 0.0,
                "success_rate_historical": 0.9,
                "performance_stability": 0.5
            })
        
        return historical
    
    def _extract_contextual_features(self, execution_context: Dict[str, Any]) -> Dict[str, Any]:
        """Extract contextual features from execution environment."""
        contextual = {}
        
        # Browser and environment features
        browser_type = execution_context.get("browser_type", "chromium")
        browser_encodings = {"chromium": 0, "firefox": 1, "webkit": 2, "safari": 2}
        contextual["browser_type_encoded"] = browser_encodings.get(browser_type, 0)
        
        # Viewport features
        viewport_width = execution_context.get("viewport_width", 1920)
        viewport_height = execution_context.get("viewport_height", 1080)
        contextual["viewport_width"] = viewport_width
        contextual["viewport_height"] = viewport_height
        contextual["viewport_area"] = viewport_width * viewport_height
        contextual["viewport_aspect_ratio"] = viewport_width / viewport_height if viewport_height > 0 else 1.0
        
        # Time-based contextual features
        now = datetime.utcnow()
        contextual["time_of_day"] = now.hour + now.minute / 60.0  # Hour as decimal
        contextual["day_of_week"] = now.weekday()  # 0 = Monday, 6 = Sunday
        contextual["is_weekend"] = 1.0 if now.weekday() >= 5 else 0.0
        contextual["is_business_hours"] = 1.0 if 9 <= now.hour <= 17 else 0.0
        
        # Test characteristics
        contextual["test_complexity_score"] = execution_context.get("test_complexity_score", 0.5)
        contextual["is_headless"] = 1.0 if execution_context.get("headless", True) else 0.0
        
        # Environment load indicators (simplified)
        contextual["estimated_system_load"] = min(1.0, max(0.0, 
            execution_context.get("cpu_usage_percent", 0) / 100.0 +
            execution_context.get("memory_usage_mb", 0) / 1000.0
        ))
        
        return contextual
    
    def _process_features_for_storage(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Process features for database storage."""
        processed = {}
        
        for key, value in features.items():
            if isinstance(value, (int, float)):
                # Handle NaN and infinity values
                if np.isnan(value) or np.isinf(value):
                    processed[key] = 0.0
                else:
                    processed[key] = float(value)
            elif isinstance(value, str):
                processed[key] = value
            elif isinstance(value, bool):
                processed[key] = 1.0 if value else 0.0
            else:
                # Convert other types to string
                processed[key] = str(value)
        
        return processed
    
    def _calculate_feature_quality(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate quality metrics for extracted features."""
        quality_metrics = {
            "missing_features": [],
            "quality_score": 0.0,
            "processing_steps": ["extraction", "validation"]
        }
        
        total_features = len(features)
        missing_count = 0
        invalid_count = 0
        
        for key, value in features.items():
            if value is None:
                quality_metrics["missing_features"].append(key)
                missing_count += 1
            elif isinstance(value, (int, float)) and (np.isnan(value) or np.isinf(value)):
                invalid_count += 1
        
        # Calculate quality score (0.0 to 1.0)
        if total_features > 0:
            valid_features = total_features - missing_count - invalid_count
            quality_metrics["quality_score"] = valid_features / total_features
        
        return quality_metrics
    
    def _prepare_feature_importance_data(
        self, 
        feature_vectors: List[Dict[str, Any]], 
        target_metric: str
    ) -> pd.DataFrame:
        """Prepare data for feature importance analysis."""
        data_rows = []
        
        for fv in feature_vectors:
            processed_features = fv.get("processed_features", {})
            if processed_features and target_metric in processed_features:
                data_rows.append(processed_features)
        
        if not data_rows:
            return pd.DataFrame()
        
        df = pd.DataFrame(data_rows)
        
        # Remove non-numeric columns and handle missing values
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        df = df[numeric_cols].fillna(0)
        
        return df
    
    def _analyze_correlation_importance(self, df: pd.DataFrame, target_metric: str) -> Dict[str, Any]:
        """Analyze feature importance using correlation."""
        if target_metric not in df.columns:
            return {"error": f"Target metric '{target_metric}' not found in data"}
        
        # Calculate correlations with target
        correlations = df.corr()[target_metric].abs().sort_values(ascending=False)
        
        # Remove self-correlation
        correlations = correlations.drop(target_metric)
        
        importance_scores = []
        for feature, correlation in correlations.items():
            importance_scores.append({
                "feature": feature,
                "importance_score": float(correlation),
                "rank": len(importance_scores) + 1
            })
        
        return {
            "method": "correlation",
            "feature_importance": importance_scores,
            "top_features": importance_scores[:10],  # Top 10 most important
            "importance_statistics": {
                "max_importance": float(correlations.max()) if len(correlations) > 0 else 0.0,
                "mean_importance": float(correlations.mean()) if len(correlations) > 0 else 0.0,
                "features_above_threshold": int(sum(correlations > 0.3))
            }
        }
    
    def _analyze_mutual_information_importance(self, df: pd.DataFrame, target_metric: str) -> Dict[str, Any]:
        """Analyze feature importance using mutual information (simplified version)."""
        # This is a simplified implementation
        # In practice, you might use sklearn.feature_selection.mutual_info_regression
        
        if target_metric not in df.columns:
            return {"error": f"Target metric '{target_metric}' not found in data"}
        
        # For now, fall back to correlation analysis
        return self._analyze_correlation_importance(df, target_metric)
    
    def _create_polynomial_features(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Create polynomial features from existing numeric features."""
        poly_features = {}
        
        numeric_features = {
            k: v for k, v in features.items() 
            if isinstance(v, (int, float)) and not np.isnan(v) and not np.isinf(v)
        }
        
        # Create squared features for key metrics
        important_features = [
            "duration_ms", "cpu_usage_percent", "memory_usage_mb", 
            "step_count", "test_complexity_score"
        ]
        
        for feature in important_features:
            if feature in numeric_features:
                value = numeric_features[feature]
                poly_features[f"{feature}_squared"] = value ** 2
                poly_features[f"{feature}_sqrt"] = np.sqrt(abs(value))
        
        return poly_features
    
    def _create_interaction_features(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Create interaction features between related metrics."""
        interaction_features = {}
        
        # Define meaningful interactions
        interactions = [
            ("duration_ms", "step_count"),
            ("cpu_usage_percent", "memory_usage_mb"),
            ("network_requests_count", "duration_ms"),
            ("test_complexity_score", "step_count"),
            ("viewport_width", "viewport_height")
        ]
        
        for feature1, feature2 in interactions:
            if (feature1 in features and feature2 in features and
                isinstance(features[feature1], (int, float)) and 
                isinstance(features[feature2], (int, float))):
                
                val1 = features[feature1]
                val2 = features[feature2]
                
                if not (np.isnan(val1) or np.isnan(val2) or np.isinf(val1) or np.isinf(val2)):
                    interaction_features[f"{feature1}_x_{feature2}"] = val1 * val2
                    
                    # Ratio features
                    if val2 != 0:
                        interaction_features[f"{feature1}_div_{feature2}"] = val1 / val2
        
        return interaction_features
    
    def _create_time_based_features(self) -> Dict[str, Any]:
        """Create additional time-based features."""
        now = datetime.utcnow()
        
        time_features = {
            "hour_sin": np.sin(2 * np.pi * now.hour / 24),
            "hour_cos": np.cos(2 * np.pi * now.hour / 24),
            "day_of_week_sin": np.sin(2 * np.pi * now.weekday() / 7),
            "day_of_week_cos": np.cos(2 * np.pi * now.weekday() / 7),
            "is_monday": 1.0 if now.weekday() == 0 else 0.0,
            "is_friday": 1.0 if now.weekday() == 4 else 0.0,
            "month": now.month,
            "quarter": (now.month - 1) // 3 + 1
        }
        
        return time_features
    
    def _create_statistical_features(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Create statistical aggregation features."""
        stat_features = {}
        
        # Get numeric features for statistical operations
        numeric_values = [
            v for v in features.values() 
            if isinstance(v, (int, float)) and not np.isnan(v) and not np.isinf(v)
        ]
        
        if numeric_values:
            stat_features["feature_mean"] = np.mean(numeric_values)
            stat_features["feature_std"] = np.std(numeric_values)
            stat_features["feature_median"] = np.median(numeric_values)
            stat_features["feature_max"] = np.max(numeric_values)
            stat_features["feature_min"] = np.min(numeric_values)
            stat_features["feature_range"] = np.max(numeric_values) - np.min(numeric_values)
            stat_features["feature_skewness"] = float(pd.Series(numeric_values).skew())
            stat_features["feature_kurtosis"] = float(pd.Series(numeric_values).kurtosis())
        
        return stat_features
    
    def _normalize_features(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Create normalized versions of numeric features."""
        normalized_features = {}
        
        # Define normalization ranges for different feature types
        normalization_configs = {
            "duration_ms": {"min": 0, "max": 300000},  # 0 to 5 minutes
            "cpu_usage_percent": {"min": 0, "max": 100},
            "memory_usage_mb": {"min": 0, "max": 2000},  # 0 to 2GB
            "step_count": {"min": 1, "max": 100},
            "network_requests_count": {"min": 0, "max": 200}
        }
        
        for feature_name, value in features.items():
            if isinstance(value, (int, float)) and not np.isnan(value) and not np.isinf(value):
                # Check if we have a specific normalization config
                if feature_name in normalization_configs:
                    config = normalization_configs[feature_name]
                    normalized_value = (value - config["min"]) / (config["max"] - config["min"])
                    normalized_value = max(0, min(1, normalized_value))  # Clamp to [0, 1]
                    normalized_features[f"{feature_name}_normalized"] = normalized_value
                
                # Z-score normalization (standardization) - simplified version
                # In practice, you'd use historical data to calculate mean and std
                if abs(value) > 0.001:  # Avoid division by very small numbers
                    normalized_features[f"{feature_name}_zscore"] = (value - np.mean([value])) / (np.std([value, 0]) + 0.001)
        
        return normalized_features


# Global feature extraction service instance
feature_extraction_service = FeatureExtractionService()