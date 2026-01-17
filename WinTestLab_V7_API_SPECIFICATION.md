# WinTestLab V7.0 - Forensic Investigation API Specification

**Purpose**: Complete API specification for coding agent integration with failure investigation system  
**Focus**: Easy-to-use APIs that provide comprehensive failure analysis data  

---

## 🎯 API OVERVIEW

### **Core Philosophy: "Everything a Detective Needs"**
The V7.0 API provides coding agents with forensic-level access to browser test failure data, enabling intelligent analysis and automated debugging.

### **API Categories**
1. **🔍 Investigation APIs** - Start and manage failure investigations
2. **📊 Data Collection APIs** - Collect specific forensic data types  
3. **📸 Evidence APIs** - Access screenshots, videos, and visual evidence
4. **🧠 Analysis APIs** - Get processed analysis results and insights
5. **📋 Reporting APIs** - Generate and export investigation reports

---

## 🔍 INVESTIGATION APIs

### **1. Start Comprehensive Investigation**
```python
POST /api/v7/investigations/start
```

**Request Body:**
```json
{
  "test_id": "string",
  "failure_step": "integer",
  "failure_type": "ElementNotFound|ClickFailed|TimeoutError|AssertionFailed|NetworkError",
  "failure_message": "string",
  "investigation_scope": {
    "include_screenshots": true,
    "include_dom_analysis": true,
    "include_network_analysis": true,
    "include_performance_metrics": true,
    "include_timeline_analysis": true,
    "include_similar_failures": true
  },
  "urgency": "high|medium|low"
}
```

**Response:**
```json
{
  "investigation_id": "inv_12345",
  "status": "started|in_progress|completed",
  "estimated_completion": "2025-09-26T10:30:00Z",
  "investigation_url": "/api/v7/investigations/inv_12345",
  "real_time_status_url": "ws://api/v7/investigations/inv_12345/status"
}
```

### **2. Get Investigation Status**
```python
GET /api/v7/investigations/{investigation_id}/status
```

**Response:**
```json
{
  "investigation_id": "inv_12345",
  "status": "completed",
  "progress": 100,
  "current_phase": "generating_reports",
  "phases_completed": [
    "evidence_collection",
    "element_analysis", 
    "network_analysis",
    "timeline_construction",
    "pattern_analysis"
  ],
  "estimated_remaining_time": "0 seconds",
  "evidence_collected": {
    "screenshots": 15,
    "dom_snapshots": 3,
    "network_requests": 47,
    "performance_samples": 12,
    "investigation_leads": 8
  }
}
```

### **3. Get Complete Investigation Package**
```python
GET /api/v7/investigations/{investigation_id}/package
```

**Response:** (FailureInvestigationPackage as JSON)
```json
{
  "investigation_id": "inv_12345",
  "failure_summary": {
    "failure_type": "ElementNotFound",
    "element_selector": "#submit-button",
    "failure_message": "Element not found after 30s timeout",
    "timestamp": "2025-09-26T10:15:30Z",
    "test_step": 5,
    "page_url": "https://example.com/form"
  },
  "visual_evidence": {
    "failure_moment_screenshot": "/evidence/screenshot_failure.png",
    "timeline_screenshots": [
      "/evidence/screenshot_before.png",
      "/evidence/screenshot_during.png", 
      "/evidence/screenshot_after.png"
    ],
    "enhanced_screenshots": [
      "/evidence/screenshot_with_overlays.png",
      "/evidence/screenshot_element_boundaries.png"
    ],
    "comparison_screenshots": [
      "/evidence/expected_vs_actual.png"
    ]
  },
  "element_analysis": {
    "target_element": null,
    "similar_elements": [
      {
        "selector": "button[type='submit']",
        "confidence": 0.85,
        "differences": ["id mismatch"],
        "screenshot": "/evidence/similar_element_1.png"
      }
    ],
    "alternative_selectors": [
      {
        "selector": "button:has-text('Submit')",
        "success_probability": 0.90,
        "reasoning": "Text-based selector more stable"
      }
    ]
  },
  "investigation_leads": [
    {
      "type": "selector_issue",
      "priority": "high", 
      "description": "Element ID may have changed from #submit-button",
      "evidence": ["/evidence/dom_comparison.json"],
      "suggested_actions": [
        "Check if element ID is dynamically generated",
        "Look for similar elements with different IDs",
        "Consider using text-based selector instead"
      ]
    }
  ],
  "suggested_fixes": [
    {
      "type": "selector_replacement",
      "confidence": 0.88,
      "description": "Replace fragile ID selector with text-based selector",
      "code_change": {
        "from": "#submit-button",
        "to": "button:has-text('Submit')",
        "reasoning": "Text content more stable than dynamic IDs"
      }
    }
  ],
  "raw_data_exports": {
    "dom_snapshot": "/data/dom_snapshot.json",
    "network_logs": "/data/network_logs.json",
    "console_logs": "/data/console_logs.json",
    "performance_data": "/data/performance.json"
  }
}
```

