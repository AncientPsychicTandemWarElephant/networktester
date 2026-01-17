# WinTestLab V7.0 - Forensic Data Collection System

**Purpose**: Technical specification for comprehensive failure investigation data collection  
**Focus**: Give coding agents forensic-level data for browser test debugging  

---

## 🔍 FORENSIC DATA ARCHITECTURE

### **Core Principle: "Digital Crime Scene Investigation"**
Every browser test failure is treated like a crime scene - we collect EVERY piece of evidence that might help solve what went wrong.

---

## 📊 COMPREHENSIVE DATA STRUCTURES

### 1. **Failure Investigation Package**

```python
@dataclass
class FailureInvestigationPackage:
    """Complete forensic package for test failure analysis"""
    
    # Basic Failure Information
    failure_id: str
    timestamp: datetime
    test_name: str
    step_number: int
    failure_type: str  # "ElementNotFound", "ClickFailed", "TimeoutError", etc.
    failure_message: str
    stack_trace: Optional[str]
    
    # Visual Evidence
    screenshots: ScreenshotEvidence
    visual_overlays: List[VisualOverlay]
    element_highlights: List[ElementHighlight]
    
    # Technical Evidence  
    page_state: PageStateSnapshot
    element_analysis: ElementForensicData
    network_analysis: NetworkForensicData
    performance_metrics: PerformanceSnapshot
    
    # Investigation Context
    action_timeline: List[ActionEvent]
    system_events: List[SystemEvent]
    environment_data: EnvironmentSnapshot
    
    # Analysis Results
    investigation_leads: List[InvestigationLead]
    similar_failures: List[SimilarFailure]
    suggested_fixes: List[SuggestedFix]
    
    # Raw Data for AI Analysis
    raw_dom: str
    raw_console_logs: List[ConsoleLog]
    raw_network_logs: List[NetworkLog]
    raw_performance_data: Dict[str, Any]
```

### 2. **Screenshot Evidence System**

```python
@dataclass 
class ScreenshotEvidence:
    """Comprehensive screenshot evidence for failure analysis"""
    
    # Timeline Screenshots
    before_action: ScreenshotWithMetadata
    moment_of_failure: ScreenshotWithMetadata  
    after_failure: ScreenshotWithMetadata
    recovery_attempt: Optional[ScreenshotWithMetadata]
    
    # Context Screenshots
    full_page: ScreenshotWithMetadata
    viewport_focused: ScreenshotWithMetadata
    element_focused: Optional[ScreenshotWithMetadata]
    
    # Enhanced Screenshots
    with_overlays: ScreenshotWithMetadata
    with_element_boundaries: ScreenshotWithMetadata
    with_click_targets: ScreenshotWithMetadata
    with_z_index_visualization: ScreenshotWithMetadata
    
    # Comparison Screenshots
    expected_vs_actual: Optional[ComparisonScreenshot]
    before_vs_after: Optional[ComparisonScreenshot]
    
    # Multi-Resolution Evidence
    high_resolution: ScreenshotWithMetadata  # 4K for detail analysis
    standard_resolution: ScreenshotWithMetadata  # 1080p for normal viewing
    thumbnail: ScreenshotWithMetadata  # Quick preview

@dataclass
class ScreenshotWithMetadata:
    """Screenshot with complete metadata for analysis"""
    
    file_path: str
    timestamp: datetime
    resolution: Tuple[int, int]
    viewport_size: Tuple[int, int]
    scroll_position: Tuple[int, int]
    zoom_level: float
    device_pixel_ratio: float
    
    # Browser Context
    browser_name: str
    browser_version: str
    user_agent: str
    window_size: Tuple[int, int]
    
    # Page Context
    page_url: str
    page_title: str
    document_ready_state: str
    load_event_fired: bool
    
    # Screenshot Capture Details
    capture_method: str  # "full_page", "viewport", "element_focused"
    capture_duration_ms: int
    file_size_bytes: int
    compression_quality: int
```

### 3. **Element Forensic Analysis**

