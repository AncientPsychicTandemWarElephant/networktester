import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { useAccessibility } from '../useAccessibility';

// Mock DOM APIs
const mockAddEventListener = vi.fn();
const mockRemoveEventListener = vi.fn();
const mockQuerySelector = vi.fn();
const mockGetElementsByTagName = vi.fn();
const mockGetComputedStyle = vi.fn();

Object.defineProperty(window, 'addEventListener', { value: mockAddEventListener });
Object.defineProperty(window, 'removeEventListener', { value: mockRemoveEventListener });
Object.defineProperty(document, 'querySelector', { value: mockQuerySelector });
Object.defineProperty(document, 'getElementsByTagName', { value: mockGetElementsByTagName });
Object.defineProperty(window, 'getComputedStyle', { value: mockGetComputedStyle });

// Mock localStorage
const mockLocalStorage = {
  getItem: vi.fn(),
  setItem: vi.fn(),
  removeItem: vi.fn(),
};
Object.defineProperty(window, 'localStorage', { value: mockLocalStorage });

// Mock matchMedia
const mockMatchMedia = vi.fn();
Object.defineProperty(window, 'matchMedia', { value: mockMatchMedia });

// Mock screen reader APIs
const mockSpeechSynthesis = {
  speak: vi.fn(),
  cancel: vi.fn(),
  getVoices: vi.fn(() => []),
  pause: vi.fn(),
  resume: vi.fn(),
};
Object.defineProperty(window, 'speechSynthesis', { value: mockSpeechSynthesis });

// Mock intersection observer
const mockIntersectionObserver = vi.fn();
Object.defineProperty(global, 'IntersectionObserver', { value: mockIntersectionObserver });