---

## 📊 DATA COLLECTION APIs

### **4. Collect Live Page Data**
```python
POST /api/v7/data/collect/page-state
```

**Request Body:**
```json
{
  "session_id": "session_123",
  "data_types": [
    "dom_tree",
    "computed_styles", 
    "accessibility_tree",
    "performance_metrics",
    "network_status",
    "javascript_state"
  ],
  "target_elements": ["#form", ".error-message"],
  "include_screenshots": true
}
```

**Response:**
```json
{
  "collection_id": "col_456",
  "timestamp": "2025-09-26T10:16:00Z",
  "page_state": {
    "url": "https://example.com/form",
    "title": "Contact Form",
    "ready_state": "complete",
    "load_time_ms": 1250
  },
  "dom_data": "/data/col_456/dom_tree.json",
  "screenshots": "/data/col_456/screenshots.zip",
  "performance_metrics": "/data/col_456/performance.json",
  "analysis_summary": {
    "elements_found": 245,
    "errors_detected": 2,
    "performance_issues": 1,
    "accessibility_violations": 0
  }
}
```

### **5. Analyze Element Interactability**
```python
POST /api/v7/data/analyze/element-interaction
```

**Request Body:**
```json
{
  "session_id": "session_123",
  "element_selector": "#submit-button",
  "interaction_type": "click|type|hover|focus",
  "include_obstacles": true,
  "include_alternatives": true
}
```

**Response:**
```json
{
  "element_found": true,
  "element_data": {
    "selector": "#submit-button",
    "tag_name": "button",
    "text_content": "Submit Form",
    "bounding_box": {
      "x": 350,
      "y": 450, 
      "width": 120,
      "height": 40
    },
    "is_visible": true,
    "is_clickable": false,
    "screenshot": "/evidence/element_screenshot.png"
  },
  "interaction_analysis": {
    "can_interact": false,
    "blocking_issues": [
      {
        "type": "overlay",
        "description": "Modal dialog covering button",
        "blocking_element": {
          "selector": ".modal-overlay",
          "z_index": 1000
        },
        "suggested_solution": "Close modal before clicking button"
      }
    ],
    "alternative_approaches": [
      {
        "approach": "close_modal_first",
        "steps": ["click .modal-close", "wait 500ms", "click #submit-button"],
        "success_probability": 0.95
      }
    ]
  }
}
```

---

## 📸 EVIDENCE APIs

### **6. Capture Investigation Screenshots**
```python
POST /api/v7/evidence/screenshots/capture
```

**Request Body:**
```json
{
  "session_id": "session_123", 
  "screenshot_types": [
    "full_page",
    "viewport", 
    "element_focused"
  ],
  "target_elements": ["#error-message", "#form"],
  "include_overlays": {
    "element_boundaries": true,
    "click_targets": true,
    "z_index_visualization": false,
    "coordinate_grid": true
  },
  "resolutions": ["1920x1080", "1280x720"],
  "formats": ["png", "jpg"]
}
```

