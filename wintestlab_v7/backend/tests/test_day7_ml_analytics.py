"""
Unit tests for Day 7: Advanced Test Analytics & Machine Learning
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import json

import sys
sys.path.insert(0, '/home/nicktrevean/wintestlab_v7/backend')


class TestMLAnalyticsService(unittest.TestCase):
    """Test ML Analytics Service functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.test_data = pd.DataFrame({
            'test_id': ['test_1', 'test_2', 'test_3'],
            'execution_time': [10.5, 15.2, 8.3],
            'status': ['passed', 'failed', 'passed'],
            'complexity': [5, 8, 3],
            'flakiness_score': [0.1, 0.8, 0.2]
        })
        
        self.historical_data = pd.DataFrame({
            'date': pd.date_range(start='2024-01-01', periods=30),
            'pass_rate': np.random.uniform(0.8, 1.0, 30),
            'avg_duration': np.random.uniform(5, 20, 30)
        })
    
    @patch('services.ml_analytics_service.load_test_data')
    def test_train_failure_prediction_model(self, mock_load):
        """Test training failure prediction model"""
        from services.ml_analytics_service import ml_analytics_service
        
        # Mock data loading
        mock_load.return_value = self.test_data
        
        # Train model
        model = ml_analytics_service.train_failure_prediction_model()
        
        # Assertions
        self.assertIsNotNone(model)
        self.assertTrue(hasattr(model, 'predict'))
        mock_load.assert_called()
    
    @patch('services.ml_analytics_service.RandomForestClassifier')
    def test_predict_test_failure(self, mock_rf):
        """Test predicting test failure"""
        from services.ml_analytics_service import ml_analytics_service
        
        # Mock model
        mock_model = MagicMock()
        mock_model.predict_proba.return_value = [[0.3, 0.7]]
        mock_rf.return_value = mock_model
        
        # Test prediction
        features = {
            'complexity': 8,
            'previous_failures': 3,
            'code_changes': 15,
            'execution_time': 12.5
        }
        
        prediction = ml_analytics_service.predict_failure_risk(features)
        
        # Assertions
        self.assertIsNotNone(prediction)
        self.assertIn('risk_score', prediction)
        self.assertIn('risk_level', prediction)
        self.assertTrue(0 <= prediction['risk_score'] <= 1)
    
    @patch('services.ml_analytics_service.IsolationForest')
    def test_anomaly_detection(self, mock_if):
        """Test anomaly detection in test results"""
        from services.ml_analytics_service import ml_analytics_service
        
        # Mock Isolation Forest
        mock_model = MagicMock()
        mock_model.predict.return_value = [1, -1, 1]  # -1 indicates anomaly
        mock_if.return_value = mock_model
        
        # Test anomaly detection
        test_results = self.test_data
        anomalies = ml_analytics_service.detect_anomalies(test_results)
        
        # Assertions
        self.assertIsNotNone(anomalies)
        self.assertEqual(len(anomalies), 1)  # One anomaly detected
        mock_model.fit.assert_called()
        mock_model.predict.assert_called()
    
    @patch('services.ml_analytics_service.KMeans')
    def test_test_clustering(self, mock_kmeans):
        """Test clustering similar tests"""
        from services.ml_analytics_service import ml_analytics_service
        
        # Mock KMeans
        mock_model = MagicMock()
        mock_model.labels_ = [0, 1, 0]
        mock_kmeans.return_value = mock_model
        
        # Test clustering
        clusters = ml_analytics_service.cluster_similar_tests(self.test_data)
        
        # Assertions
        self.assertIsNotNone(clusters)
        self.assertEqual(len(clusters), 3)
        mock_model.fit.assert_called()
    
    def test_calculate_test_metrics(self):
        """Test calculating test metrics"""
        from services.ml_analytics_service import calculate_test_metrics
        
        # Calculate metrics
        metrics = calculate_test_metrics(self.test_data)
        
        # Assertions
        self.assertIn('pass_rate', metrics)
        self.assertIn('avg_execution_time', metrics)
        self.assertIn('flakiness_index', metrics)
        self.assertEqual(metrics['pass_rate'], 2/3)  # 2 passed out of 3
        self.assertAlmostEqual(metrics['avg_execution_time'], 11.33, places=1)