```python
@dataclass
class ElementForensicData:
    """Complete forensic analysis of target element and context"""
    
    # Target Element Analysis
    target_element: Optional[ElementSnapshot]
    target_selector: str
    selector_results: SelectorAnalysisResult
    
    # Element Discovery
    similar_elements: List[ElementSnapshot]
    alternative_selectors: List[AlternativeSelector]
    element_search_results: ElementSearchResults
    
    # Element Context
    parent_chain: List[ElementSnapshot]
    sibling_elements: List[ElementSnapshot] 
    child_elements: List[ElementSnapshot]
    
    # Interaction Analysis
    interactability: InteractabilityAnalysis
    visibility_analysis: VisibilityAnalysis
    accessibility_analysis: AccessibilityAnalysis
    
    # Element History
    element_mutations: List[ElementMutation]
    style_changes: List[StyleChange]
    attribute_changes: List[AttributeChange]
    
@dataclass
class ElementSnapshot:
    """Complete snapshot of element state"""
    
    # Basic Properties
    tag_name: str
    text_content: str
    inner_html: str
    outer_html: str
    
    # Attributes
    id: Optional[str]
    class_list: List[str]
    attributes: Dict[str, str]
    data_attributes: Dict[str, str]
    
    # Position & Geometry
    bounding_box: BoundingBox
    client_rect: ClientRect
    offset_parent: Optional[str]
    scroll_position: ScrollPosition
    z_index: Union[int, str]
    
    # Computed Styles
    computed_styles: Dict[str, str]
    css_rules: List[CSSRule]
    effective_styles: Dict[str, str]
    
    # State
    is_visible: bool
    is_clickable: bool
    is_focusable: bool
    is_enabled: bool
    is_checked: Optional[bool]
    is_selected: Optional[bool]
    
    # Accessibility
    aria_label: Optional[str]
    aria_role: Optional[str]
    accessible_name: Optional[str]
    accessible_description: Optional[str]
    
    # Event Listeners
    event_listeners: List[EventListener]
    
    # Frame Context
    frame_id: Optional[str]
    frame_url: Optional[str]
    is_in_shadow_dom: bool

@dataclass
class InteractabilityAnalysis:
    """Analysis of element's interaction capabilities"""
    
    # Click Analysis
    is_clickable: bool
    click_coordinates: Tuple[int, int]
    click_obstacles: List[ClickObstacle]
    click_target_size: Tuple[int, int]
    
    # Input Analysis
    is_input_element: bool
    input_type: Optional[str]
    is_editable: bool
    accepts_keyboard_input: bool
    
    # Visibility Analysis
    is_visible_in_viewport: bool
    is_obscured: bool
    obscuring_elements: List[ElementSnapshot]
    opacity: float
    
    # State Analysis
    is_disabled: bool
    is_readonly: bool
    has_pointer_events: bool
    cursor_style: str

@dataclass
class ClickObstacle:
    """Element or condition preventing successful click"""
    
    obstacle_type: str  # "overlay", "modal", "disabled", "z_index", "opacity"
    obstacle_element: Optional[ElementSnapshot]
    description: str
    severity: str  # "blocking", "warning", "info"
    suggested_solution: str
```

### 4. **Page State Forensics**

```python
@dataclass
class PageStateSnapshot:
    """Complete page state at moment of failure"""
    
    # Document State
    document_ready_state: str
    dom_content_loaded: bool
    load_event_fired: bool
    page_url: str
    page_title: str
    referrer: str
    
    # DOM Structure
    dom_tree: DOMTree
    shadow_doms: List[ShadowDOMTree]
    iframe_analysis: List[IFrameAnalysis]
    
    # Styling
    stylesheets: List[StyleSheet]
    computed_styles_cache: Dict[str, Dict[str, str]]
    css_animations: List[CSSAnimation]
    css_transitions: List[CSSTransition]
    
    # JavaScript State
    global_variables: Dict[str, Any]
    active_timers: List[TimerInfo]
    pending_promises: List[PromiseInfo]
    event_listeners_summary: EventListenersSummary
    
    # Performance State
    memory_usage: MemoryUsage
    cpu_metrics: CPUMetrics
    frame_rate: float
    long_tasks: List[LongTask]
    
    # Accessibility State
    accessibility_tree: AccessibilityTree
    screen_reader_content: str
    focus_state: FocusState
    
    # Forms State
    form_data: Dict[str, FormState]
    input_validation_state: Dict[str, ValidationState]

@dataclass
class DOMTree:
    """Complete DOM tree with analysis metadata"""
    
    root_element: ElementSnapshot
    total_elements: int
    depth: int
    recently_modified: List[ElementSnapshot]
    
    # DOM Mutations Since Load
    mutations_log: List[DOMMutation]
    added_elements: List[ElementSnapshot]
    removed_elements: List[ElementSnapshot]
    modified_elements: List[ElementSnapshot]
    
    # Performance Impact
    layout_thrashing_elements: List[ElementSnapshot]
    expensive_selectors: List[ExpensiveSelector]
    memory_leaks: List[MemoryLeak]

@dataclass
class DOMMutation:
    """Record of DOM change for failure analysis"""
    
    timestamp: datetime
    mutation_type: str  # "childList", "attributes", "characterData"
    target_element: ElementSnapshot
    added_nodes: List[ElementSnapshot]
    removed_nodes: List[ElementSnapshot]
    attribute_name: Optional[str]
    old_value: Optional[str]
    new_value: Optional[str]
    
    # Context
    triggered_by: str  # "user_action", "network_response", "timer", "unknown"
    related_network_request: Optional[str]
    related_user_action: Optional[str]
```

