"""
JavaScript Extensions for WinTestLab Advanced Features
Provides JavaScript functions for advanced interactions, visual assertions, API validation, and data handling
"""

import logging
from typing import Dict, Any, Optional
from pathlib import Path


class JavaScriptExtensions:
    """Provides JavaScript utility functions for advanced testing features"""
    
    def __init__(self, page, advanced_features=None):
        """Initialize JavaScript extensions with browser page context"""
        self.page = page
        self.logger = logging.getLogger(__name__)
        self.advanced_features = advanced_features or {}
        
        # Get feature handlers
        self.file_ops = self.advanced_features.get('file_ops')
        self.gestures = self.advanced_features.get('gestures')  
        self.keyboard = self.advanced_features.get('keyboard')
        self.visual_assertions = self.advanced_features.get('visual_assertions')
        self.api_validator = self.advanced_features.get('api_validator')
        self.csv_loader = self.advanced_features.get('csv_loader')
        self.json_loader = self.advanced_features.get('json_loader')
        self.data_generator = self.advanced_features.get('data_generator')
    
    def get_extension_functions(self) -> str:
        """Get JavaScript code that defines WinTestLab extension functions"""
        
        return """
// WinTestLab Advanced Features JavaScript Extensions
window.wtl = window.wtl || {};

// Advanced Interaction Functions
window.wtl.uploadFile = function(selector, filePath) {
    return window._wtl_uploadFile(selector, filePath);
};

window.wtl.dragDrop = function(sourceSelector, targetSelector) {
    return window._wtl_dragDrop(sourceSelector, targetSelector);
};

window.wtl.dragToCoords = function(sourceSelector, x, y) {
    return window._wtl_dragToCoords(sourceSelector, x, y);
};

window.wtl.keypress = function(keys, delay) {
    return window._wtl_keypress(keys, delay);
};

window.wtl.typeText = function(text, delay, clearFirst) {
    return window._wtl_typeText(text, delay, clearFirst);
};

window.wtl.swipe = function(startX, startY, endX, endY, steps) {
    return window._wtl_swipe(startX, startY, endX, endY, steps);
};

// Visual Assertion Functions
window.wtl.assertVisible = function(selector, timeout) {
    return window._wtl_assertVisible(selector, timeout);
};

window.wtl.assertHidden = function(selector, timeout) {
    return window._wtl_assertHidden(selector, timeout);
};

window.wtl.takeScreenshot = function(selector) {
    return window._wtl_takeScreenshot(selector);
};

window.wtl.compareVisual = function(selector, baselinePath, threshold) {
    return window._wtl_compareVisual(selector, baselinePath, threshold);
};

window.wtl.createBaseline = function(selector, baselinePath) {
    return window._wtl_createBaseline(selector, baselinePath);
};

window.wtl.waitForVisualChange = function(selector, timeout) {
    return window._wtl_waitForVisualChange(selector, timeout);
};

// API Validation Functions  
window.wtl.validateAPI = function(url, expectedStatus, headers, timeout) {
    return window._wtl_validateAPI(url, expectedStatus, headers, timeout);
};

window.wtl.monitorNetwork = function(urlPattern) {
    return window._wtl_monitorNetwork(urlPattern);
};

window.wtl.checkResponseTime = function(url, maxTimeMs, headers) {
    return window._wtl_checkResponseTime(url, maxTimeMs, headers);
};

window.wtl.validateHeaders = function(url, expectedHeaders, requestHeaders) {
    return window._wtl_validateHeaders(url, expectedHeaders, requestHeaders);
};

window.wtl.validateSchema = function(data, schema) {
    return window._wtl_validateSchema(data, schema);
};

// Data Management Functions
window.wtl.loadCSV = function(filePath, encoding, delimiter) {
    return window._wtl_loadCSV(filePath, encoding, delimiter);
};

window.wtl.loadJSON = function(filePath, encoding, path) {
    return window._wtl_loadJSON(filePath, encoding, path);
};

window.wtl.saveCSV = function(data, filePath, encoding, delimiter) {
    return window._wtl_saveCSV(data, filePath, encoding, delimiter);
};

window.wtl.saveJSON = function(data, filePath, encoding, indent) {
    return window._wtl_saveJSON(data, filePath, encoding, indent);
};

window.wtl.filterData = function(data, filters) {
    return window._wtl_filterData(data, filters);
};

window.wtl.generateUsers = function(count, includeFields) {
    return window._wtl_generateUsers(count, includeFields);
};

window.wtl.generateSequence = function(start, count, step, formatString) {
    return window._wtl_generateSequence(start, count, step, formatString);
};

window.wtl.generateRandomStrings = function(count, length, charset, prefix, suffix) {
    return window._wtl_generateRandomStrings(count, length, charset, prefix, suffix);
};

// Utility Functions
window.wtl.log = function(message, level) {
    level = level || 'info';
    return window._wtl_log(message, level);
};

window.wtl.assert = function(condition, message) {
    message = message || 'Assertion failed';
    if (!condition) {
        throw new Error(message);
    }
    return true;
};

window.wtl.sleep = function(milliseconds) {
    return new Promise(resolve => setTimeout(resolve, milliseconds));
};

window.wtl.uuid = function() {
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
        const r = Math.random() * 16 | 0;
        const v = c == 'x' ? r : (r & 0x3 | 0x8);
        return v.toString(16);
    });
};

window.wtl.timestamp = function() {
    return new Date().toISOString();
};

// Element utilities
window.wtl.waitFor = function(selector, state, timeout) {
    state = state || 'visible';
    timeout = timeout || 30000;
    return window._wtl_waitFor(selector, state, timeout);
};

window.wtl.click = function(selector, options) {
    return window._wtl_click(selector, options);
};

window.wtl.fill = function(selector, value, options) {
    return window._wtl_fill(selector, value, options);
};

window.wtl.getText = function(selector) {
    return window._wtl_getText(selector);
};

window.wtl.getAttribute = function(selector, attribute) {
    return window._wtl_getAttribute(selector, attribute);
};

// Console override for logging
console.wtl = window.wtl.log;

// Make functions available globally for convenience
Object.assign(window, {
    uploadFile: window.wtl.uploadFile,
    dragDrop: window.wtl.dragDrop,
    keypress: window.wtl.keypress,
    assertVisible: window.wtl.assertVisible,
    assertHidden: window.wtl.assertHidden,
    validateAPI: window.wtl.validateAPI,
    loadCSV: window.wtl.loadCSV,
    loadJSON: window.wtl.loadJSON
});
"""
    
    async def inject_extensions(self) -> None:
        """Inject JavaScript extensions into page context"""
        self.logger.info("Injecting WinTestLab JavaScript extensions")
        
        try:
            # Inject the extension functions
            await self.page.evaluate(self.get_extension_functions())
            
            # Inject bridge functions that call Python handlers
            await self._inject_bridge_functions()
            
            self.logger.info("JavaScript extensions injected successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to inject JavaScript extensions: {e}")
            raise
    
    async def _inject_bridge_functions(self) -> None:
        """Inject bridge functions that connect JavaScript to Python handlers"""
        
        # File Operations Bridge
        if self.file_ops:
            await self.page.expose_function("_wtl_uploadFile", self._bridge_upload_file)
            await self.page.expose_function("_wtl_downloadFile", self._bridge_download_file)
        
        # Gesture Operations Bridge
        if self.gestures:
            await self.page.expose_function("_wtl_dragDrop", self._bridge_drag_drop)
            await self.page.expose_function("_wtl_dragToCoords", self._bridge_drag_to_coords)
            await self.page.expose_function("_wtl_swipe", self._bridge_swipe)
        
        # Keyboard Operations Bridge
        if self.keyboard:
            await self.page.expose_function("_wtl_keypress", self._bridge_keypress)
            await self.page.expose_function("_wtl_typeText", self._bridge_type_text)
        
        # Visual Assertion Bridge
        if self.visual_assertions:
            await self.page.expose_function("_wtl_assertVisible", self._bridge_assert_visible)
            await self.page.expose_function("_wtl_assertHidden", self._bridge_assert_hidden)
            await self.page.expose_function("_wtl_takeScreenshot", self._bridge_take_screenshot)
            await self.page.expose_function("_wtl_compareVisual", self._bridge_compare_visual)
            await self.page.expose_function("_wtl_createBaseline", self._bridge_create_baseline)
        
        # API Validation Bridge
        if self.api_validator:
            await self.page.expose_function("_wtl_validateAPI", self._bridge_validate_api)
            await self.page.expose_function("_wtl_monitorNetwork", self._bridge_monitor_network)
            await self.page.expose_function("_wtl_checkResponseTime", self._bridge_check_response_time)
        
        # Data Management Bridge
        if self.csv_loader:
            await self.page.expose_function("_wtl_loadCSV", self._bridge_load_csv)
            await self.page.expose_function("_wtl_saveCSV", self._bridge_save_csv)
        
        if self.json_loader:
            await self.page.expose_function("_wtl_loadJSON", self._bridge_load_json)
            await self.page.expose_function("_wtl_saveJSON", self._bridge_save_json)
        
        if self.data_generator:
            await self.page.expose_function("_wtl_generateUsers", self._bridge_generate_users)
            await self.page.expose_function("_wtl_generateSequence", self._bridge_generate_sequence)
        
        # Utility Bridge Functions
        await self.page.expose_function("_wtl_log", self._bridge_log)
        await self.page.expose_function("_wtl_waitFor", self._bridge_wait_for)
        await self.page.expose_function("_wtl_click", self._bridge_click)
        await self.page.expose_function("_wtl_fill", self._bridge_fill)
    
    # Bridge Function Implementations
    async def _bridge_upload_file(self, selector: str, file_path: str):
        """Bridge function for file upload"""
        if self.file_ops:
            try:
                self.file_ops.upload_file(selector, file_path)
                return {"success": True}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "File operations not available"}
    
    async def _bridge_drag_drop(self, source_selector: str, target_selector: str):
        """Bridge function for drag and drop"""
        if self.gestures:
            try:
                self.gestures.drag_and_drop(source_selector, target_selector)
                return {"success": True}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "Gesture operations not available"}
    
    async def _bridge_drag_to_coords(self, source_selector: str, x: int, y: int):
        """Bridge function for drag to coordinates"""
        if self.gestures:
            try:
                self.gestures.drag_to_coordinates(source_selector, x, y)
                return {"success": True}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "Gesture operations not available"}
    
    async def _bridge_swipe(self, start_x: int, start_y: int, end_x: int, end_y: int, steps: int = 10):
        """Bridge function for swipe gesture"""
        if self.gestures:
            try:
                self.gestures.swipe(start_x, start_y, end_x, end_y, steps)
                return {"success": True}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "Gesture operations not available"}
    
    async def _bridge_keypress(self, keys: str, delay: Optional[int] = None):
        """Bridge function for keyboard shortcuts"""
        if self.keyboard:
            try:
                self.keyboard.keyboard_shortcut(keys, delay)
                return {"success": True}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "Keyboard operations not available"}
    
    async def _bridge_type_text(self, text: str, delay: Optional[int] = None, clear_first: bool = False):
        """Bridge function for typing text"""
        if self.keyboard:
            try:
                self.keyboard.type_text(text, delay, clear_first)
                return {"success": True}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "Keyboard operations not available"}
    
    async def _bridge_assert_visible(self, selector: str, timeout: int = 10000):
        """Bridge function for visual assertion"""
        if self.visual_assertions:
            try:
                result = self.visual_assertions.assert_element_visible(selector, timeout)
                return {"success": True, "visible": result}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "Visual assertions not available"}
    
    async def _bridge_assert_hidden(self, selector: str, timeout: int = 10000):
        """Bridge function for hidden assertion"""
        if self.visual_assertions:
            try:
                result = self.visual_assertions.assert_element_hidden(selector, timeout)
                return {"success": True, "hidden": result}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "Visual assertions not available"}
    
    async def _bridge_take_screenshot(self, selector: Optional[str] = None):
        """Bridge function for taking screenshots"""
        if self.visual_assertions:
            try:
                screenshot_data = self.visual_assertions.take_screenshot(selector)
                return {"success": True, "screenshot": len(screenshot_data)}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "Visual assertions not available"}
    
    async def _bridge_compare_visual(self, selector: str, baseline_path: str, threshold: float = 0.95):
        """Bridge function for visual comparison"""
        if self.visual_assertions:
            try:
                result = self.visual_assertions.assert_visual_match(selector, baseline_path, threshold)
                return {"success": True, "matches": result}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "Visual assertions not available"}
    
    async def _bridge_create_baseline(self, selector: str, baseline_path: str):
        """Bridge function for creating baselines"""
        if self.visual_assertions:
            try:
                self.visual_assertions.create_baseline(selector, baseline_path)
                return {"success": True}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "Visual assertions not available"}
    
    async def _bridge_validate_api(self, url: str, expected_status: int = 200, 
                                 headers: Optional[Dict] = None, timeout: int = 30000):
        """Bridge function for API validation"""
        if self.api_validator:
            try:
                result = self.api_validator.validate_api_response(url, expected_status, headers, timeout)
                return {"success": True, "data": result}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "API validation not available"}
    
    async def _bridge_monitor_network(self, url_pattern: str):
        """Bridge function for network monitoring"""
        if self.api_validator:
            try:
                responses = self.api_validator.monitor_network_calls(url_pattern)
                return {"success": True, "responses": len(responses)}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "API validation not available"}
    
    async def _bridge_check_response_time(self, url: str, max_time_ms: int, headers: Optional[Dict] = None):
        """Bridge function for response time validation"""
        if self.api_validator:
            try:
                result = self.api_validator.validate_response_time(url, max_time_ms, headers)
                return {"success": True, "within_limit": result}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "API validation not available"}
    
    async def _bridge_load_csv(self, file_path: str, encoding: str = 'utf-8', delimiter: str = ','):
        """Bridge function for loading CSV data"""
        if self.csv_loader:
            try:
                data = self.csv_loader.load_csv(file_path, encoding, delimiter)
                return {"success": True, "data": data}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "CSV loader not available"}
    
    async def _bridge_save_csv(self, data, file_path: str, encoding: str = 'utf-8', delimiter: str = ','):
        """Bridge function for saving CSV data"""
        if self.csv_loader:
            try:
                self.csv_loader.save_csv(data, file_path, encoding, delimiter)
                return {"success": True}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "CSV loader not available"}
    
    async def _bridge_load_json(self, file_path: str, encoding: str = 'utf-8', path: Optional[str] = None):
        """Bridge function for loading JSON data"""
        if self.json_loader:
            try:
                data = self.json_loader.load_json(file_path, encoding, path)
                return {"success": True, "data": data}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "JSON loader not available"}
    
    async def _bridge_save_json(self, data, file_path: str, encoding: str = 'utf-8', indent: int = 2):
        """Bridge function for saving JSON data"""
        if self.json_loader:
            try:
                self.json_loader.save_json(data, file_path, encoding, indent)
                return {"success": True}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "JSON loader not available"}
    
    async def _bridge_generate_users(self, count: int, include_fields: Optional[list] = None):
        """Bridge function for generating user data"""
        if self.data_generator:
            try:
                users = self.data_generator.generate_users(count, include_fields)
                return {"success": True, "data": users}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "Data generator not available"}
    
    async def _bridge_generate_sequence(self, start: int = 1, count: int = 10, 
                                      step: int = 1, format_string: Optional[str] = None):
        """Bridge function for generating sequence data"""
        if self.data_generator:
            try:
                sequence = self.data_generator.generate_sequence(start, count, step, format_string)
                return {"success": True, "data": sequence}
            except Exception as e:
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "Data generator not available"}
    
    # Utility Bridge Functions
    async def _bridge_log(self, message: str, level: str = 'info'):
        """Bridge function for logging"""
        getattr(self.logger, level, self.logger.info)(f"JS: {message}")
        return {"success": True}
    
    async def _bridge_wait_for(self, selector: str, state: str = 'visible', timeout: int = 30000):
        """Bridge function for waiting"""
        try:
            await self.page.wait_for_selector(selector, state=state, timeout=timeout)
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _bridge_click(self, selector: str, options: Optional[Dict] = None):
        """Bridge function for clicking"""
        try:
            await self.page.click(selector, **(options or {}))
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _bridge_fill(self, selector: str, value: str, options: Optional[Dict] = None):
        """Bridge function for filling inputs"""
        try:
            await self.page.fill(selector, value, **(options or {}))
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}