**Response:**
```json
{
  "capture_id": "cap_789",
  "timestamp": "2025-09-26T10:17:00Z",
  "screenshots": {
    "full_page": {
      "1920x1080": "/evidence/cap_789/full_page_hd.png",
      "1280x720": "/evidence/cap_789/full_page_sd.png"
    },
    "viewport": {
      "1920x1080": "/evidence/cap_789/viewport_hd.png"
    },
    "element_focused": {
      "error_message": "/evidence/cap_789/error_element.png",
      "form": "/evidence/cap_789/form_element.png"
    },
    "with_overlays": {
      "boundaries": "/evidence/cap_789/with_boundaries.png",
      "click_targets": "/evidence/cap_789/with_click_targets.png",
      "grid": "/evidence/cap_789/with_grid.png"
    }
  },
  "metadata": {
    "page_url": "https://example.com/form",
    "viewport_size": "1920x1080",
    "scroll_position": {"x": 0, "y": 340},
    "browser": "chromium",
    "total_file_size_mb": 2.3
  }
}
```

### **7. Create Visual Comparison**
```python
POST /api/v7/evidence/compare/visual
```

**Request Body:**
```json
{
  "before_screenshot": "/evidence/before.png",
  "after_screenshot": "/evidence/after.png", 
  "comparison_type": "pixel_diff|structural|layout_shift",
  "tolerance": 0.05,
  "highlight_differences": true,
  "focus_regions": [
    {"x": 100, "y": 200, "width": 300, "height": 150}
  ]
}
```

**Response:**
```json
{
  "comparison_id": "comp_101",
  "differences_found": true,
  "difference_score": 0.12,
  "comparison_screenshot": "/evidence/comp_101/comparison.png",
  "difference_regions": [
    {
      "region": {"x": 150, "y": 220, "width": 200, "height": 50},
      "change_type": "content_change", 
      "description": "Text content changed from 'Loading...' to 'Error occurred'",
      "severity": "significant"
    }
  ],
  "analysis": {
    "total_pixels_changed": 5420,
    "percentage_changed": 0.12,
    "layout_shift_detected": false,
    "color_changes": true,
    "text_changes": true
  }
}
```

---

## 🧠 ANALYSIS APIs

### **8. Find Similar Historical Failures**
```python
POST /api/v7/analysis/similar-failures
```

**Request Body:**
```json
{
  "current_failure": {
    "failure_type": "ElementNotFound",
    "element_selector": "#submit-button", 
    "page_url": "https://example.com/form",
    "error_message": "Element not found after timeout"
  },
  "search_criteria": {
    "same_test": true,
    "same_page": true,
    "same_element_type": true,
    "time_range_days": 30
  },
  "max_results": 10
}
```

**Response:**
```json
{
  "similar_failures": [
    {
      "failure_id": "fail_456",
      "similarity_score": 0.92,
      "failure_date": "2025-09-20T14:30:00Z",
      "resolution_status": "resolved",
      "resolution": {
        "fix_type": "selector_change",
        "description": "Changed from ID to text-based selector",
        "code_change": {
          "from": "#submit-button",
          "to": "button:has-text('Submit')"
        },
        "success_rate_after_fix": 0.98
      },
      "investigation_report": "/reports/fail_456/investigation.json"
    }
  ],
  "pattern_analysis": {
    "common_causes": [
      {
        "cause": "dynamic_id_generation",
        "frequency": 0.67,
        "description": "Submit button ID changes based on session"
      }
    ],
    "successful_fixes": [
      {
        "fix": "text_based_selector", 
        "success_rate": 0.94,
        "usage_count": 8
      }
    ]
  }
}
```

### **9. Generate Fix Suggestions**
```python
POST /api/v7/analysis/suggest-fixes
```

**Request Body:**
```json
{
  "investigation_id": "inv_12345",
  "failure_context": {
    "failure_type": "ElementNotFound",
    "attempted_actions": ["wait", "retry", "refresh"],
    "environment": {
      "browser": "chromium",
      "viewport": "1920x1080",
      "mobile": false
    }
  },
  "preferences": {
    "prefer_stable_selectors": true,
    "avoid_timing_dependencies": true,
    "prioritize_maintainability": true
  }
}
```

