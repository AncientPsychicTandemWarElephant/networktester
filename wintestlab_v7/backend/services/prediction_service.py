"""
Prediction Service for WinTestLab v7 Day 7.
Handles test failure prediction, execution time estimation, and success probability.
"""

import asyncio
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import structlog

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func, desc
from sqlalchemy.orm import selectinload

from core.database import get_db_session
from models.ml_models import MLPrediction, TestExecutionMetric, MLFeatureVector
from services.ml_service import ml_service
from services.feature_extraction_service import feature_extraction_service

logger = structlog.get_logger()


class PredictionService:
    """Service for generating and managing ML predictions for test execution."""
    
    def __init__(self):
        self.prediction_cache = {}
        self.cache_ttl = 300  # 5 minutes cache TTL
    
    async def predict_test_failure_risk(
        self,
        test_case_id: int,
        execution_context: Dict[str, Any],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Predict the risk of test failure for a specific test case."""
        try:
            logger.info(f"Predicting failure risk for test case {test_case_id}")
            
            # Extract features for this test case
            features = await feature_extraction_service.extract_test_features(
                test_case_id, execution_context, db
            )
            
            if not features:
                return {
                    "error": "Failed to extract features",
                    "prediction": None,
                    "confidence": 0.0
                }
            
            # Use ML service to make prediction
            prediction_result = await ml_service.predict(
                "test_failure_predictor",
                features,
                db
            )
            
            if "error" in prediction_result:
                return {
                    "error": prediction_result["error"],
                    "prediction": None,
                    "confidence": 0.0
                }
            
            # Interpret prediction (0 = success, 1 = failure)
            failure_risk = prediction_result["prediction"]
            confidence = prediction_result.get("confidence", 0.0)
            
            # Calculate success probability
            success_probability = 1.0 - failure_risk if isinstance(failure_risk, float) else (1.0 if failure_risk == 0 else 0.0)
            
            # Store prediction in database
            ml_prediction = MLPrediction(
                test_case_id=test_case_id,
                model_name="test_failure_predictor",
                model_version=prediction_result["model_version"],
                prediction_type="failure_risk",
                predicted_value=float(failure_risk),
                confidence_score=confidence,
                predicted_success_probability=success_probability,
                input_features=features,
                predicted_at=datetime.utcnow()
            )
            
            db.add(ml_prediction)
            await db.commit()
            
            result = {
                "test_case_id": test_case_id,
                "failure_risk": float(failure_risk),
                "success_probability": success_probability,
                "confidence": confidence,
                "prediction_id": ml_prediction.id,
                "model_version": prediction_result["model_version"],
                "predicted_at": ml_prediction.predicted_at.isoformat(),
                "risk_level": self._categorize_risk(failure_risk),
                "features_used": list(features.keys())
            }
            
            logger.info(
                f"Failure risk prediction completed",
                test_case_id=test_case_id,
                failure_risk=failure_risk,
                confidence=confidence
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Failure risk prediction failed", test_case_id=test_case_id, error=str(e))
            return {
                "error": str(e),
                "test_case_id": test_case_id,
                "prediction": None,
                "confidence": 0.0
            }
    
    async def estimate_execution_time(
        self,
        test_case_id: int,
        execution_context: Dict[str, Any],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Estimate execution time for a specific test case."""
        try:
            logger.info(f"Estimating execution time for test case {test_case_id}")
            
            # Extract features for this test case
            features = await feature_extraction_service.extract_test_features(
                test_case_id, execution_context, db
            )
            
            if not features:
                return {
                    "error": "Failed to extract features",
                    "estimated_duration_ms": None,
                    "confidence": 0.0
                }
            
            # Use ML service to make prediction
            prediction_result = await ml_service.predict(
                "duration_estimator",
                features,
                db
            )
            
            if "error" in prediction_result:
                return {
                    "error": prediction_result["error"],
                    "estimated_duration_ms": None,
                    "confidence": 0.0
                }
            
            estimated_duration = prediction_result["prediction"]
            confidence = prediction_result.get("confidence", 0.0)
            
            # Ensure reasonable bounds (1 second to 10 minutes)
            estimated_duration = max(1000, min(600000, float(estimated_duration)))
            
            # Store prediction in database
            ml_prediction = MLPrediction(
                test_case_id=test_case_id,
                model_name="duration_estimator",
                model_version=prediction_result["model_version"],
                prediction_type="duration_estimate",
                predicted_value=estimated_duration,
                predicted_duration_ms=int(estimated_duration),
                confidence_score=confidence,
                input_features=features,
                predicted_at=datetime.utcnow()
            )
            
            db.add(ml_prediction)
            await db.commit()
            
            result = {
                "test_case_id": test_case_id,
                "estimated_duration_ms": int(estimated_duration),
                "estimated_duration_seconds": round(estimated_duration / 1000, 2),
                "confidence": confidence,
                "prediction_id": ml_prediction.id,
                "model_version": prediction_result["model_version"],
                "predicted_at": ml_prediction.predicted_at.isoformat(),
                "duration_category": self._categorize_duration(estimated_duration),
                "features_used": list(features.keys())
            }
            
            logger.info(
                f"Duration estimation completed",
                test_case_id=test_case_id,
                estimated_duration_ms=estimated_duration,
                confidence=confidence
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Duration estimation failed", test_case_id=test_case_id, error=str(e))
            return {
                "error": str(e),
                "test_case_id": test_case_id,
                "estimated_duration_ms": None,
                "confidence": 0.0
            }
    
    async def batch_predict_test_plan(
        self,
        test_plan_id: int,
        execution_context: Dict[str, Any],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Generate predictions for all test cases in a test plan."""
        try:
            logger.info(f"Generating batch predictions for test plan {test_plan_id}")
            
            # Get all test cases for the plan
            # Note: This would need to be adjusted based on your actual test case model
            # For now, assuming we have access to test cases
            
            predictions = {
                "test_plan_id": test_plan_id,
                "predictions": [],
                "summary": {
                    "total_tests": 0,
                    "high_risk_tests": 0,
                    "estimated_total_duration_ms": 0,
                    "average_success_probability": 0.0
                },
                "generated_at": datetime.utcnow().isoformat()
            }
            
            # This would be replaced with actual test case query
            # For demonstration, showing the structure
            test_case_ids = []  # Would fetch from test_cases table
            
            success_probabilities = []
            
            for test_case_id in test_case_ids:
                # Predict failure risk
                failure_prediction = await self.predict_test_failure_risk(
                    test_case_id, execution_context, db
                )
                
                # Predict execution time
                duration_prediction = await self.estimate_execution_time(
                    test_case_id, execution_context, db
                )
                
                test_prediction = {
                    "test_case_id": test_case_id,
                    "failure_risk": failure_prediction.get("failure_risk", 0.0),
                    "success_probability": failure_prediction.get("success_probability", 1.0),
                    "estimated_duration_ms": duration_prediction.get("estimated_duration_ms", 5000),
                    "risk_level": failure_prediction.get("risk_level", "low"),
                    "confidence": {
                        "failure_risk": failure_prediction.get("confidence", 0.0),
                        "duration": duration_prediction.get("confidence", 0.0)
                    }
                }
                
                predictions["predictions"].append(test_prediction)
                
                # Update summary
                predictions["summary"]["total_tests"] += 1
                predictions["summary"]["estimated_total_duration_ms"] += test_prediction["estimated_duration_ms"]
                
                if test_prediction["risk_level"] in ["high", "very_high"]:
                    predictions["summary"]["high_risk_tests"] += 1
                
                success_probabilities.append(test_prediction["success_probability"])
            
            # Calculate average success probability
            if success_probabilities:
                predictions["summary"]["average_success_probability"] = np.mean(success_probabilities)
            
            logger.info(
                f"Batch predictions completed",
                test_plan_id=test_plan_id,
                total_tests=predictions["summary"]["total_tests"],
                high_risk_tests=predictions["summary"]["high_risk_tests"]
            )
            
            return predictions
            
        except Exception as e:
            logger.error(f"Batch prediction failed", test_plan_id=test_plan_id, error=str(e))
            return {
                "error": str(e),
                "test_plan_id": test_plan_id,
                "predictions": []
            }
    
    async def validate_predictions(
        self,
        execution_id: int,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Validate predictions against actual test execution results."""
        try:
            logger.info(f"Validating predictions for execution {execution_id}")
            
            # Get predictions for this execution
            stmt = select(MLPrediction).where(
                MLPrediction.execution_id == execution_id
            )
            result = await db.execute(stmt)
            predictions = result.scalars().all()
            
            if not predictions:
                return {
                    "message": "No predictions found for this execution",
                    "execution_id": execution_id,
                    "validated_predictions": []
                }
            
            validation_results = {
                "execution_id": execution_id,
                "validated_predictions": [],
                "summary": {
                    "total_predictions": len(predictions),
                    "validated_count": 0,
                    "accuracy_scores": {},
                    "average_accuracy": 0.0
                },
                "validated_at": datetime.utcnow().isoformat()
            }
            
            accuracy_scores = []
            
            for prediction in predictions:
                # Get actual test result
                # This would need to be implemented based on your test results model
                actual_result = await self._get_actual_test_result(
                    execution_id, prediction.test_case_id, db
                )
                
                if actual_result:
                    # Calculate accuracy based on prediction type
                    accuracy = self._calculate_prediction_accuracy(
                        prediction, actual_result
                    )
                    
                    # Update prediction with validation data
                    prediction.actual_value = actual_result.get("actual_value")
                    prediction.actual_duration_ms = actual_result.get("duration_ms")
                    prediction.actual_success = actual_result.get("success", False)
                    prediction.prediction_accuracy = accuracy
                    prediction.validated_at = datetime.utcnow()
                    
                    validation_results["validated_predictions"].append({
                        "prediction_id": prediction.id,
                        "test_case_id": prediction.test_case_id,
                        "prediction_type": prediction.prediction_type,
                        "predicted_value": prediction.predicted_value,
                        "actual_value": prediction.actual_value,
                        "accuracy": accuracy,
                        "model_name": prediction.model_name
                    })
                    
                    accuracy_scores.append(accuracy)
                    validation_results["summary"]["validated_count"] += 1
            
            # Calculate summary statistics
            if accuracy_scores:
                validation_results["summary"]["average_accuracy"] = np.mean(accuracy_scores)
                validation_results["summary"]["accuracy_scores"] = {
                    "mean": float(np.mean(accuracy_scores)),
                    "std": float(np.std(accuracy_scores)),
                    "min": float(np.min(accuracy_scores)),
                    "max": float(np.max(accuracy_scores))
                }
            
            await db.commit()
            
            logger.info(
                f"Prediction validation completed",
                execution_id=execution_id,
                validated_count=validation_results["summary"]["validated_count"],
                average_accuracy=validation_results["summary"]["average_accuracy"]
            )
            
            return validation_results
            
        except Exception as e:
            logger.error(f"Prediction validation failed", execution_id=execution_id, error=str(e))
            return {
                "error": str(e),
                "execution_id": execution_id,
                "validated_predictions": []
            }
    
    async def get_prediction_history(
        self,
        test_case_id: Optional[int] = None,
        model_name: Optional[str] = None,
        days_back: int = 30,
        db: Optional[AsyncSession] = None
    ) -> List[Dict[str, Any]]:
        """Get historical predictions with optional filtering."""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_back)
            
            stmt = select(MLPrediction).where(
                MLPrediction.predicted_at > cutoff_date
            )
            
            if test_case_id:
                stmt = stmt.where(MLPrediction.test_case_id == test_case_id)
            
            if model_name:
                stmt = stmt.where(MLPrediction.model_name == model_name)
            
            stmt = stmt.order_by(desc(MLPrediction.predicted_at))
            
            result = await db.execute(stmt)
            predictions = result.scalars().all()
            
            history = []
            for prediction in predictions:
                history.append({
                    "prediction_id": prediction.id,
                    "test_case_id": prediction.test_case_id,
                    "execution_id": prediction.execution_id,
                    "model_name": prediction.model_name,
                    "model_version": prediction.model_version,
                    "prediction_type": prediction.prediction_type,
                    "predicted_value": prediction.predicted_value,
                    "confidence_score": prediction.confidence_score,
                    "predicted_duration_ms": prediction.predicted_duration_ms,
                    "predicted_success_probability": prediction.predicted_success_probability,
                    "actual_value": prediction.actual_value,
                    "prediction_accuracy": prediction.prediction_accuracy,
                    "predicted_at": prediction.predicted_at.isoformat(),
                    "validated_at": prediction.validated_at.isoformat() if prediction.validated_at else None
                })
            
            return history
            
        except Exception as e:
            logger.error("Failed to get prediction history", error=str(e))
            return []
    
    async def get_model_performance_metrics(
        self,
        model_name: str,
        days_back: int = 30,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """Get performance metrics for a specific model."""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_back)
            
            stmt = select(MLPrediction).where(
                and_(
                    MLPrediction.model_name == model_name,
                    MLPrediction.predicted_at > cutoff_date,
                    MLPrediction.prediction_accuracy.isnot(None)
                )
            )
            
            result = await db.execute(stmt)
            predictions = result.scalars().all()
            
            if not predictions:
                return {
                    "model_name": model_name,
                    "error": "No validated predictions found"
                }
            
            accuracies = [p.prediction_accuracy for p in predictions if p.prediction_accuracy is not None]
            
            metrics = {
                "model_name": model_name,
                "evaluation_period_days": days_back,
                "total_predictions": len(predictions),
                "validated_predictions": len(accuracies),
                "performance": {
                    "average_accuracy": float(np.mean(accuracies)) if accuracies else 0.0,
                    "accuracy_std": float(np.std(accuracies)) if accuracies else 0.0,
                    "min_accuracy": float(np.min(accuracies)) if accuracies else 0.0,
                    "max_accuracy": float(np.max(accuracies)) if accuracies else 0.0,
                    "median_accuracy": float(np.median(accuracies)) if accuracies else 0.0
                },
                "prediction_distribution": self._analyze_prediction_distribution(predictions),
                "evaluated_at": datetime.utcnow().isoformat()
            }
            
            return metrics
            
        except Exception as e:
            logger.error(f"Failed to get model performance metrics", model_name=model_name, error=str(e))
            return {"error": str(e), "model_name": model_name}
    
    # Private helper methods
    
    def _categorize_risk(self, risk_score: float) -> str:
        """Categorize risk score into levels."""
        if isinstance(risk_score, (int, bool)) or risk_score < 0.2:
            return "low"
        elif risk_score < 0.4:
            return "medium"
        elif risk_score < 0.7:
            return "high"
        else:
            return "very_high"
    
    def _categorize_duration(self, duration_ms: float) -> str:
        """Categorize duration into speed categories."""
        if duration_ms < 2000:  # < 2 seconds
            return "fast"
        elif duration_ms < 10000:  # < 10 seconds
            return "medium"
        elif duration_ms < 30000:  # < 30 seconds
            return "slow"
        else:
            return "very_slow"
    
    async def _get_actual_test_result(
        self, 
        execution_id: int, 
        test_case_id: int, 
        db: AsyncSession
    ) -> Optional[Dict[str, Any]]:
        """Get actual test result for validation."""
        # This would need to be implemented based on your test results model
        # For now, returning a placeholder structure
        
        # Example implementation:
        # stmt = select(TestResult).where(
        #     and_(
        #         TestResult.execution_id == execution_id,
        #         TestResult.test_case_id == test_case_id
        #     )
        # )
        # result = await db.execute(stmt)
        # test_result = result.scalar_one_or_none()
        # 
        # if test_result:
        #     return {
        #         "actual_value": 1 if test_result.status == "failed" else 0,
        #         "duration_ms": test_result.duration_ms,
        #         "success": test_result.status == "passed"
        #     }
        
        return None
    
    def _calculate_prediction_accuracy(
        self, 
        prediction: MLPrediction, 
        actual_result: Dict[str, Any]
    ) -> float:
        """Calculate accuracy score for a prediction."""
        if prediction.prediction_type == "failure_risk":
            # Binary classification accuracy
            predicted_failure = prediction.predicted_value > 0.5
            actual_failure = actual_result["actual_value"] == 1
            return 1.0 if predicted_failure == actual_failure else 0.0
        
        elif prediction.prediction_type == "duration_estimate":
            # Regression accuracy (percentage error)
            predicted = prediction.predicted_duration_ms or prediction.predicted_value
            actual = actual_result["duration_ms"]
            
            if actual > 0:
                error_percentage = abs(predicted - actual) / actual
                accuracy = max(0.0, 1.0 - error_percentage)  # 1.0 = perfect, 0.0 = very wrong
                return min(1.0, accuracy)  # Cap at 1.0
            
        return 0.0
    
    def _analyze_prediction_distribution(self, predictions: List[MLPrediction]) -> Dict[str, Any]:
        """Analyze the distribution of predictions."""
        if not predictions:
            return {}
        
        prediction_types = {}
        for prediction in predictions:
            pred_type = prediction.prediction_type
            if pred_type not in prediction_types:
                prediction_types[pred_type] = []
            prediction_types[pred_type].append(prediction.predicted_value)
        
        distribution = {}
        for pred_type, values in prediction_types.items():
            if values:
                distribution[pred_type] = {
                    "count": len(values),
                    "mean": float(np.mean(values)),
                    "std": float(np.std(values)),
                    "min": float(np.min(values)),
                    "max": float(np.max(values))
                }
        
        return distribution


# Global prediction service instance
prediction_service = PredictionService()