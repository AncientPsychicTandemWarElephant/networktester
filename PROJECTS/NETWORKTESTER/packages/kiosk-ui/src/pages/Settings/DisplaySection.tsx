import { useState, useEffect, useCallback } from 'react';
import type { SettingsConfig } from '../../components/Settings';
import { SliderInput } from '../../components/Settings';
import { useTheme } from '../../contexts/ThemeContext';

export interface DisplaySectionProps {
  settings: SettingsConfig;
  onUpdate: (updates: Partial<SettingsConfig>) => void;
}

// Apply brightness via CSS filter on the html element
function applyBrightness(brightness: number) {
  const value = brightness / 100;
  document.documentElement.style.filter = value < 1 ? `brightness(${value})` : '';
}

export function DisplaySection({ settings, onUpdate }: DisplaySectionProps) {
  const [isLocked, setIsLocked] = useState(false);
  const [lockCountdown, setLockCountdown] = useState(0);
  const { setTheme } = useTheme();

  // Apply brightness on mount and when it changes
  useEffect(() => {
    applyBrightness(settings.display.brightness);
  }, [settings.display.brightness]);

  const updateDisplay = (key: keyof SettingsConfig['display'], value: unknown) => {
    onUpdate({
      display: { ...settings.display, [key]: value },
    });
    // Immediately apply theme changes
    if (key === 'theme' && (value === 'dark' || value === 'light')) {
      setTheme(value);
    }
    // Immediately apply brightness changes
    if (key === 'brightness' && typeof value === 'number') {
      applyBrightness(value);
    }
  };

  const handleLockScreen = useCallback(() => {
    setIsLocked(true);
    setLockCountdown(30);
  }, []);

  useEffect(() => {
    if (!isLocked) return;

    const interval = setInterval(() => {
      setLockCountdown((prev) => {
        if (prev <= 1) {
          setIsLocked(false);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(interval);
  }, [isLocked]);

  if (isLocked) {
    return (
      <div
        className="fixed inset-0 bg-black flex items-center justify-center z-50"
        role="dialog"
        aria-modal="true"
        aria-label="Screen locked for cleaning"
        data-testid="screen-lock-overlay"
      >
        <div className="text-center">
          <h2 className="text-4xl font-bold mb-4">SCREEN LOCKED</h2>
          <p className="text-2xl text-gray-400 mb-8">Clean the touchscreen now</p>
          <div className="text-6xl font-bold text-blue-400">{lockCountdown}s</div>
          <p className="text-gray-500 mt-4">Touch disabled. Screen unlocks automatically.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="display-section">
      <h3 className="text-lg font-bold border-b border-gray-700 pb-2">DISPLAY SETTINGS</h3>

      {/* Theme */}
      <div className="space-y-2">
        <label className="block font-medium">Theme:</label>
        <div className="flex gap-4">
          {(['dark', 'light'] as const).map((theme) => (
            <label
              key={theme}
              className="flex items-center gap-3 p-4 rounded-lg cursor-pointer min-h-[60px] hover:bg-white/5"
            >
              <input
                type="radio"
                name="theme"
                value={theme}
                checked={settings.display.theme === theme}
                onChange={() => updateDisplay('theme', theme)}
                className="w-5 h-5 accent-blue-500"
                data-testid={`theme-${theme}`}
              />
              <span className="uppercase font-medium">{theme} THEME</span>
            </label>
          ))}
        </div>
      </div>

      {/* Brightness */}
      <SliderInput
        label="Screen Brightness"
        value={settings.display.brightness}
        onChange={(v) => updateDisplay('brightness', v)}
        min={10}
        max={100}
        step={5}
        unit="%"
      />

      {/* Touch Sound */}
      <div className="space-y-2">
        <label className="block font-medium">Touch Sound:</label>
        <div className="flex gap-4">
          {(['on', 'off'] as const).map((option) => (
            <label
              key={option}
              className="flex items-center gap-3 p-4 rounded-lg cursor-pointer min-h-[60px] hover:bg-white/5"
            >
              <input
                type="radio"
                name="touchSound"
                value={option}
                checked={settings.display.touchSound === (option === 'on')}
                onChange={() => updateDisplay('touchSound', option === 'on')}
                className="w-5 h-5 accent-blue-500"
                data-testid={`touch-sound-${option}`}
              />
              <span className="uppercase font-medium">{option}</span>
            </label>
          ))}
        </div>
      </div>

      {/* Screen Lock */}
      <div className="border-t border-gray-700 pt-4 space-y-2">
        <label className="block font-medium">SCREEN LOCK (for cleaning)</label>
        <button
          type="button"
          onClick={handleLockScreen}
          className="w-full min-h-[70px] rounded-lg bg-gray-700 hover:bg-gray-600 font-bold text-lg focus-ring"
          aria-label="Lock screen for 30 seconds"
          data-testid="lock-screen-button"
        >
          LOCK SCREEN FOR 30 SECONDS
        </button>
      </div>
    </div>
  );
}