class TestPredictiveAnalytics(unittest.TestCase):
    """Test Predictive Analytics functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.time_series_data = pd.DataFrame({
            'date': pd.date_range(start='2024-01-01', periods=90),
            'test_count': np.random.randint(50, 200, 90),
            'failure_rate': np.random.uniform(0.05, 0.25, 90)
        })
    
    @patch('services.predictive_analytics_service.Prophet')
    def test_forecast_test_trends(self, mock_prophet):
        """Test forecasting test trends"""
        from services.predictive_analytics_service import predictive_analytics_service
        
        # Mock Prophet model
        mock_model = MagicMock()
        mock_forecast = pd.DataFrame({
            'ds': pd.date_range(start='2024-04-01', periods=7),
            'yhat': [175, 180, 170, 185, 190, 195, 200],
            'yhat_lower': [160, 165, 155, 170, 175, 180, 185],
            'yhat_upper': [190, 195, 185, 200, 205, 210, 215]
        })
        mock_model.predict.return_value = mock_forecast
        mock_prophet.return_value = mock_model
        
        # Test forecasting
        forecast = predictive_analytics_service.forecast_test_volume(
            self.time_series_data,
            days_ahead=7
        )
        
        # Assertions
        self.assertIsNotNone(forecast)
        self.assertEqual(len(forecast), 7)
        mock_model.fit.assert_called()
        mock_model.predict.assert_called()
    
    def test_calculate_risk_score(self):
        """Test calculating risk score"""
        from services.predictive_analytics_service import calculate_risk_score
        
        # Test parameters
        factors = {
            'code_churn': 0.3,
            'test_coverage': 0.75,
            'recent_failures': 5,
            'complexity_score': 8.5,
            'developer_experience': 0.6
        }
        
        # Calculate risk
        risk_score = calculate_risk_score(factors)
        
        # Assertions
        self.assertIsNotNone(risk_score)
        self.assertTrue(0 <= risk_score <= 1)
        self.assertIsInstance(risk_score, float)
    
    @patch('services.predictive_analytics_service.load_historical_data')
    def test_identify_patterns(self, mock_load):
        """Test identifying patterns in test data"""
        from services.predictive_analytics_service import identify_patterns
        
        # Mock data
        mock_load.return_value = self.time_series_data
        
        # Identify patterns
        patterns = identify_patterns()
        
        # Assertions
        self.assertIsNotNone(patterns)
        self.assertIn('weekly_pattern', patterns)
        self.assertIn('trend', patterns)
        self.assertIn('seasonality', patterns)
        mock_load.assert_called()


class TestMLModels(unittest.TestCase):
    """Test ML Model Management"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.model_config = {
            'model_type': 'random_forest',
            'version': '1.0.0',
            'parameters': {
                'n_estimators': 100,
                'max_depth': 10,
                'min_samples_split': 2
            }
        }
    
    @patch('services.ml_model_service.save_model')
    @patch('services.ml_model_service.train_model')
    def test_model_training_pipeline(self, mock_train, mock_save):
        """Test complete model training pipeline"""
        from services.ml_model_service import ml_model_service
        
        # Mock operations
        mock_model = MagicMock()
        mock_train.return_value = mock_model
        mock_save.return_value = True
        
        # Run pipeline
        result = ml_model_service.train_and_save_model(
            model_type='random_forest',
            training_data=self.test_data
        )
        
        # Assertions
        self.assertTrue(result)
        mock_train.assert_called()
        mock_save.assert_called()
    
    @patch('services.ml_model_service.load_model')
    def test_model_loading(self, mock_load):
        """Test loading saved model"""
        from services.ml_model_service import ml_model_service
        
        # Mock model loading
        mock_model = MagicMock()
        mock_load.return_value = mock_model
        
        # Load model
        model = ml_model_service.get_model('failure_prediction', version='1.0.0')
        
        # Assertions
        self.assertIsNotNone(model)
        mock_load.assert_called_with('failure_prediction', '1.0.0')
    
    def test_model_versioning(self):
        """Test model versioning system"""
        from services.ml_model_service import ModelVersion
        
        # Create versions
        v1 = ModelVersion('1.0.0')
        v2 = ModelVersion('1.1.0')
        v3 = ModelVersion('2.0.0')
        
        # Test comparisons
        self.assertTrue(v2 > v1)
        self.assertTrue(v3 > v2)
        self.assertFalse(v1 > v2)
    
    @patch('services.ml_model_service.evaluate_model')
    def test_model_evaluation(self, mock_eval):
        """Test model evaluation"""
        from services.ml_model_service import ml_model_service
        
        # Mock evaluation results
        mock_eval.return_value = {
            'accuracy': 0.92,
            'precision': 0.89,
            'recall': 0.94,
            'f1_score': 0.91
        }
        
        # Evaluate model
        metrics = ml_model_service.evaluate_model(
            model_name='failure_prediction',
            test_data=self.test_data
        )
        
        # Assertions
        self.assertIsNotNone(metrics)
        self.assertIn('accuracy', metrics)
        self.assertTrue(metrics['accuracy'] > 0.9)
        mock_eval.assert_called()