describe('useAccessibility', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockLocalStorage.getItem.mockReturnValue(null);
    mockMatchMedia.mockReturnValue({
      matches: false,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
    });
  });

  afterEach(() => {
    vi.resetAllMocks();
  });

  describe('Initialization', () => {
    it('should initialize with default accessibility settings', () => {
      const { result } = renderHook(() => useAccessibility());

      expect(result.current.settings).toEqual({
        highContrast: false,
        reducedMotion: false,
        fontSize: 'medium',
        screenReaderEnabled: false,
        keyboardNavigation: true,
        focusVisible: true,
        announcements: true,
      });
    });

    it('should load settings from localStorage', () => {
      const savedSettings = {
        highContrast: true,
        reducedMotion: true,
        fontSize: 'large',
      };
      mockLocalStorage.getItem.mockReturnValue(JSON.stringify(savedSettings));

      const { result } = renderHook(() => useAccessibility());

      expect(result.current.settings.highContrast).toBe(true);
      expect(result.current.settings.reducedMotion).toBe(true);
      expect(result.current.settings.fontSize).toBe('large');
    });

    it('should detect system preferences on mount', () => {
      mockMatchMedia.mockImplementation((query) => ({
        matches: query.includes('prefers-reduced-motion'),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
      }));

      const { result } = renderHook(() => useAccessibility({ detectSystemPreferences: true }));

      expect(result.current.settings.reducedMotion).toBe(true);
    });

    it('should setup keyboard event listeners on mount', () => {
      renderHook(() => useAccessibility());

      expect(mockAddEventListener).toHaveBeenCalledWith('keydown', expect.any(Function));
      expect(mockAddEventListener).toHaveBeenCalledWith('keyup', expect.any(Function));
    });
  });

  describe('WCAG Compliance Features', () => {
    it('should validate color contrast ratios', () => {
      mockGetComputedStyle.mockReturnValue({
        backgroundColor: 'rgb(255, 255, 255)',
        color: 'rgb(0, 0, 0)',
      });

      const { result } = renderHook(() => useAccessibility());

      const contrastRatio = result.current.checkColorContrast('#ffffff', '#000000');
      expect(contrastRatio).toBeCloseTo(21, 1); // Perfect contrast
      expect(result.current.isContrastCompliant(contrastRatio, 'AA')).toBe(true);
    });

    it('should detect WCAG violations', async () => {
      const mockElement = {
        tagName: 'IMG',
        getAttribute: vi.fn().mockReturnValue(null), // No alt text
        textContent: '',
      };
      mockGetElementsByTagName.mockReturnValue([mockElement]);

      const { result } = renderHook(() => useAccessibility());

      await act(async () => {
        const violations = await result.current.auditAccessibility();
        expect(violations).toContainEqual(
          expect.objectContaining({
            type: 'missing-alt-text',
            severity: 'error',
            element: mockElement,
          })
        );
      });
    });

    it('should validate heading hierarchy', () => {
      const mockHeadings = [
        { tagName: 'H1', textContent: 'Main Title' },
        { tagName: 'H3', textContent: 'Subsection' }, // Missing H2
        { tagName: 'H2', textContent: 'Section' },
      ];
      mockGetElementsByTagName.mockReturnValue(mockHeadings);

      const { result } = renderHook(() => useAccessibility());

      const violations = result.current.validateHeadingHierarchy();
      expect(violations).toContainEqual(
        expect.objectContaining({
          type: 'heading-hierarchy',
          message: 'Heading levels should not be skipped',
        })
      );
    });

    it('should check for proper ARIA labels', () => {
      const mockButton = {
        tagName: 'BUTTON',
        getAttribute: vi.fn((attr) => {
          if (attr === 'aria-label') return null;
          if (attr === 'aria-labelledby') return null;
          return null;
        }),
        textContent: '',
      };
      mockQuerySelector.mockReturnValue(mockButton);

      const { result } = renderHook(() => useAccessibility());

      const hasProperLabel = result.current.checkAriaLabels(mockButton);
      expect(hasProperLabel).toBe(false);
    });

    it('should validate focus management', () => {
      const mockFocusableElements = [
        { tabIndex: -1, getAttribute: vi.fn(() => null) },
        { tabIndex: 0, getAttribute: vi.fn(() => null) },
        { tabIndex: 1, getAttribute: vi.fn(() => null) }, // Should be avoided
      ];

      const { result } = renderHook(() => useAccessibility());

      const issues = result.current.validateFocusManagement(mockFocusableElements);
      expect(issues).toContainEqual(
        expect.objectContaining({
          type: 'positive-tabindex',
          message: 'Avoid positive tabindex values',
        })
      );
    });
  });

  describe('Screen Reader Support', () => {
    it('should detect screen reader presence', () => {
      // Mock screen reader detection
      Object.defineProperty(navigator, 'userAgent', {
        value: 'JAWS/2021',
        configurable: true,
      });

      const { result } = renderHook(() => useAccessibility());

      expect(result.current.screenReader.isActive).toBe(true);
      expect(result.current.screenReader.type).toBe('JAWS');
    });

    it('should announce messages to screen readers', () => {
      const { result } = renderHook(() => useAccessibility());

      act(() => {
        result.current.announceToScreenReader('Test announcement', 'polite');
      });

      // Check if live region was created and updated
      expect(mockQuerySelector).toHaveBeenCalledWith('[aria-live="polite"]');
    });

    it('should create and manage live regions', () => {
      const mockLiveRegion = {
        setAttribute: vi.fn(),
        textContent: '',
        style: {},
      };
      const mockCreateElement = vi.fn(() => mockLiveRegion);
      Object.defineProperty(document, 'createElement', { value: mockCreateElement });

      const { result } = renderHook(() => useAccessibility());

      act(() => {
        result.current.createLiveRegion('assertive');
      });

      expect(mockCreateElement).toHaveBeenCalledWith('div');
      expect(mockLiveRegion.setAttribute).toHaveBeenCalledWith('aria-live', 'assertive');
    });

    it('should handle speech synthesis', () => {
      const { result } = renderHook(() => useAccessibility());

      act(() => {
        result.current.speak('Hello world', { rate: 1.2, pitch: 1.0 });
      });

      expect(mockSpeechSynthesis.speak).toHaveBeenCalled();
    });

    it('should manage speech synthesis queue', () => {
      const { result } = renderHook(() => useAccessibility());

      act(() => {
        result.current.speak('First message');
        result.current.speak('Second message');
        result.current.speak('Third message');
      });

      // Should queue messages and manage them properly
      expect(result.current.speechQueue.length).toBeGreaterThan(0);

      act(() => {
        result.current.clearSpeechQueue();
      });

      expect(mockSpeechSynthesis.cancel).toHaveBeenCalled();
      expect(result.current.speechQueue.length).toBe(0);
    });
  });

  describe('Keyboard Navigation', () => {
    it('should handle Tab navigation correctly', () => {
      const { result } = renderHook(() => useAccessibility());
      const mockEvent = new KeyboardEvent('keydown', { key: 'Tab' });

      act(() => {
        // Simulate tab key press
        window.dispatchEvent(mockEvent);
      });

      expect(result.current.keyboardNavigation.lastKey).toBe('Tab');
      expect(result.current.keyboardNavigation.isNavigatingWithKeyboard).toBe(true);
    });

    it('should manage focus trap correctly', () => {
      const mockFocusableElements = [
        { focus: vi.fn(), tabIndex: 0 },
        { focus: vi.fn(), tabIndex: 0 },
        { focus: vi.fn(), tabIndex: 0 },
      ];

      const { result } = renderHook(() => useAccessibility());

      act(() => {
        result.current.enableFocusTrap(mockFocusableElements);
      });

      // Simulate Tab on last element - should cycle to first
      act(() => {
        result.current.handleFocusTrap(mockFocusableElements[2], 'Tab', false);
      });

      expect(mockFocusableElements[0].focus).toHaveBeenCalled();
    });

    it('should handle escape key to close modals', () => {
      const onEscape = vi.fn();
      const { result } = renderHook(() => useAccessibility({ onEscape }));

      const mockEvent = new KeyboardEvent('keydown', { key: 'Escape' });

      act(() => {
        window.dispatchEvent(mockEvent);
      });

      expect(onEscape).toHaveBeenCalled();
    });

    it('should provide keyboard shortcuts', () => {
      const shortcuts = {
        'ctrl+k': vi.fn(),
        'alt+m': vi.fn(),
      };

      const { result } = renderHook(() => useAccessibility({ shortcuts }));

      const mockEvent = new KeyboardEvent('keydown', {
        key: 'k',
        ctrlKey: true,
      });

      act(() => {
        window.dispatchEvent(mockEvent);
      });

      expect(shortcuts['ctrl+k']).toHaveBeenCalled();
    });

    it('should skip to main content', () => {
      const mockMainElement = { focus: vi.fn() };
      mockQuerySelector.mockReturnValue(mockMainElement);

      const { result } = renderHook(() => useAccessibility());

      act(() => {
        result.current.skipToMainContent();
      });

      expect(mockQuerySelector).toHaveBeenCalledWith('main, [role="main"], #main-content');
      expect(mockMainElement.focus).toHaveBeenCalled();
    });
  });

  describe('High Contrast Mode', () => {
    it('should toggle high contrast mode', () => {
      const { result } = renderHook(() => useAccessibility());

      act(() => {
        result.current.toggleHighContrast();
      });

      expect(result.current.settings.highContrast).toBe(true);
      expect(mockLocalStorage.setItem).toHaveBeenCalledWith(
        'accessibility-settings',
        expect.stringContaining('"highContrast":true')
      );
    });

    it('should apply high contrast styles', () => {
      const mockDocumentElement = {
        classList: {
          add: vi.fn(),
          remove: vi.fn(),
        },
      };
      Object.defineProperty(document, 'documentElement', {
        value: mockDocumentElement,
      });

      const { result } = renderHook(() => useAccessibility());

      act(() => {
        result.current.toggleHighContrast();
      });

      expect(mockDocumentElement.classList.add).toHaveBeenCalledWith('high-contrast');
    });

    it('should detect system high contrast preference', () => {
      mockMatchMedia.mockImplementation((query) => ({
        matches: query.includes('prefers-contrast: high'),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
      }));

      const { result } = renderHook(() => useAccessibility({ detectSystemPreferences: true }));

      expect(result.current.settings.highContrast).toBe(true);
    });
  });

  describe('Reduced Motion Preferences', () => {
    it('should respect reduced motion preference', () => {
      mockMatchMedia.mockImplementation((query) => ({
        matches: query.includes('prefers-reduced-motion'),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
      }));

      const { result } = renderHook(() => useAccessibility({ detectSystemPreferences: true }));

      expect(result.current.settings.reducedMotion).toBe(true);
    });

    it('should toggle reduced motion setting', () => {
      const { result } = renderHook(() => useAccessibility());

      act(() => {
        result.current.toggleReducedMotion();
      });

      expect(result.current.settings.reducedMotion).toBe(true);
    });

    it('should disable animations when reduced motion is enabled', () => {
      const { result } = renderHook(() => useAccessibility());

      act(() => {
        result.current.updateSetting('reducedMotion', true);
      });

      const shouldAnimate = result.current.shouldEnableAnimations();
      expect(shouldAnimate).toBe(false);
    });

    it('should provide safe animation utilities', () => {
      const { result } = renderHook(() => useAccessibility());

      act(() => {
        result.current.updateSetting('reducedMotion', true);
      });

      const animationDuration = result.current.getAnimationDuration(1000);
      expect(animationDuration).toBe(0); // Should be 0 when reduced motion is enabled
    });
  });

  describe('Font Size and Text Scaling', () => {
    it('should update font size setting', () => {
      const { result } = renderHook(() => useAccessibility());

      act(() => {
        result.current.updateFontSize('large');
      });

      expect(result.current.settings.fontSize).toBe('large');
    });

    it('should apply font size to document', () => {
      const mockDocumentElement = {
        style: {},
        classList: {
          add: vi.fn(),
          remove: vi.fn(),
        },
      };
      Object.defineProperty(document, 'documentElement', {
        value: mockDocumentElement,
      });

      const { result } = renderHook(() => useAccessibility());

      act(() => {
        result.current.updateFontSize('x-large');
      });

      expect(mockDocumentElement.classList.add).toHaveBeenCalledWith('font-size-x-large');
    });

    it('should provide zoom functionality', () => {
      const mockDocumentElement = {
        style: {},
      };
      Object.defineProperty(document, 'documentElement', {
        value: mockDocumentElement,
      });

      const { result } = renderHook(() => useAccessibility());

      act(() => {
        result.current.setZoomLevel(1.25);
      });

      expect(result.current.zoomLevel).toBe(1.25);
    });
  });

  describe('Focus Management', () => {
    it('should track focus changes', () => {
      const { result } = renderHook(() => useAccessibility());
      const mockElement = { id: 'test-element' };

      act(() => {
        // Simulate focus event
        const focusEvent = new FocusEvent('focus');
        Object.defineProperty(focusEvent, 'target', { value: mockElement });
        window.dispatchEvent(focusEvent);
      });

      expect(result.current.focusHistory).toContain(mockElement);
    });

    it('should restore previous focus', () => {
      const mockElement1 = { focus: vi.fn(), id: 'element-1' };
      const mockElement2 = { focus: vi.fn(), id: 'element-2' };

      const { result } = renderHook(() => useAccessibility());

      act(() => {
        result.current.storeFocus(mockElement1);
        result.current.storeFocus(mockElement2);
        result.current.restorePreviousFocus();
      });

      expect(mockElement1.focus).toHaveBeenCalled();
    });

    it('should make elements focusable', () => {
      const mockElement = {
        setAttribute: vi.fn(),
        getAttribute: vi.fn(() => null),
        focus: vi.fn(),
      };

      const { result } = renderHook(() => useAccessibility());

      act(() => {
        result.current.makeFocusable(mockElement);
      });

      expect(mockElement.setAttribute).toHaveBeenCalledWith('tabindex', '0');
    });

    it('should provide focus visible utilities', () => {
      const { result } = renderHook(() => useAccessibility());

      act(() => {
        result.current.updateSetting('focusVisible', true);
      });

      expect(result.current.isFocusVisible()).toBe(true);
    });
  });

  describe('Cleanup and Memory Management', () => {
    it('should cleanup event listeners on unmount', () => {
      const { unmount } = renderHook(() => useAccessibility());

      unmount();

      expect(mockRemoveEventListener).toHaveBeenCalledWith('keydown', expect.any(Function));
      expect(mockRemoveEventListener).toHaveBeenCalledWith('keyup', expect.any(Function));
    });

    it('should disconnect intersection observers', () => {
      const mockObserver = {
        observe: vi.fn(),
        disconnect: vi.fn(),
      };
      mockIntersectionObserver.mockReturnValue(mockObserver);

      const { unmount } = renderHook(() => useAccessibility({ trackFocus: true }));

      unmount();

      expect(mockObserver.disconnect).toHaveBeenCalled();
    });

    it('should cleanup media query listeners', () => {
      const mockMediaQuery = {
        matches: false,
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
      };
      mockMatchMedia.mockReturnValue(mockMediaQuery);

      const { unmount } = renderHook(() => useAccessibility({ detectSystemPreferences: true }));

      unmount();

      expect(mockMediaQuery.removeEventListener).toHaveBeenCalled();
    });

    it('should clear speech synthesis on unmount', () => {
      const { unmount } = renderHook(() => useAccessibility());

      unmount();

      expect(mockSpeechSynthesis.cancel).toHaveBeenCalled();
    });
  });

  describe('Integration and Compatibility', () => {
    it('should work with React Suspense', async () => {
      const { result } = renderHook(() => useAccessibility());

      await act(async () => {
        await result.current.auditAccessibility();
      });

      expect(result.current.auditResults).toBeDefined();
    });

    it('should provide accessibility context', () => {
      const { result } = renderHook(() => useAccessibility());

      expect(result.current.context).toEqual({
        settings: result.current.settings,
        capabilities: {
          speechSynthesis: true,
          intersectionObserver: true,
          mediaQueries: true,
        },
        userAgent: expect.any(String),
      });
    });

    it('should handle unsupported browsers gracefully', () => {
      // Mock missing APIs
      delete (global as any).IntersectionObserver;
      delete (window as any).speechSynthesis;

      const { result } = renderHook(() => useAccessibility());

      expect(result.current.capabilities.intersectionObserver).toBe(false);
      expect(result.current.capabilities.speechSynthesis).toBe(false);
      expect(() => result.current.speak('test')).not.toThrow();
    });
  });

  describe('Performance and Optimization', () => {
    it('should debounce frequent accessibility checks', async () => {
      vi.useFakeTimers();
      const { result } = renderHook(() => useAccessibility());

      // Trigger multiple checks rapidly
      act(() => {
        for (let i = 0; i < 5; i++) {
          result.current.scheduleAccessibilityCheck();
        }
      });

      act(() => {
        vi.advanceTimersByTime(300); // Default debounce time
      });

      // Should only run once despite multiple calls
      expect(result.current.isAuditRunning).toBe(false);
      vi.useRealTimers();
    });

    it('should cache audit results', async () => {
      const { result } = renderHook(() => useAccessibility());

      await act(async () => {
        await result.current.auditAccessibility();
        await result.current.auditAccessibility(); // Second call should use cache
      });

      expect(result.current.auditResults?.cached).toBe(true);
    });

    it('should lazy load accessibility features', async () => {
      const { result } = renderHook(() => useAccessibility({ lazyLoad: true }));

      expect(result.current.isLoaded).toBe(false);

      await act(async () => {
        await result.current.loadAccessibilityFeatures();
      });

      expect(result.current.isLoaded).toBe(true);
    });
  });
});