**Response:**
```json
{
  "suggested_fixes": [
    {
      "fix_id": "fix_001",
      "type": "selector_improvement",
      "confidence": 0.89,
      "priority": "high",
      "description": "Replace fragile ID selector with robust text-based selector",
      "implementation": {
        "code_change": {
          "selector": "button:has-text('Submit')",
          "wait_strategy": "wait_for_element_visible",
          "timeout_ms": 10000
        },
        "test_change": {
          "before": "await page.click('#submit-button')",
          "after": "await page.click('button:has-text(\"Submit\")')"
        }
      },
      "validation": {
        "test_approach": "Run test 10 times to verify stability",
        "expected_success_rate": 0.95,
        "rollback_plan": "Revert to original selector if success rate < 90%"
      },
      "supporting_evidence": [
        "Similar fix worked in 8 previous cases",
        "Text content 'Submit' is stable across sessions",
        "No other elements have same text"
      ]
    }
  ],
  "implementation_guide": {
    "recommended_order": ["fix_001"],
    "testing_strategy": "Implement and test fixes one at a time",
    "monitoring": "Track success rate for 48 hours after implementation"
  }
}
```

---

## 📋 REPORTING APIs

### **10. Generate Investigation Report**
```python
POST /api/v7/reports/generate
```

**Request Body:**
```json
{
  "investigation_id": "inv_12345",
  "report_format": "markdown|pdf|json|html",
  "sections": [
    "executive_summary",
    "visual_evidence", 
    "technical_analysis",
    "investigation_findings",
    "recommended_actions",
    "supporting_data"
  ],
  "audience": "developer|qa_engineer|manager|technical_lead",
  "detail_level": "summary|detailed|comprehensive"
}
```

**Response:**
```json
{
  "report_id": "rep_789",
  "status": "generated",
  "report_url": "/reports/rep_789/investigation_report.md",
  "formats_available": {
    "markdown": "/reports/rep_789/report.md",
    "pdf": "/reports/rep_789/report.pdf", 
    "json": "/reports/rep_789/report.json",
    "html": "/reports/rep_789/report.html"
  },
  "attachments": {
    "evidence_package": "/reports/rep_789/evidence.zip",
    "raw_data": "/reports/rep_789/raw_data.zip",
    "screenshots": "/reports/rep_789/screenshots.zip"
  },
  "report_summary": {
    "total_pages": 15,
    "evidence_items": 23,
    "investigation_leads": 8,
    "suggested_fixes": 3,
    "confidence_score": 0.87
  }
}
```

---

## 🔄 WORKFLOW APIs

### **11. Execute Investigation Workflow**
```python
POST /api/v7/workflows/execute
```

**Request Body:**
```json
{
  "workflow_name": "element_not_found_investigation",
  "parameters": {
    "session_id": "session_123",
    "failed_selector": "#submit-button", 
    "failure_step": 5,
    "include_similar_elements": true,
    "include_dom_analysis": true,
    "generate_alternatives": true
  },
  "output_preferences": {
    "include_screenshots": true,
    "include_raw_data": true,
    "generate_report": true
  }
}
```

**Response:**
```json
{
  "workflow_execution_id": "wf_exec_456",
  "status": "started",
  "estimated_completion": "2025-09-26T10:20:00Z",
  "steps_planned": [
    "capture_current_state",
    "analyze_failed_selector",
    "search_similar_elements", 
    "analyze_dom_changes",
    "generate_alternatives",
    "create_investigation_report"
  ],
  "progress_url": "/api/v7/workflows/wf_exec_456/progress",
  "results_url": "/api/v7/workflows/wf_exec_456/results"
}
```

### **12. Real-Time Investigation Updates**
```websocket
WebSocket: ws://api/v7/investigations/{investigation_id}/live
```

**Messages Received:**
```json
{
  "type": "progress_update",
  "investigation_id": "inv_12345", 
  "phase": "element_analysis",
  "progress_percent": 45,
  "message": "Analyzing 15 similar elements found on page",
  "estimated_remaining": "30 seconds"
}

{
  "type": "evidence_collected",
  "investigation_id": "inv_12345",
  "evidence_type": "screenshot",
  "evidence_url": "/evidence/element_focused_screenshot.png",
  "description": "Focused screenshot of target element area"
}

{
  "type": "lead_discovered", 
  "investigation_id": "inv_12345",
  "lead": {
    "type": "potential_solution",
    "priority": "high",
    "description": "Found similar element with different ID pattern",
    "confidence": 0.82
  }
}

{
  "type": "investigation_complete",
  "investigation_id": "inv_12345",
  "status": "completed",
  "package_url": "/api/v7/investigations/inv_12345/package",
  "summary": {
    "leads_found": 8,
    "fixes_suggested": 3,
    "confidence": 0.87
  }
}
```

