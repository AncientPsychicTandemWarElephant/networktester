"""
JavaScript Security Sandbox for WinTestLab v6.0.8+
Validates custom JavaScript for safe execution in browser context
"""

import re
import ast
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from dataclasses import dataclass

@dataclass
class SecurityViolation:
    """Represents a security policy violation"""
    pattern: str
    match: str
    severity: str
    description: str
    line_number: Optional[int] = None

class JavaScriptSandbox:
    """Security validation for custom JavaScript execution"""
    
    # Security patterns to block
    BLOCKED_PATTERNS = [
        # Code execution
        (r'eval\s*\(', 'CRITICAL', 'eval() function calls are prohibited'),
        (r'Function\s*\(', 'CRITICAL', 'Function constructor is prohibited'),
        (r'new\s+Function', 'CRITICAL', 'Function constructor via new is prohibited'),
        (r'setTimeout\s*\(.*eval', 'CRITICAL', 'eval in setTimeout is prohibited'),
        (r'setInterval\s*\(.*eval', 'CRITICAL', 'eval in setInterval is prohibited'),
        
        # External requests
        (r'fetch\s*\(', 'HIGH', 'fetch() API calls are prohibited'),
        (r'XMLHttpRequest', 'HIGH', 'XMLHttpRequest usage is prohibited'),
        (r'\.send\s*\(', 'HIGH', 'Network send operations are prohibited'),
        (r'WebSocket', 'HIGH', 'WebSocket connections are prohibited'),
        (r'EventSource', 'HIGH', 'Server-Sent Events are prohibited'),
        
        # Navigation and location manipulation
        (r'window\.location\s*=', 'HIGH', 'Location assignment is prohibited'),
        (r'location\.href\s*=', 'HIGH', 'href assignment is prohibited'),
        (r'location\.replace', 'HIGH', 'Location replacement is prohibited'),
        (r'history\.pushState', 'MEDIUM', 'History manipulation may be restricted'),
        (r'window\.open', 'HIGH', 'Opening new windows is prohibited'),
        
        # DOM manipulation that could be dangerous
        (r'document\.write', 'HIGH', 'document.write is prohibited'),
        (r'innerHTML\s*=.*<script', 'CRITICAL', 'Script injection via innerHTML is prohibited'),
        (r'outerHTML\s*=.*<script', 'CRITICAL', 'Script injection via outerHTML is prohibited'),
        (r'insertAdjacentHTML.*<script', 'CRITICAL', 'Script injection via insertAdjacentHTML is prohibited'),
        
        # File and storage access
        (r'localStorage', 'MEDIUM', 'localStorage access may be restricted'),
        (r'sessionStorage', 'MEDIUM', 'sessionStorage access may be restricted'),
        (r'IndexedDB', 'MEDIUM', 'IndexedDB access may be restricted'),
        (r'FileReader', 'HIGH', 'File reading operations are prohibited'),
        
        # Node.js specific (if somehow accessible)
        (r'require\s*\(', 'CRITICAL', 'Node.js require() is prohibited'),
        (r'import\s+.*from', 'MEDIUM', 'ES6 imports may be restricted'),
        (r'process\.', 'CRITICAL', 'Process access is prohibited'),
        (r'global\.', 'HIGH', 'Global object access is prohibited'),
        (r'Buffer\s*\(', 'HIGH', 'Buffer operations are prohibited'),
        
        # Infinite loops and resource exhaustion
        (r'while\s*\(\s*true\s*\)', 'HIGH', 'Infinite while loops are prohibited'),
        (r'for\s*\(\s*;\s*;\s*\)', 'HIGH', 'Infinite for loops are prohibited'),
        (r'setInterval\s*\([^,]*,\s*[0-9]{1,2}\s*\)', 'MEDIUM', 'High-frequency intervals may cause performance issues'),
        
        # Debugging and inspection
        (r'debugger\s*;', 'LOW', 'Debugger statements should be removed for production'),
        (r'console\.trace', 'LOW', 'Console tracing may expose sensitive information'),
        
        # Prototype pollution attempts
        (r'__proto__', 'MEDIUM', 'Prototype manipulation may be restricted'),
        (r'constructor\.prototype', 'MEDIUM', 'Prototype manipulation may be restricted'),
        (r'Object\.prototype', 'HIGH', 'Object prototype modification is prohibited'),
    ]
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize JavaScript sandbox with configuration"""
        self.config = config or {}
        self.logger = logging.getLogger('WinTestLab.JSSandbox')
        
        # Configurable security levels
        self.security_level = self.config.get('security_level', 'HIGH')  # LOW, MEDIUM, HIGH, CRITICAL
        self.allow_dom_manipulation = self.config.get('allow_dom_manipulation', True)
        self.allow_console_access = self.config.get('allow_console_access', True)
        self.allow_storage_access = self.config.get('allow_storage_access', False)
        self.max_script_length = self.config.get('max_script_length', 10000)  # characters
        
    def validate_script(self, script: str) -> Dict[str, Any]:
        """
        Validate JavaScript script for security compliance
        
        Returns:
            dict: {
                'valid': bool,
                'violations': List[SecurityViolation],
                'warnings': List[str],
                'security_score': float  # 0-100, higher is safer
            }
        """
        violations = []
        warnings = []
        
        # Basic length check
        if len(script) > self.max_script_length:
            violations.append(SecurityViolation(
                pattern='script_length',
                match=f'{len(script)} characters',
                severity='HIGH',
                description=f'Script exceeds maximum length of {self.max_script_length} characters'
            ))
        
        # Check for blocked patterns
        for pattern, severity, description in self.BLOCKED_PATTERNS:
            matches = list(re.finditer(pattern, script, re.IGNORECASE | re.MULTILINE))
            for match in matches:
                # Calculate line number
                line_num = script[:match.start()].count('\n') + 1
                
                violation = SecurityViolation(
                    pattern=pattern,
                    match=match.group(0),
                    severity=severity,
                    description=description,
                    line_number=line_num
                )
                
                # Apply security level filtering
                if self._should_block_violation(violation):
                    violations.append(violation)
                else:
                    warnings.append(f"Line {line_num}: {description} (allowed by current security level)")
        
        # Syntax validation
        syntax_valid, syntax_error = self._validate_javascript_syntax(script)
        if not syntax_valid:
            violations.append(SecurityViolation(
                pattern='syntax_error',
                match=syntax_error,
                severity='HIGH',
                description=f'JavaScript syntax error: {syntax_error}'
            ))
        
        # Calculate security score
        security_score = self._calculate_security_score(script, violations, warnings)
        
        # Determine overall validity
        critical_violations = [v for v in violations if v.severity == 'CRITICAL']
        high_violations = [v for v in violations if v.severity == 'HIGH']
        
        is_valid = (len(critical_violations) == 0 and 
                   (self.security_level != 'HIGH' or len(high_violations) == 0))
        
        result = {
            'valid': is_valid,
            'violations': violations,
            'warnings': warnings,
            'security_score': security_score,
            'syntax_valid': syntax_valid,
            'script_length': len(script),
            'validation_timestamp': datetime.now().isoformat()
        }
        
        self.logger.info(f"Script validation complete: valid={is_valid}, "
                        f"violations={len(violations)}, score={security_score:.1f}")
        
        return result
    
    def _should_block_violation(self, violation: SecurityViolation) -> bool:
        """Determine if violation should block script based on security level"""
        severity_levels = {'LOW': 1, 'MEDIUM': 2, 'HIGH': 3, 'CRITICAL': 4}
        config_level = severity_levels.get(self.security_level, 3)
        violation_level = severity_levels.get(violation.severity, 4)
        
        return violation_level >= config_level
    
    def _validate_javascript_syntax(self, script: str) -> tuple[bool, Optional[str]]:
        """
        Validate JavaScript syntax using basic heuristics
        Note: This is a simplified check. For production, consider using a proper JS parser.
        """
        try:
            # Basic bracket matching
            brackets = {'(': ')', '[': ']', '{': '}'}
            stack = []
            
            in_string = False
            string_char = None
            in_comment = False
            i = 0
            
            while i < len(script):
                char = script[i]
                
                # Handle string literals
                if char in ['"', "'", '`'] and not in_comment:
                    if not in_string:
                        in_string = True
                        string_char = char
                    elif char == string_char:
                        # Check for escape character
                        if i > 0 and script[i-1] != '\\':
                            in_string = False
                            string_char = None
                
                # Handle comments
                elif char == '/' and i + 1 < len(script) and not in_string:
                    if script[i + 1] == '/':
                        # Single line comment - skip to end of line
                        while i < len(script) and script[i] != '\n':
                            i += 1
                        continue
                    elif script[i + 1] == '*':
                        # Multi-line comment
                        i += 2
                        while i + 1 < len(script):
                            if script[i] == '*' and script[i + 1] == '/':
                                i += 2
                                break
                            i += 1
                        continue
                
                # Handle brackets (only outside strings and comments)
                elif not in_string and not in_comment:
                    if char in brackets:
                        stack.append(char)
                    elif char in brackets.values():
                        if not stack:
                            return False, f"Unexpected closing bracket '{char}'"
                        last_open = stack.pop()
                        if brackets[last_open] != char:
                            return False, f"Mismatched brackets: '{last_open}' and '{char}'"
                
                i += 1
            
            # Check for unclosed brackets
            if stack:
                return False, f"Unclosed bracket: '{stack[-1]}'"
            
            return True, None
            
        except Exception as e:
            return False, f"Syntax validation error: {str(e)}"
    
    def _calculate_security_score(self, script: str, violations: List[SecurityViolation], 
                                 warnings: List[str]) -> float:
        """Calculate security score (0-100, higher is better)"""
        base_score = 100.0
        
        # Deduct points for violations
        for violation in violations:
            if violation.severity == 'CRITICAL':
                base_score -= 25
            elif violation.severity == 'HIGH':
                base_score -= 15
            elif violation.severity == 'MEDIUM':
                base_score -= 8
            elif violation.severity == 'LOW':
                base_score -= 3
        
        # Deduct points for warnings
        base_score -= len(warnings) * 2
        
        # Deduct points for script length (complexity penalty)
        if len(script) > 5000:
            base_score -= (len(script) - 5000) / 1000  # 1 point per 1000 extra characters
        
        # Bonus points for good practices
        if 'try {' in script and 'catch' in script:
            base_score += 5  # Error handling
        
        if script.count('\n') / max(len(script), 1) > 0.05:  # Well-formatted
            base_score += 3
        
        return max(0.0, min(100.0, base_score))
    
    def get_safe_script_template(self) -> str:
        """Return a template for safe script structure"""
        return '''
// Safe JavaScript Template for WinTestLab
(function() {
    try {
        // Your code here
        const result = {
            // Return your analysis results
            pageTitle: document.title,
            timestamp: new Date().toISOString(),
            // Add more properties as needed
        };
        
        return result;
    } catch (error) {
        return {
            error: error.message,
            timestamp: new Date().toISOString()
        };
    }
})();
'''.strip()
    
    def sanitize_script(self, script: str) -> str:
        """Apply basic sanitization to script (removing obvious issues)"""
        # Remove debugger statements
        script = re.sub(r'debugger\s*;?', '', script, flags=re.IGNORECASE)
        
        # Remove console.trace calls
        script = re.sub(r'console\.trace\s*\([^)]*\)\s*;?', '', script, flags=re.IGNORECASE)
        
        # Wrap in try-catch if not already wrapped
        if 'try' not in script or 'catch' not in script:
            script = f'''
try {{
    {script}
}} catch (error) {{
    return {{ error: error.message, timestamp: new Date().toISOString() }};
}}
'''.strip()
        
        return script

# Configuration presets for different security levels
SECURITY_PRESETS = {
    'DEVELOPMENT': {
        'security_level': 'MEDIUM',
        'allow_dom_manipulation': True,
        'allow_console_access': True,
        'allow_storage_access': True,
        'max_script_length': 20000
    },
    'TESTING': {
        'security_level': 'HIGH',
        'allow_dom_manipulation': True,
        'allow_console_access': True,
        'allow_storage_access': False,
        'max_script_length': 15000
    },
    'PRODUCTION': {
        'security_level': 'CRITICAL',
        'allow_dom_manipulation': False,
        'allow_console_access': False,
        'allow_storage_access': False,
        'max_script_length': 10000
    }
}