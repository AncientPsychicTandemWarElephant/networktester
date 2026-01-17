"""
DOM state capture for browser testing.
Captures HTML snapshots, form values, and element states.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional


class DOMCapture:
    """Captures DOM state at key points during testing."""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """Initialize DOM capture."""
        self.logger = logger or logging.getLogger(__name__)
        self.snapshots: List[Dict[str, Any]] = []
        
    async def capture_snapshot(self, page, action_name: str = "snapshot") -> Dict[str, Any]:
        """
        Capture comprehensive DOM snapshot.
        
        Args:
            page: Playwright page object
            action_name: Name of the action for context
            
        Returns:
            Dictionary containing DOM data
        """
        self.logger.info(f"Capturing DOM snapshot for action: {action_name}")
        
        try:
            # Basic page data
            snapshot = {
                'action': action_name,
                'timestamp': datetime.now().isoformat(),
                'url': page.url,
                'title': await page.title(),
                'viewport': await page.viewport_size,
                
                # Full HTML content
                'html': await page.content(),
                
                # Form data
                'forms': await self._capture_form_data(page),
                
                # Active element
                'active_element': await self._get_active_element(page),
                
                # Scroll position
                'scroll_position': await page.evaluate('() => ({ x: window.scrollX, y: window.scrollY })'),
                
                # Document ready state
                'ready_state': await page.evaluate('() => document.readyState'),
                
                # Meta information
                'meta': await self._capture_meta_info(page),
                
                # Local storage snapshot
                'local_storage': await self._capture_local_storage(page),
                
                # Session storage snapshot
                'session_storage': await self._capture_session_storage(page)
            }
            
            # Capture computed styles for key elements
            snapshot['key_elements'] = await self._capture_key_elements(page)
            
            self.snapshots.append(snapshot)
            return snapshot
            
        except Exception as e:
            self.logger.error(f"Error capturing DOM snapshot: {e}")
            return {'error': str(e), 'action': action_name}
            
    async def _capture_form_data(self, page) -> List[Dict[str, Any]]:
        """Capture all form data on the page."""
        return await page.evaluate('''() => {
            const forms = Array.from(document.forms);
            return forms.map(form => {
                const formData = {};
                const elements = Array.from(form.elements);
                
                elements.forEach(element => {
                    if (element.name) {
                        if (element.type === 'checkbox' || element.type === 'radio') {
                            formData[element.name] = element.checked;
                        } else if (element.type === 'select-multiple') {
                            formData[element.name] = Array.from(element.selectedOptions)
                                .map(option => option.value);
                        } else {
                            formData[element.name] = element.value;
                        }
                    }
                });
                
                return {
                    id: form.id,
                    name: form.name,
                    action: form.action,
                    method: form.method,
                    data: formData
                };
            });
        }''')
        
    async def _get_active_element(self, page) -> Dict[str, Any]:
        """Get information about the currently focused element."""
        return await page.evaluate('''() => {
            const active = document.activeElement;
            if (!active) return null;
            
            return {
                tagName: active.tagName,
                id: active.id,
                className: active.className,
                name: active.name || null,
                type: active.type || null,
                value: active.value || null,
                selector: active.id ? `#${active.id}` : 
                          active.className ? `.${active.className.split(' ')[0]}` :
                          active.tagName.toLowerCase()
            };
        }''')
        
    async def _capture_meta_info(self, page) -> Dict[str, Any]:
        """Capture meta information from the page."""
        return await page.evaluate('''() => {
            const metas = Array.from(document.getElementsByTagName('meta'));
            const metaInfo = {};
            
            metas.forEach(meta => {
                const name = meta.name || meta.property || meta.httpEquiv;
                if (name) {
                    metaInfo[name] = meta.content;
                }
            });
            
            return {
                description: metaInfo.description || '',
                keywords: metaInfo.keywords || '',
                viewport: metaInfo.viewport || '',
                charset: document.characterSet,
                ...metaInfo
            };
        }''')
        
    async def _capture_local_storage(self, page) -> Dict[str, str]:
        """Capture local storage data."""
        try:
            return await page.evaluate('() => Object.fromEntries(Object.entries(localStorage))')
        except:
            return {}
            
    async def _capture_session_storage(self, page) -> Dict[str, str]:
        """Capture session storage data."""
        try:
            return await page.evaluate('() => Object.fromEntries(Object.entries(sessionStorage))')
        except:
            return {}
            
    async def _capture_key_elements(self, page) -> List[Dict[str, Any]]:
        """Capture information about key UI elements."""
        return await page.evaluate('''() => {
            const selectors = [
                'header', 'nav', 'main', 'footer',
                '[role="navigation"]', '[role="main"]',
                'form', 'button[type="submit"]',
                '.error', '.warning', '.success',
                '[data-testid]'
            ];
            
            const elements = [];
            
            selectors.forEach(selector => {
                const els = document.querySelectorAll(selector);
                els.forEach(el => {
                    const rect = el.getBoundingClientRect();
                    const styles = window.getComputedStyle(el);
                    
                    elements.push({
                        selector: selector,
                        tagName: el.tagName,
                        id: el.id,
                        className: el.className,
                        visible: rect.width > 0 && rect.height > 0,
                        position: {
                            top: rect.top,
                            left: rect.left,
                            width: rect.width,
                            height: rect.height
                        },
                        styles: {
                            display: styles.display,
                            visibility: styles.visibility,
                            opacity: styles.opacity,
                            zIndex: styles.zIndex
                        },
                        text: el.textContent?.substring(0, 100),
                        attributes: {
                            'data-testid': el.getAttribute('data-testid'),
                            'aria-label': el.getAttribute('aria-label'),
                            'role': el.getAttribute('role')
                        }
                    });
                });
            });
            
            return elements;
        }''')
        
    def save_to_samba(self, test_id: str, samba_base: Path, local_fallback: Path) -> Dict[str, str]:
        """
        Save DOM snapshots to Samba share with local fallback.
        
        Args:
            test_id: Unique test identifier
            samba_base: Base path for Samba share
            local_fallback: Local path if Samba unavailable
            
        Returns:
            Dictionary with paths to saved files
        """
        saved_files = {}
        
        # Create test-specific directory
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        test_dir = f"{test_id}_{timestamp}"
        
        # Try Samba first
        try:
            dom_dir = samba_base / test_dir / "dom"
            dom_dir.mkdir(parents=True, exist_ok=True)
            base_path = dom_dir
            using_samba = True
        except Exception as e:
            self.logger.warning(f"Samba unavailable: {e}, using local storage")
            dom_dir = local_fallback / test_dir / "dom"
            dom_dir.mkdir(parents=True, exist_ok=True)
            base_path = dom_dir
            using_samba = False
            
        # Save each snapshot
        for i, snapshot in enumerate(self.snapshots):
            snapshot_time = snapshot.get('timestamp', '').replace(':', '-')
            action = snapshot.get('action', 'unknown').replace(' ', '_')
            
            # Save HTML
            html_file = base_path / f"{i:03d}_{action}_{snapshot_time}.html"
            with open(html_file, 'w', encoding='utf-8') as f:
                f.write(snapshot.get('html', ''))
                
            # Save snapshot metadata
            meta_file = base_path / f"{i:03d}_{action}_{snapshot_time}_meta.json"
            meta_data = {k: v for k, v in snapshot.items() if k != 'html'}
            with open(meta_file, 'w') as f:
                json.dump(meta_data, f, indent=2)
                
        saved_files['snapshot_count'] = len(self.snapshots)
        
        # Save all snapshots metadata
        all_meta_file = base_path / "all_snapshots.json"
        all_meta = [{k: v for k, v in s.items() if k != 'html'} for s in self.snapshots]
        with open(all_meta_file, 'w') as f:
            json.dump(all_meta, f, indent=2)
        saved_files['all_snapshots'] = str(all_meta_file)
        
        # Create summary
        summary_file = base_path / "dom_summary.txt"
        with open(summary_file, 'w') as f:
            f.write(f"DOM Capture Summary for Test: {test_id}\n")
            f.write(f"{'=' * 60}\n")
            f.write(f"Total Snapshots: {len(self.snapshots)}\n")
            f.write(f"Storage: {'Samba Share' if using_samba else 'Local Fallback'}\n\n")
            
            for i, snapshot in enumerate(self.snapshots):
                f.write(f"Snapshot {i + 1}:\n")
                f.write(f"  Action: {snapshot.get('action')}\n")
                f.write(f"  URL: {snapshot.get('url')}\n")
                f.write(f"  Title: {snapshot.get('title')}\n")
                f.write(f"  Forms: {len(snapshot.get('forms', []))}\n")
                f.write(f"  Timestamp: {snapshot.get('timestamp')}\n")
                f.write("-" * 40 + "\n")
                
        saved_files['summary'] = str(summary_file)
        
        self.logger.info(f"DOM snapshots saved to: {base_path}")
        return saved_files
        
    def clear(self) -> None:
        """Clear all captured DOM snapshots."""
        self.snapshots = []