### 5. **Network & Performance Forensics**

```python
@dataclass
class NetworkForensicData:
    """Complete network analysis for failure investigation"""
    
    # Request Analysis
    all_requests: List[NetworkRequest]
    failed_requests: List[FailedNetworkRequest]
    slow_requests: List[SlowNetworkRequest]
    blocked_requests: List[BlockedNetworkRequest]
    
    # Timing Analysis
    dns_lookup_time: float
    tcp_connect_time: float
    ssl_handshake_time: float
    ttfb: float  # Time to First Byte
    download_time: float
    
    # Cache Analysis
    cache_hits: int
    cache_misses: int
    cache_efficiency: float
    stale_cache_resources: List[str]
    
    # Error Analysis
    cors_errors: List[CORSError]
    security_errors: List[SecurityError]
    timeout_errors: List[TimeoutError]
    
    # WebSocket Analysis
    websocket_connections: List[WebSocketConnection]
    websocket_messages: List[WebSocketMessage]
    websocket_errors: List[WebSocketError]

@dataclass
class NetworkRequest:
    """Detailed network request information"""
    
    # Request Details
    url: str
    method: str
    headers: Dict[str, str]
    body: Optional[str]
    timestamp: datetime
    
    # Response Details
    status_code: int
    status_text: str
    response_headers: Dict[str, str]
    response_body: Optional[str]
    response_size: int
    
    # Timing
    start_time: float
    end_time: float
    duration_ms: int
    timing_breakdown: RequestTimingBreakdown
    
    # Context
    initiator: RequestInitiator
    priority: str
    cache_status: str
    from_service_worker: bool
    
@dataclass
class PerformanceSnapshot:
    """Performance metrics at time of failure"""
    
    # Core Web Vitals
    largest_contentful_paint: Optional[float]
    first_input_delay: Optional[float]
    cumulative_layout_shift: Optional[float]
    first_contentful_paint: Optional[float]
    time_to_interactive: Optional[float]
    
    # Resource Metrics
    memory_usage: MemoryUsage
    cpu_usage: CPUUsage
    network_usage: NetworkUsage
    
    # Rendering Metrics
    frame_rate: float
    dropped_frames: int
    layout_duration: float
    paint_duration: float
    composite_duration: float
    
    # JavaScript Metrics
    script_execution_time: float
    garbage_collection_time: float
    dom_manipulation_time: float
    
    # User Experience Metrics
    input_responsiveness: float
    scroll_jank: float
    animation_smoothness: float
```

### 6. **Investigation Context & Timeline**

