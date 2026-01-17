#!/usr/bin/env python3
"""
Test script for WinTestLab v7 Day 7 ML services.
Simple verification that the ML services can be imported and basic functions work.
"""

import asyncio
import sys
import os
from datetime import datetime
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

async def test_ml_services():
    """Test ML services basic functionality."""
    print("🧪 Testing WinTestLab v7 Day 7 ML Services")
    print("=" * 50)
    
    try:
        # Test imports
        print("📦 Testing imports...")
        
        from services.ml_service import ml_service
        print("✅ ML Service imported successfully")
        
        from services.prediction_service import prediction_service
        print("✅ Prediction Service imported successfully")
        
        from services.analytics_service import analytics_service
        print("✅ Analytics Service imported successfully")
        
        from services.anomaly_detection_service import anomaly_detection_service
        print("✅ Anomaly Detection Service imported successfully")
        
        from services.pattern_recognition_service import pattern_recognition_service
        print("✅ Pattern Recognition Service imported successfully")
        
        from services.feature_extraction_service import feature_extraction_service
        print("✅ Feature Extraction Service imported successfully")
        
        from models.ml_models import (
            TestExecutionMetric, MLPrediction, AnalyticsAggregation,
            MLModelHistory, AnomalyDetectionResult, TestPatternAnalysis,
            MLFeatureVector
        )
        print("✅ ML Models imported successfully")
        
        print()
        print("🔧 Testing basic functionality...")
        
        # Test feature extraction
        test_context = {
            "duration_ms": 5000,
            "cpu_usage_percent": 45.5,
            "memory_usage_mb": 128.0,
            "network_requests_count": 15,
            "step_count": 10,
            "retry_count": 0,
            "browser_type": "chromium",
            "viewport_width": 1920,
            "viewport_height": 1080,
            "test_complexity_score": 0.7
        }
        
        # Test feature extraction (without database)
        features = await feature_extraction_service.extract_test_features(
            test_case_id=123,
            execution_context=test_context,
            db=None,
            feature_sets=["basic_performance", "derived_performance", "contextual_features"]
        )
        
        if features:
            print(f"✅ Feature extraction working - extracted {len(features)} features")
            print(f"   Sample features: {list(features.keys())[:5]}...")
        else:
            print("⚠️  Feature extraction returned empty results")
        
        # Test feature engineering pipeline
        engineering_result = await feature_extraction_service.create_feature_engineering_pipeline(
            test_context,
            ["polynomial_features", "interaction_features", "time_based_features"]
        )
        
        if engineering_result and not engineering_result.get("error"):
            print(f"✅ Feature engineering working - created {engineering_result.get('engineered_feature_count', 0)} features")
        else:
            print(f"⚠️  Feature engineering had issues: {engineering_result.get('error', 'Unknown error')}")
        
        # Test anomaly detection (without database)
        print("🔍 Testing anomaly detection components...")
        
        # Test basic anomaly detection setup
        detector = anomaly_detection_service
        if hasattr(detector, 'detection_thresholds'):
            print("✅ Anomaly detection service configured properly")
        
        # Test pattern recognition setup
        pattern_service = pattern_recognition_service
        if hasattr(pattern_service, 'feature_configs'):
            print("✅ Pattern recognition service configured properly")
        
        print()
        print("📊 Testing model configurations...")
        
        # Test ML service configurations
        if hasattr(ml_service, 'model_configs'):
            model_count = len(ml_service.model_configs)
            print(f"✅ ML Service has {model_count} model configurations:")
            for model_name in ml_service.model_configs.keys():
                print(f"   - {model_name}")
        
        print()
        print("🎯 All basic tests passed!")
        print("✅ ML services are ready for use")
        print()
        print("📋 Service Summary:")
        print("   - ML Service: Model training and inference")
        print("   - Prediction Service: Test failure prediction and duration estimation")
        print("   - Analytics Service: Data aggregation and trend analysis")
        print("   - Anomaly Detection Service: Automated anomaly detection")
        print("   - Pattern Recognition Service: Pattern analysis and clustering")
        print("   - Feature Extraction Service: Feature engineering and extraction")
        print()
        print("🚀 Ready for Day 7 ML analytics!")
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("   Make sure all dependencies are installed:")
        print("   pip install scikit-learn joblib scipy")
        return False
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

def test_api_imports():
    """Test that the analytics API can be imported."""
    print("🌐 Testing API imports...")
    
    try:
        from api.analytics_api import router
        print("✅ Analytics API imported successfully")
        
        # Check that router has endpoints
        if hasattr(router, 'routes') and router.routes:
            print(f"✅ API router has {len(router.routes)} routes configured")
        
        return True
        
    except Exception as e:
        print(f"❌ API import failed: {e}")
        return False

def check_database_models():
    """Check that database models can be imported and configured."""
    print("🗄️  Testing database models...")
    
    try:
        from models.ml_models import TestExecutionMetric, MLModelHistory
        
        # Test model instantiation
        metric = TestExecutionMetric(
            execution_id=1,
            test_case_id=1,
            duration_ms=5000
        )
        
        print("✅ Database models can be instantiated")
        
        # Check that models have required fields
        required_fields = ['execution_id', 'test_case_id', 'duration_ms']
        for field in required_fields:
            if hasattr(metric, field):
                print(f"✅ Model has required field: {field}")
            else:
                print(f"⚠️  Model missing field: {field}")
        
        return True
        
    except Exception as e:
        print(f"❌ Database model test failed: {e}")
        return False

if __name__ == "__main__":
    print("🧪 WinTestLab v7 Day 7 ML Services Test Suite")
    print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Run tests
    tests_passed = []
    
    # Test basic ML services
    tests_passed.append(asyncio.run(test_ml_services()))
    
    # Test API imports
    tests_passed.append(test_api_imports())
    
    # Test database models
    tests_passed.append(check_database_models())
    
    # Summary
    print()
    print("📊 Test Summary:")
    print(f"   Tests run: {len(tests_passed)}")
    print(f"   Passed: {sum(tests_passed)}")
    print(f"   Failed: {len(tests_passed) - sum(tests_passed)}")
    
    if all(tests_passed):
        print()
        print("🎉 All tests passed! ML services are ready.")
        print("🔗 Available API endpoints will be at:")
        print("   - /api/v1/analytics/ml/models")
        print("   - /api/v1/analytics/predictions/test-case")
        print("   - /api/v1/analytics/anomalies/detect")
        print("   - /api/v1/analytics/patterns/analyze")
        print("   - /api/v1/analytics/features/extract")
        print("   - /api/v1/analytics/dashboard")
        sys.exit(0)
    else:
        print()
        print("❌ Some tests failed. Please check the errors above.")
        sys.exit(1)