---

## 🎯 INTEGRATION EXAMPLES

### **Python SDK Example**
```python
from wintestlab_v7_sdk import WinTestLabV7Client

# Initialize client
client = WinTestLabV7Client(api_key="your_key", base_url="https://api.wintestlab.com")

# Start investigation when test fails
try:
    await page.click("#submit-button")
except ElementNotFoundError as e:
    # Start comprehensive investigation
    investigation = await client.investigations.start({
        "test_id": "contact_form_test",
        "failure_step": 5,
        "failure_type": "ElementNotFound",
        "failure_message": str(e),
        "investigation_scope": {
            "include_screenshots": True,
            "include_similar_failures": True,
            "include_fix_suggestions": True
        }
    })
    
    # Get real-time updates
    async for update in client.investigations.stream_updates(investigation.id):
        if update.type == "investigation_complete":
            break
        print(f"Progress: {update.progress_percent}% - {update.message}")
    
    # Get complete analysis package
    package = await client.investigations.get_package(investigation.id)
    
    # Analyze findings
    print(f"Investigation found {len(package.investigation_leads)} leads:")
    for lead in package.investigation_leads:
        print(f"  - {lead.description} (Priority: {lead.priority})")
    
    print(f"\nSuggested fixes:")
    for fix in package.suggested_fixes:
        print(f"  - {fix.description} (Confidence: {fix.confidence})")
        if fix.confidence > 0.8:
            # Apply high-confidence fix automatically
            print(f"    Applying fix: {fix.implementation.code_change}")
```

### **JavaScript/TypeScript SDK Example**
```typescript
import { WinTestLabV7Client } from '@wintestlab/v7-sdk';

const client = new WinTestLabV7Client({
  apiKey: process.env.WINTESTLAB_API_KEY,
  baseUrl: 'https://api.wintestlab.com'
});

// Investigation workflow
async function investigateFailure(sessionId: string, error: Error) {
  // Start investigation
  const investigation = await client.investigations.start({
    sessionId,
    failureType: 'ElementNotFound',
    failureMessage: error.message,
    investigationScope: {
      includeScreenshots: true,
      includeNetworkAnalysis: true,
      includeSimilarFailures: true
    }
  });
  
  // Wait for completion with progress updates
  const result = await investigation.waitForCompletion({
    onProgress: (update) => console.log(`${update.progressPercent}%: ${update.message}`)
  });
  
  // Analyze and apply fixes
  const highConfidenceFixes = result.suggestedFixes.filter(fix => fix.confidence > 0.85);
  
  for (const fix of highConfidenceFixes) {
    console.log(`Applying fix: ${fix.description}`);
    // Apply fix to test code automatically
    await applyCodeFix(fix);
  }
  
  // Generate debugging report for manual review
  const report = await client.reports.generate({
    investigationId: investigation.id,
    format: 'markdown',
    audience: 'developer',
    detailLevel: 'comprehensive'
  });
  
  console.log(`Investigation report: ${report.reportUrl}`);
}
```

This API specification provides coding agents with **complete forensic access** to browser test failures, enabling intelligent debugging and automated problem resolution! 🚀🔍

<function_calls>
<invoke name="TodoWrite">
<parameter name="todos">[{"content": "Brainstorm comprehensive failure investigation features", "status": "completed", "priority": "high", "id": "1"}, {"content": "Design forensic data collection system", "status": "completed", "priority": "high", "id": "2"}, {"content": "Create failure analysis data packages", "status": "completed", "priority": "high", "id": "3"}, {"content": "Create comprehensive debugging workflows and API", "status": "completed", "priority": "high", "id": "4"}]