```python
@dataclass
class ActionTimeline:
    """Complete timeline of actions leading to failure"""
    
    # Test Actions
    test_steps: List[TestStepExecution]
    current_step: TestStepExecution
    failed_step: TestStepExecution
    
    # System Events
    page_events: List[PageEvent]
    network_events: List[NetworkEvent]
    user_events: List[UserEvent]
    javascript_events: List[JavaScriptEvent]
    
    # Timing Analysis
    step_durations: List[float]
    wait_times: List[WaitTime]
    race_conditions: List[RaceCondition]
    timing_issues: List[TimingIssue]

@dataclass
class TestStepExecution:
    """Detailed execution information for each test step"""
    
    # Step Information
    step_number: int
    action_type: str
    parameters: Dict[str, Any]
    expected_outcome: Optional[str]
    
    # Execution Details
    start_time: datetime
    end_time: datetime
    duration_ms: int
    success: bool
    error_message: Optional[str]
    
    # State Before/After
    page_state_before: PageStateSnapshot
    page_state_after: PageStateSnapshot
    screenshots_before_after: Tuple[str, str]
    
    # Element Context
    target_elements: List[ElementSnapshot]
    affected_elements: List[ElementSnapshot]
    
    # Network Activity
    network_requests_during_step: List[NetworkRequest]
    
    # Performance Impact
    performance_metrics: PerformanceSnapshot
    
@dataclass
class InvestigationLead:
    """Specific area for coding agent to investigate"""
    
    lead_type: str  # "selector_issue", "timing_problem", "network_failure", etc.
    priority: str  # "high", "medium", "low"
    description: str
    evidence: List[str]  # References to evidence files/data
    
    # Specific Investigation Steps
    suggested_analysis: List[str]
    data_to_examine: List[str]
    tools_to_use: List[str]
    
    # Related Context
    similar_past_failures: List[str]
    related_elements: List[str]
    related_network_requests: List[str]

@dataclass
class SuggestedFix:
    """Specific suggestion for fixing the failure"""
    
    fix_type: str  # "selector_change", "wait_strategy", "network_handling", etc.
    confidence: float  # 0.0 to 1.0
    description: str
    
    # Implementation Details
    code_changes: List[CodeChange]
    configuration_changes: List[ConfigChange]
    test_strategy_changes: List[StrategyChange]
    
    # Validation
    how_to_test: str
    expected_outcome: str
    risks: List[str]
    
    # Supporting Evidence
    evidence_files: List[str]
    similar_successful_fixes: List[str]
```

---

## 🔄 FAILURE INVESTIGATION WORKFLOWS

### **Complete Investigation Workflow**

```python
class FailureInvestigationWorkflow:
    """Orchestrate complete failure investigation"""
    
    async def investigate_failure(self, failure_event: FailureEvent) -> FailureInvestigationPackage:
        """Run complete forensic investigation of test failure"""
        
        # Phase 1: Immediate Evidence Collection
        screenshots = await self.collect_immediate_evidence(failure_event)
        page_state = await self.capture_page_state(failure_event.page)
        element_analysis = await self.analyze_target_elements(failure_event)
        
        # Phase 2: Deep Technical Analysis
        network_analysis = await self.analyze_network_context(failure_event)
        performance_analysis = await self.analyze_performance_context(failure_event)
        timeline_analysis = await self.build_failure_timeline(failure_event)
        
        # Phase 3: Investigation Intelligence
        investigation_leads = await self.generate_investigation_leads(failure_event)
        similar_failures = await self.find_similar_historical_failures(failure_event)
        suggested_fixes = await self.generate_fix_suggestions(failure_event)
        
        # Phase 4: Package Everything
        return FailureInvestigationPackage(
            failure_id=failure_event.id,
            timestamp=failure_event.timestamp,
            screenshots=screenshots,
            page_state=page_state,
            element_analysis=element_analysis,
            network_analysis=network_analysis,
            performance_metrics=performance_analysis,
            action_timeline=timeline_analysis,
            investigation_leads=investigation_leads,
            similar_failures=similar_failures,
            suggested_fixes=suggested_fixes,
            # ... all other forensic data
        )
    
    async def export_investigation_package(self, package: FailureInvestigationPackage) -> Dict[str, str]:
        """Export complete investigation package in multiple formats"""
        
        return {
            "summary_report.md": await self.generate_markdown_report(package),
            "technical_details.json": await self.export_json_data(package),
            "visual_evidence.zip": await self.package_screenshots(package),
            "raw_data.zip": await self.package_raw_data(package),
            "investigation_api.json": await self.create_api_data(package),
            "debugging_guide.md": await self.create_debugging_guide(package)
        }
```

This forensic data collection system gives coding agents **EVERYTHING** they could possibly need to investigate browser test failures - from high-level summaries to microscopic technical details! 🔍🚀

<function_calls>
<invoke name="TodoWrite">
<parameter name="todos">[{"content": "Brainstorm comprehensive failure investigation features", "status": "completed", "priority": "high", "id": "1"}, {"content": "Design forensic data collection system", "status": "completed", "priority": "high", "id": "2"}, {"content": "Create failure analysis data packages", "status": "in_progress", "priority": "high", "id": "3"}, {"content": "Define comprehensive debugging workflows", "status": "pending", "priority": "high", "id": "4"}]