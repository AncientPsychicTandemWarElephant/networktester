"""
Keyboard interaction handlers for advanced test operations
"""
import logging
from typing import List, Optional, Dict, Any, Union
import time


class KeyboardHandler:
    """Handles keyboard shortcuts, key presses, and text input"""
    
    def __init__(self, page):
        self.page = page
        self.logger = logging.getLogger(__name__)
    
    def keyboard_shortcut(self, keys: str, delay: Optional[int] = None) -> None:
        """
        Execute a keyboard shortcut
        
        Args:
            keys: Key combination (e.g., "Control+A", "Alt+Tab", "Shift+Delete")
            delay: Optional delay in milliseconds between key presses
            
        Raises:
            ValueError: If keys string is empty
        """
        if not keys:
            raise ValueError("Keys cannot be empty")
        
        self.logger.info(f"Executing keyboard shortcut: {keys}")
        
        try:
            if delay:
                self.page.keyboard.press(keys, delay=delay)
            else:
                self.page.keyboard.press(keys)
            
            self.logger.info(f"Keyboard shortcut '{keys}' executed successfully")
            
        except Exception as e:
            self.logger.error(f"Keyboard shortcut '{keys}' failed: {e}")
            raise
    
    def type_text(self, text: str, delay: Optional[int] = None, 
                  clear_first: bool = False) -> None:
        """
        Type text with optional delay between characters
        
        Args:
            text: Text to type
            delay: Delay in milliseconds between characters
            clear_first: Whether to clear existing text first (Ctrl+A, Delete)
        """
        if clear_first:
            self.keyboard_shortcut("Control+A")
            self.page.keyboard.press("Delete")
        
        self.logger.info(f"Typing text: '{text[:50]}{'...' if len(text) > 50 else ''}'")
        
        try:
            if delay:
                self.page.keyboard.type(text, delay=delay)
            else:
                self.page.keyboard.type(text)
            
            self.logger.info("Text typed successfully")
            
        except Exception as e:
            self.logger.error(f"Text typing failed: {e}")
            raise
    
    def press_key(self, key: str, modifiers: Optional[List[str]] = None) -> None:
        """
        Press a single key with optional modifiers
        
        Args:
            key: Key to press (e.g., "Enter", "Tab", "Escape", "F1")
            modifiers: List of modifier keys (e.g., ["Control", "Shift"])
        """
        if not key:
            raise ValueError("Key cannot be empty")
        
        if modifiers:
            key_combination = "+".join(modifiers + [key])
            self.keyboard_shortcut(key_combination)
        else:
            self.logger.info(f"Pressing key: {key}")
            try:
                self.page.keyboard.press(key)
                self.logger.info(f"Key '{key}' pressed successfully")
            except Exception as e:
                self.logger.error(f"Key press '{key}' failed: {e}")
                raise
    
    def hold_key(self, key: str, duration_ms: int) -> None:
        """
        Hold a key down for a specified duration
        
        Args:
            key: Key to hold
            duration_ms: Duration to hold the key in milliseconds
        """
        if not key:
            raise ValueError("Key cannot be empty")
        
        if duration_ms <= 0:
            raise ValueError("Duration must be positive")
        
        self.logger.info(f"Holding key '{key}' for {duration_ms}ms")
        
        try:
            self.page.keyboard.down(key)
            time.sleep(duration_ms / 1000.0)
            self.page.keyboard.up(key)
            
            self.logger.info(f"Key '{key}' held for {duration_ms}ms successfully")
            
        except Exception as e:
            self.logger.error(f"Holding key '{key}' failed: {e}")
            raise
    
    def key_sequence(self, keys: List[str], delay_between: int = 100) -> None:
        """
        Execute a sequence of key presses
        
        Args:
            keys: List of keys to press in sequence
            delay_between: Delay between key presses in milliseconds
        """
        if not keys:
            raise ValueError("Keys list cannot be empty")
        
        self.logger.info(f"Executing key sequence: {keys}")
        
        try:
            for i, key in enumerate(keys):
                self.page.keyboard.press(key)
                
                # Add delay between keys (except after the last one)
                if i < len(keys) - 1 and delay_between > 0:
                    time.sleep(delay_between / 1000.0)
            
            self.logger.info("Key sequence executed successfully")
            
        except Exception as e:
            self.logger.error(f"Key sequence execution failed: {e}")
            raise
    
    def paste_text(self, text: str) -> None:
        """
        Paste text using clipboard simulation
        
        Args:
            text: Text to paste
        """
        self.logger.info("Pasting text via clipboard simulation")
        
        try:
            # Clear any existing selection and paste
            self.page.evaluate(f"""
                () => {{
                    // Create a temporary textarea with the text
                    const textarea = document.createElement('textarea');
                    textarea.value = `{text}`;
                    document.body.appendChild(textarea);
                    textarea.select();
                    document.execCommand('copy');
                    document.body.removeChild(textarea);
                    
                    // Now paste using execCommand
                    document.execCommand('paste');
                }}
            """)
            
            self.logger.info("Text pasted successfully")
            
        except Exception as e:
            self.logger.error(f"Text pasting failed: {e}")
            # Fallback to typing
            self.logger.info("Falling back to typing text")
            self.type_text(text)
    
    def clear_input(self, selector: Optional[str] = None) -> None:
        """
        Clear input field using keyboard shortcuts
        
        Args:
            selector: Optional CSS selector to focus first
        """
        self.logger.info("Clearing input field")
        
        try:
            if selector:
                self.page.click(selector)
            
            # Select all and delete
            self.keyboard_shortcut("Control+A")
            self.page.keyboard.press("Delete")
            
            self.logger.info("Input field cleared successfully")
            
        except Exception as e:
            self.logger.error(f"Input field clearing failed: {e}")
            raise
    
    def insert_special_characters(self, characters: str, method: str = "alt_code") -> None:
        """
        Insert special characters using various methods
        
        Args:
            characters: Special characters to insert
            method: Method to use ("alt_code", "unicode", "direct")
        """
        self.logger.info(f"Inserting special characters using {method} method")
        
        try:
            if method == "direct":
                # Direct typing (works for most Unicode characters)
                self.type_text(characters)
            elif method == "unicode":
                # Use JavaScript to insert Unicode characters
                self.page.evaluate(f"""
                    () => {{
                        const activeElement = document.activeElement;
                        if (activeElement && (activeElement.tagName === 'INPUT' || activeElement.tagName === 'TEXTAREA')) {{
                            const start = activeElement.selectionStart;
                            const end = activeElement.selectionEnd;
                            const value = activeElement.value;
                            activeElement.value = value.slice(0, start) + `{characters}` + value.slice(end);
                            activeElement.selectionStart = activeElement.selectionEnd = start + `{characters}`.length;
                        }}
                    }}
                """)
            else:
                # Fallback to direct typing
                self.type_text(characters)
            
            self.logger.info("Special characters inserted successfully")
            
        except Exception as e:
            self.logger.error(f"Special character insertion failed: {e}")
            raise
    
    def simulate_tab_navigation(self, tab_count: int, reverse: bool = False) -> None:
        """
        Simulate tab navigation through form elements
        
        Args:
            tab_count: Number of tab presses
            reverse: Use Shift+Tab for reverse navigation
        """
        if tab_count <= 0:
            raise ValueError("Tab count must be positive")
        
        key_combination = "Shift+Tab" if reverse else "Tab"
        direction = "reverse" if reverse else "forward"
        
        self.logger.info(f"Simulating {tab_count} tab presses in {direction} direction")
        
        try:
            for _ in range(tab_count):
                self.keyboard_shortcut(key_combination)
                time.sleep(0.1)  # Small delay between tabs
            
            self.logger.info("Tab navigation completed successfully")
            
        except Exception as e:
            self.logger.error(f"Tab navigation failed: {e}")
            raise
    
    def get_modifier_state(self) -> Dict[str, bool]:
        """
        Get the current state of modifier keys
        
        Returns:
            Dictionary with modifier key states
        """
        try:
            modifier_state = self.page.evaluate("""
                () => {
                    return {
                        ctrl: false,  // Can't detect modifier state in browser
                        shift: false,
                        alt: false,
                        meta: false
                    };
                }
            """)
            return modifier_state
            
        except Exception as e:
            self.logger.error(f"Failed to get modifier state: {e}")
            return {"ctrl": False, "shift": False, "alt": False, "meta": False}