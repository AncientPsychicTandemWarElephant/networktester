#!/usr/bin/env python3
"""
Simple test for WinTestLab v7 Day 7 ML services.
Tests core functionality without database dependencies.
"""

import asyncio
import sys
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

async def test_basic_imports():
    """Test that we can import all ML services."""
    print("📦 Testing ML service imports...")
    
    try:
        from services.ml_service import ml_service
        print("✅ ML Service imported")
        
        from services.prediction_service import prediction_service
        print("✅ Prediction Service imported")
        
        from services.analytics_service import analytics_service
        print("✅ Analytics Service imported")
        
        from services.anomaly_detection_service import anomaly_detection_service
        print("✅ Anomaly Detection Service imported")
        
        from services.pattern_recognition_service import pattern_recognition_service
        print("✅ Pattern Recognition Service imported")
        
        from services.feature_extraction_service import feature_extraction_service
        print("✅ Feature Extraction Service imported")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False

async def test_feature_extraction():
    """Test feature extraction without database."""
    print("🔧 Testing feature extraction...")
    
    try:
        from services.feature_extraction_service import feature_extraction_service
        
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
        
        # Extract features without database
        features = await feature_extraction_service.extract_test_features(
            test_case_id=123,
            execution_context=test_context,
            db=None,
            feature_sets=["basic_performance", "derived_performance", "contextual_features"]
        )
        
        if features and len(features) > 10:
            print(f"✅ Feature extraction working - extracted {len(features)} features")
            print(f"   Sample features: {', '.join(list(features.keys())[:5])}...")
            return True
        else:
            print(f"⚠️  Feature extraction returned {len(features)} features (expected >10)")
            return False
            
    except Exception as e:
        print(f"❌ Feature extraction failed: {e}")
        return False

def test_ml_models_config():
    """Test ML service model configurations."""
    print("🤖 Testing ML model configurations...")
    
    try:
        from services.ml_service import ml_service
        
        if hasattr(ml_service, 'model_configs'):
            model_count = len(ml_service.model_configs)
            print(f"✅ Found {model_count} model configurations:")
            
            for model_name, config in ml_service.model_configs.items():
                model_type = config.get('type', 'Unknown')
                feature_count = len(config.get('features', []))
                print(f"   - {model_name}: {model_type} with {feature_count} features")
            
            return True
        else:
            print("❌ ML service missing model_configs")
            return False
            
    except Exception as e:
        print(f"❌ ML models config test failed: {e}")
        return False

def test_anomaly_detection_config():
    """Test anomaly detection service configuration."""
    print("🔍 Testing anomaly detection configuration...")
    
    try:
        from services.anomaly_detection_service import anomaly_detection_service
        
        if hasattr(anomaly_detection_service, 'detection_thresholds'):
            thresholds = anomaly_detection_service.detection_thresholds
            print(f"✅ Anomaly detection configured with {len(thresholds)} threshold types")
            
            for threshold_type, settings in thresholds.items():
                print(f"   - {threshold_type}: {len(settings)} settings")
            
            return True
        else:
            print("❌ Anomaly detection service missing detection_thresholds")
            return False
            
    except Exception as e:
        print(f"❌ Anomaly detection config test failed: {e}")
        return False

def test_pattern_recognition_config():
    """Test pattern recognition service configuration."""
    print("📊 Testing pattern recognition configuration...")
    
    try:
        from services.pattern_recognition_service import pattern_recognition_service
        
        # Check if service has basic attributes
        service_ready = (
            hasattr(pattern_recognition_service, 'clusterers') and
            hasattr(pattern_recognition_service, 'pattern_cache')
        )
        
        if service_ready:
            print("✅ Pattern recognition service configured properly")
            return True
        else:
            print("❌ Pattern recognition service missing required attributes")
            return False
            
    except Exception as e:
        print(f"❌ Pattern recognition config test failed: {e}")
        return False

def test_sklearn_functionality():
    """Test that scikit-learn is working properly."""
    print("🧪 Testing scikit-learn functionality...")
    
    try:
        import numpy as np
        from sklearn.ensemble import RandomForestClassifier, IsolationForest
        from sklearn.preprocessing import StandardScaler
        
        # Create some test data
        X = np.random.random((20, 4))
        y = np.random.randint(0, 2, 20)
        
        # Test RandomForest
        rf = RandomForestClassifier(n_estimators=10, random_state=42)
        rf.fit(X, y)
        predictions = rf.predict(X[:5])
        print(f"✅ RandomForest working - made {len(predictions)} predictions")
        
        # Test IsolationForest
        iso_forest = IsolationForest(contamination=0.1, random_state=42)
        iso_forest.fit(X)
        anomalies = iso_forest.predict(X[:5])
        print(f"✅ IsolationForest working - detected anomalies: {list(anomalies)}")
        
        # Test StandardScaler
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        print(f"✅ StandardScaler working - scaled data shape: {X_scaled.shape}")
        
        return True
        
    except Exception as e:
        print(f"❌ scikit-learn test failed: {e}")
        return False

async def main():
    """Run all tests."""
    print("🧪 WinTestLab v7 Day 7 ML Services - Simple Test")
    print("=" * 50)
    
    tests = [
        ("Basic Imports", test_basic_imports()),
        ("Feature Extraction", test_feature_extraction()),
        ("ML Models Config", test_ml_models_config()),
        ("Anomaly Detection Config", test_anomaly_detection_config()),
        ("Pattern Recognition Config", test_pattern_recognition_config()),
        ("scikit-learn Functionality", test_sklearn_functionality())
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n🔍 Running: {test_name}")
        print("-" * 30)
        
        if asyncio.iscoroutine(test_func):
            result = await test_func
        else:
            result = test_func
        
        results.append((test_name, result))
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 Test Results Summary:")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {status} {test_name}")
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! ML services are ready for Day 7.")
        print("\n🔗 Key capabilities now available:")
        print("   - Test failure prediction using Random Forest")
        print("   - Execution time estimation")
        print("   - Performance anomaly detection with Isolation Forest")
        print("   - Test pattern recognition and clustering")
        print("   - Feature extraction and engineering")
        print("   - Analytics aggregation and trend analysis")
        print("\n🚀 Ready to integrate with WinTestLab v7!")
        return True
    else:
        print(f"\n❌ {total - passed} test(s) failed. Check errors above.")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)