class TestAnalyticsAPI(unittest.TestCase):
    """Test Analytics API endpoints"""
    
    def setUp(self):
        """Set up test client"""
        from main import app
        self.client = app.test_client()
        self.client.testing = True
    
    @patch('api.analytics_api.ml_analytics_service')
    def test_get_predictions_endpoint(self, mock_service):
        """Test GET /api/analytics/predictions"""
        mock_service.get_failure_predictions.return_value = [
            {'test_id': 'test_1', 'risk_score': 0.75, 'risk_level': 'high'},
            {'test_id': 'test_2', 'risk_score': 0.25, 'risk_level': 'low'}
        ]
        
        response = self.client.get('/api/analytics/predictions')
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]['risk_level'], 'high')
    
    @patch('api.analytics_api.ml_analytics_service')
    def test_get_anomalies_endpoint(self, mock_service):
        """Test GET /api/analytics/anomalies"""
        mock_service.get_recent_anomalies.return_value = [
            {
                'test_id': 'test_3',
                'anomaly_type': 'execution_time',
                'severity': 'medium',
                'detected_at': datetime.now().isoformat()
            }
        ]
        
        response = self.client.get('/api/analytics/anomalies')
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['anomaly_type'], 'execution_time')
    
    @patch('api.analytics_api.predictive_analytics_service')
    def test_get_forecast_endpoint(self, mock_service):
        """Test GET /api/analytics/forecast"""
        mock_service.get_test_volume_forecast.return_value = {
            'forecast': [150, 160, 155, 170, 165],
            'confidence_lower': [140, 150, 145, 160, 155],
            'confidence_upper': [160, 170, 165, 180, 175]
        }
        
        response = self.client.get('/api/analytics/forecast?days=5')
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('forecast', data)
        self.assertEqual(len(data['forecast']), 5)
    
    @patch('api.analytics_api.ml_analytics_service')
    def test_train_model_endpoint(self, mock_service):
        """Test POST /api/analytics/train"""
        mock_service.train_model.return_value = {
            'model_id': 'model_123',
            'version': '1.0.0',
            'metrics': {'accuracy': 0.92}
        }
        
        response = self.client.post('/api/analytics/train',
            json={'model_type': 'failure_prediction'}
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['model_id'], 'model_123')
        self.assertEqual(data['metrics']['accuracy'], 0.92)


class TestAnalyticsIntegration(unittest.TestCase):
    """Test Analytics Integration with other services"""
    
    @patch('services.test_execution_service.get_recent_results')
    @patch('services.ml_analytics_service.analyze_results')
    def test_auto_analysis_on_test_completion(self, mock_analyze, mock_results):
        """Test automatic analysis when tests complete"""
        from services.analytics_integration import auto_analyze_test_results
        
        # Mock test results
        mock_results.return_value = [
            {'test_id': 'test_1', 'status': 'passed', 'duration': 10},
            {'test_id': 'test_2', 'status': 'failed', 'duration': 15}
        ]
        
        # Mock analysis
        mock_analyze.return_value = {
            'insights': ['High failure rate detected'],
            'recommendations': ['Review test_2 implementation']
        }
        
        # Run auto analysis
        result = auto_analyze_test_results()
        
        # Assertions
        self.assertIsNotNone(result)
        self.assertIn('insights', result)
        mock_results.assert_called()
        mock_analyze.assert_called()
    
    @patch('services.notification_service.send_alert')
    @patch('services.ml_analytics_service.detect_anomalies')
    def test_anomaly_alerting(self, mock_detect, mock_alert):
        """Test alerting on anomaly detection"""
        from services.analytics_integration import monitor_for_anomalies
        
        # Mock anomaly detection
        mock_detect.return_value = [
            {'test_id': 'test_1', 'anomaly_type': 'performance', 'severity': 'high'}
        ]
        
        # Mock alert
        mock_alert.return_value = True
        
        # Monitor for anomalies
        result = monitor_for_anomalies()
        
        # Assertions
        self.assertTrue(result)
        mock_detect.assert_called()
        mock_alert.assert_called()


if __name__ == '__main__':
    unittest.main()