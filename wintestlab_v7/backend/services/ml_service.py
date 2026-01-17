"""
ML Service for WinTestLab v7 Day 7.
Core machine learning service for model training, inference, and management.
"""

import asyncio
import json
import joblib
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import structlog

from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, IsolationForest
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.cluster import KMeans
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    mean_squared_error, r2_score
)

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc, func

from core.database import get_db_session
from models.ml_models import (
    MLModelHistory, TestExecutionMetric, MLFeatureVector,
    MLPrediction, AnomalyDetectionResult
)

logger = structlog.get_logger()


class MLModelManager:
    """Manages ML models for test prediction and analysis."""
    
    def __init__(self):
        self.models_dir = Path("ml_models")
        self.models_dir.mkdir(exist_ok=True)
        
        # Active models cache
        self._active_models: Dict[str, Dict] = {}
        self._scalers: Dict[str, StandardScaler] = {}
        
        # Model configurations
        self.model_configs = {
            "test_failure_predictor": {
                "type": "RandomForestClassifier",
                "params": {"n_estimators": 50, "max_depth": 10, "random_state": 42},
                "features": [
                    "test_complexity_score", "step_count", "assertion_count",
                    "avg_duration_ms", "retry_count", "browser_type_encoded",
                    "viewport_area", "recent_failure_rate"
                ]
            },
            "duration_estimator": {
                "type": "RandomForestRegressor", 
                "params": {"n_estimators": 50, "max_depth": 8, "random_state": 42},
                "features": [
                    "test_complexity_score", "step_count", "assertion_count",
                    "browser_type_encoded", "viewport_area", "historical_avg_duration"
                ]
            },
            "performance_anomaly_detector": {
                "type": "IsolationForest",
                "params": {"contamination": 0.1, "random_state": 42},
                "features": [
                    "duration_ms", "cpu_usage_percent", "memory_usage_mb",
                    "network_requests_count", "step_count"
                ]
            }
        }
    
    async def train_model(
        self, 
        model_name: str, 
        db: AsyncSession,
        force_retrain: bool = False
    ) -> Dict[str, Any]:
        """Train a specific ML model with available data."""
        try:
            logger.info(f"Starting training for model: {model_name}")
            
            if model_name not in self.model_configs:
                raise ValueError(f"Unknown model: {model_name}")
            
            config = self.model_configs[model_name]
            
            # Check if recent model exists and force_retrain is False
            if not force_retrain:
                recent_model = await self._get_recent_model(db, model_name)
                if recent_model:
                    logger.info(f"Recent model found for {model_name}, skipping training")
                    return {"status": "skipped", "message": "Recent model exists"}
            
            # Fetch training data
            training_data = await self._fetch_training_data(db, model_name)
            if len(training_data) < 10:  # Minimum data requirement
                logger.warning(f"Insufficient data for {model_name}: {len(training_data)} samples")
                return {"status": "insufficient_data", "samples": len(training_data)}
            
            # Prepare features and target
            X, y = await self._prepare_training_data(training_data, config)
            
            if len(X) == 0:
                return {"status": "no_valid_data"}
            
            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42
            )
            
            # Train model
            model = self._create_model(config["type"], config["params"])
            
            # Fit scaler for features
            scaler = StandardScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            X_test_scaled = scaler.transform(X_test)
            
            # Train the model
            start_time = datetime.utcnow()
            model.fit(X_train_scaled, y_train)
            training_time = (datetime.utcnow() - start_time).total_seconds()
            
            # Evaluate model
            metrics = await self._evaluate_model(
                model, X_test_scaled, y_test, X_train_scaled, y_train, config["type"]
            )
            
            # Cross-validation
            cv_scores = cross_val_score(model, X_train_scaled, y_train, cv=5)
            
            # Save model and scaler
            model_version = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            model_path = self.models_dir / f"{model_name}_{model_version}.joblib"
            scaler_path = self.models_dir / f"{model_name}_{model_version}_scaler.joblib"
            
            joblib.dump(model, model_path)
            joblib.dump(scaler, scaler_path)
            
            # Save to database
            model_history = MLModelHistory(
                model_name=model_name,
                model_version=model_version,
                model_type=config["type"],
                training_data_size=len(training_data),
                training_features=config["features"],
                hyperparameters=config["params"],
                accuracy_score=metrics.get("accuracy"),
                precision_score=metrics.get("precision"),
                recall_score=metrics.get("recall"),
                f1_score=metrics.get("f1"),
                mean_squared_error=metrics.get("mse"),
                r2_score=metrics.get("r2"),
                cv_scores=cv_scores.tolist(),
                cv_mean=float(cv_scores.mean()),
                cv_std=float(cv_scores.std()),
                is_active=True,
                is_production=False,
                model_file_path=str(model_path),
                feature_scaler_path=str(scaler_path),
                trained_at=datetime.utcnow()
            )
            
            db.add(model_history)
            await db.commit()
            
            # Update cache
            self._active_models[model_name] = {
                "model": model,
                "version": model_version,
                "trained_at": datetime.utcnow(),
                "features": config["features"]
            }
            self._scalers[model_name] = scaler
            
            logger.info(
                f"Model training completed",
                model_name=model_name,
                version=model_version,
                training_time=training_time,
                samples=len(training_data),
                metrics=metrics
            )
            
            return {
                "status": "success",
                "model_name": model_name,
                "version": model_version,
                "training_time": training_time,
                "samples": len(training_data),
                "metrics": metrics,
                "cv_mean": float(cv_scores.mean())
            }
            
        except Exception as e:
            logger.error(f"Model training failed", model_name=model_name, error=str(e))
            return {"status": "error", "error": str(e)}
    
    async def predict(
        self, 
        model_name: str,
        features: Dict[str, Any],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Make a prediction using the specified model."""
        try:
            # Load model if not in cache
            if model_name not in self._active_models:
                await self._load_active_model(db, model_name)
            
            if model_name not in self._active_models:
                raise ValueError(f"Model {model_name} not available")
            
            model_info = self._active_models[model_name]
            model = model_info["model"]
            scaler = self._scalers.get(model_name)
            
            # Prepare features
            feature_vector = self._prepare_feature_vector(features, model_info["features"])
            
            if scaler:
                feature_vector = scaler.transform([feature_vector])
            else:
                feature_vector = np.array([feature_vector])
            
            # Make prediction
            prediction = model.predict(feature_vector)[0]
            
            # Get prediction probability/confidence if available
            confidence = None
            if hasattr(model, "predict_proba"):
                probabilities = model.predict_proba(feature_vector)[0]
                confidence = float(np.max(probabilities))
            elif hasattr(model, "decision_function"):
                decision_scores = model.decision_function(feature_vector)
                confidence = float(np.abs(decision_scores[0]))
            
            result = {
                "prediction": float(prediction) if isinstance(prediction, (np.integer, np.floating)) else prediction,
                "confidence": confidence,
                "model_version": model_info["version"],
                "features_used": model_info["features"],
                "predicted_at": datetime.utcnow().isoformat()
            }
            
            logger.info(
                f"Prediction made",
                model_name=model_name,
                prediction=result["prediction"],
                confidence=confidence
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Prediction failed", model_name=model_name, error=str(e))
            return {"error": str(e)}
    
    async def batch_predict(
        self,
        model_name: str,
        features_list: List[Dict[str, Any]],
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Make batch predictions for multiple feature sets."""
        try:
            # Load model if not in cache
            if model_name not in self._active_models:
                await self._load_active_model(db, model_name)
            
            if model_name not in self._active_models:
                raise ValueError(f"Model {model_name} not available")
            
            model_info = self._active_models[model_name]
            model = model_info["model"]
            scaler = self._scalers.get(model_name)
            
            # Prepare all features
            feature_vectors = []
            for features in features_list:
                vector = self._prepare_feature_vector(features, model_info["features"])
                feature_vectors.append(vector)
            
            feature_matrix = np.array(feature_vectors)
            
            if scaler:
                feature_matrix = scaler.transform(feature_matrix)
            
            # Make batch predictions
            predictions = model.predict(feature_matrix)
            
            # Get confidences if available
            confidences = None
            if hasattr(model, "predict_proba"):
                probabilities = model.predict_proba(feature_matrix)
                confidences = np.max(probabilities, axis=1)
            elif hasattr(model, "decision_function"):
                decision_scores = model.decision_function(feature_matrix)
                confidences = np.abs(decision_scores)
            
            # Format results
            results = []
            for i, prediction in enumerate(predictions):
                result = {
                    "prediction": float(prediction) if isinstance(prediction, (np.integer, np.floating)) else prediction,
                    "confidence": float(confidences[i]) if confidences is not None else None,
                    "model_version": model_info["version"],
                    "predicted_at": datetime.utcnow().isoformat()
                }
                results.append(result)
            
            logger.info(f"Batch prediction completed", model_name=model_name, count=len(results))
            return results
            
        except Exception as e:
            logger.error(f"Batch prediction failed", model_name=model_name, error=str(e))
            return [{"error": str(e)} for _ in features_list]
    
    async def get_model_info(self, model_name: str, db: AsyncSession) -> Dict[str, Any]:
        """Get information about a specific model."""
        try:
            # Get latest model from database
            stmt = select(MLModelHistory).where(
                and_(
                    MLModelHistory.model_name == model_name,
                    MLModelHistory.is_active == True
                )
            ).order_by(desc(MLModelHistory.trained_at)).limit(1)
            
            result = await db.execute(stmt)
            model = result.scalar_one_or_none()
            
            if not model:
                return {"error": "Model not found"}
            
            return {
                "model_name": model.model_name,
                "version": model.model_version,
                "type": model.model_type,
                "training_data_size": model.training_data_size,
                "features": model.training_features,
                "accuracy": model.accuracy_score,
                "precision": model.precision_score,
                "recall": model.recall_score,
                "f1_score": model.f1_score,
                "mse": model.mean_squared_error,
                "r2_score": model.r2_score,
                "cv_mean": model.cv_mean,
                "cv_std": model.cv_std,
                "is_production": model.is_production,
                "trained_at": model.trained_at.isoformat() if model.trained_at else None
            }
            
        except Exception as e:
            logger.error(f"Failed to get model info", model_name=model_name, error=str(e))
            return {"error": str(e)}
    
    async def list_models(self, db: AsyncSession) -> List[Dict[str, Any]]:
        """List all available models."""
        try:
            stmt = select(MLModelHistory).where(
                MLModelHistory.is_active == True
            ).order_by(MLModelHistory.model_name, desc(MLModelHistory.trained_at))
            
            result = await db.execute(stmt)
            models = result.scalars().all()
            
            model_list = []
            for model in models:
                model_list.append({
                    "model_name": model.model_name,
                    "version": model.model_version,
                    "type": model.model_type,
                    "training_data_size": model.training_data_size,
                    "accuracy": model.accuracy_score,
                    "cv_mean": model.cv_mean,
                    "is_production": model.is_production,
                    "trained_at": model.trained_at.isoformat() if model.trained_at else None
                })
            
            return model_list
            
        except Exception as e:
            logger.error("Failed to list models", error=str(e))
            return []
    
    async def deploy_model(self, model_name: str, version: str, db: AsyncSession) -> Dict[str, Any]:
        """Deploy a specific model version to production."""
        try:
            # Mark all models for this name as non-production
            stmt = select(MLModelHistory).where(
                MLModelHistory.model_name == model_name
            )
            result = await db.execute(stmt)
            models = result.scalars().all()
            
            for model in models:
                model.is_production = False
            
            # Mark the specified version as production
            stmt = select(MLModelHistory).where(
                and_(
                    MLModelHistory.model_name == model_name,
                    MLModelHistory.model_version == version
                )
            )
            result = await db.execute(stmt)
            target_model = result.scalar_one_or_none()
            
            if not target_model:
                return {"error": "Model version not found"}
            
            target_model.is_production = True
            target_model.deployed_at = datetime.utcnow()
            
            await db.commit()
            
            # Reload model into cache
            await self._load_active_model(db, model_name)
            
            logger.info(f"Model deployed to production", model_name=model_name, version=version)
            return {"status": "success", "deployed_at": target_model.deployed_at.isoformat()}
            
        except Exception as e:
            logger.error(f"Model deployment failed", model_name=model_name, error=str(e))
            return {"error": str(e)}
    
    # Private helper methods
    
    async def _get_recent_model(self, db: AsyncSession, model_name: str) -> Optional[MLModelHistory]:
        """Check for recent model training."""
        cutoff_date = datetime.utcnow() - timedelta(hours=6)  # 6 hours
        
        stmt = select(MLModelHistory).where(
            and_(
                MLModelHistory.model_name == model_name,
                MLModelHistory.trained_at > cutoff_date,
                MLModelHistory.is_active == True
            )
        ).order_by(desc(MLModelHistory.trained_at)).limit(1)
        
        result = await db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def _fetch_training_data(self, db: AsyncSession, model_name: str) -> pd.DataFrame:
        """Fetch training data for the specified model."""
        # Get test execution metrics from the last 30 days
        cutoff_date = datetime.utcnow() - timedelta(days=30)
        
        stmt = select(TestExecutionMetric).where(
            TestExecutionMetric.created_at > cutoff_date
        )
        
        result = await db.execute(stmt)
        metrics = result.scalars().all()
        
        if not metrics:
            return pd.DataFrame()
        
        # Convert to DataFrame
        data = []
        for metric in metrics:
            row = {
                "execution_id": metric.execution_id,
                "test_case_id": metric.test_case_id,
                "duration_ms": metric.duration_ms,
                "cpu_usage_percent": metric.cpu_usage_percent or 0,
                "memory_usage_mb": metric.memory_usage_mb or 0,
                "network_requests_count": metric.network_requests_count or 0,
                "test_complexity_score": metric.test_complexity_score or 0.5,
                "step_count": metric.step_count or 1,
                "assertion_count": metric.assertion_count or 1,
                "retry_count": metric.retry_count or 0,
                "browser_type": metric.browser_type or "chromium",
                "viewport_width": metric.viewport_width or 1920,
                "viewport_height": metric.viewport_height or 1080,
                "created_at": metric.created_at
            }
            data.append(row)
        
        df = pd.DataFrame(data)
        
        # Add derived features
        df["viewport_area"] = df["viewport_width"] * df["viewport_height"]
        df["browser_type_encoded"] = LabelEncoder().fit_transform(df["browser_type"])
        
        # Add historical features (simplified)
        df["historical_avg_duration"] = df.groupby("test_case_id")["duration_ms"].transform("mean")
        df["recent_failure_rate"] = 0.1  # Placeholder - would calculate from test results
        
        return df
    
    async def _prepare_training_data(
        self, 
        df: pd.DataFrame, 
        config: Dict[str, Any]
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Prepare training data based on model configuration."""
        if len(df) == 0:
            return np.array([]), np.array([])
        
        model_type = config["type"]
        features = config["features"]
        
        # Extract features
        X = df[features].fillna(0).values
        
        # Determine target based on model type
        if model_type in ["RandomForestClassifier", "LogisticRegression"]:
            # Classification: predict failure (duration > 95th percentile)
            threshold = df["duration_ms"].quantile(0.95)
            y = (df["duration_ms"] > threshold).astype(int).values
        elif model_type in ["RandomForestRegressor", "LinearRegression"]:
            # Regression: predict duration
            y = df["duration_ms"].values
        else:
            # Anomaly detection: use all features as input, no target needed
            y = np.ones(len(df))  # Dummy target
        
        return X, y
    
    def _create_model(self, model_type: str, params: Dict[str, Any]):
        """Create model instance based on type and parameters."""
        if model_type == "RandomForestClassifier":
            return RandomForestClassifier(**params)
        elif model_type == "RandomForestRegressor":
            return RandomForestRegressor(**params)
        elif model_type == "LogisticRegression":
            return LogisticRegression(**params)
        elif model_type == "LinearRegression":
            return LinearRegression(**params)
        elif model_type == "IsolationForest":
            return IsolationForest(**params)
        elif model_type == "KMeans":
            return KMeans(**params)
        else:
            raise ValueError(f"Unknown model type: {model_type}")
    
    async def _evaluate_model(
        self, 
        model, 
        X_test: np.ndarray, 
        y_test: np.ndarray,
        X_train: np.ndarray,
        y_train: np.ndarray,
        model_type: str
    ) -> Dict[str, float]:
        """Evaluate model performance."""
        metrics = {}
        
        y_pred = model.predict(X_test)
        
        if model_type in ["RandomForestClassifier", "LogisticRegression"]:
            # Classification metrics
            metrics["accuracy"] = accuracy_score(y_test, y_pred)
            metrics["precision"] = precision_score(y_test, y_pred, average="weighted", zero_division=0)
            metrics["recall"] = recall_score(y_test, y_pred, average="weighted", zero_division=0)
            metrics["f1"] = f1_score(y_test, y_pred, average="weighted", zero_division=0)
        
        elif model_type in ["RandomForestRegressor", "LinearRegression"]:
            # Regression metrics
            metrics["mse"] = mean_squared_error(y_test, y_pred)
            metrics["r2"] = r2_score(y_test, y_pred)
            metrics["rmse"] = np.sqrt(metrics["mse"])
        
        return metrics
    
    async def _load_active_model(self, db: AsyncSession, model_name: str):
        """Load the active production model for the given name."""
        try:
            stmt = select(MLModelHistory).where(
                and_(
                    MLModelHistory.model_name == model_name,
                    MLModelHistory.is_production == True
                )
            ).order_by(desc(MLModelHistory.deployed_at)).limit(1)
            
            result = await db.execute(stmt)
            model_record = result.scalar_one_or_none()
            
            if not model_record:
                # Fallback to latest active model
                stmt = select(MLModelHistory).where(
                    and_(
                        MLModelHistory.model_name == model_name,
                        MLModelHistory.is_active == True
                    )
                ).order_by(desc(MLModelHistory.trained_at)).limit(1)
                
                result = await db.execute(stmt)
                model_record = result.scalar_one_or_none()
            
            if not model_record or not Path(model_record.model_file_path).exists():
                return
            
            # Load model and scaler
            model = joblib.load(model_record.model_file_path)
            scaler = None
            
            if model_record.feature_scaler_path and Path(model_record.feature_scaler_path).exists():
                scaler = joblib.load(model_record.feature_scaler_path)
            
            # Cache the model
            self._active_models[model_name] = {
                "model": model,
                "version": model_record.model_version,
                "trained_at": model_record.trained_at,
                "features": model_record.training_features
            }
            
            if scaler:
                self._scalers[model_name] = scaler
            
            logger.info(f"Model loaded into cache", model_name=model_name, version=model_record.model_version)
            
        except Exception as e:
            logger.error(f"Failed to load model", model_name=model_name, error=str(e))
    
    def _prepare_feature_vector(self, features: Dict[str, Any], feature_names: List[str]) -> np.ndarray:
        """Prepare feature vector from input features dictionary."""
        vector = []
        
        for feature_name in feature_names:
            if feature_name in features:
                value = features[feature_name]
            elif feature_name == "viewport_area" and "viewport_width" in features and "viewport_height" in features:
                value = features["viewport_width"] * features["viewport_height"]
            elif feature_name == "browser_type_encoded" and "browser_type" in features:
                # Simple encoding for browser types
                browser_map = {"chromium": 0, "firefox": 1, "webkit": 2}
                value = browser_map.get(features["browser_type"], 0)
            else:
                # Use default values for missing features
                defaults = {
                    "test_complexity_score": 0.5,
                    "step_count": 1,
                    "assertion_count": 1,
                    "retry_count": 0,
                    "cpu_usage_percent": 50.0,
                    "memory_usage_mb": 100.0,
                    "network_requests_count": 5,
                    "viewport_area": 1920 * 1080,
                    "browser_type_encoded": 0,
                    "historical_avg_duration": 5000,
                    "recent_failure_rate": 0.1
                }
                value = defaults.get(feature_name, 0)
            
            vector.append(float(value))
        
        return np.array(vector)


# Global ML service instance
ml_service = MLModelManager()