import type { SettingsSection } from './types';

export interface SettingsMenuProps {
  activeSection: SettingsSection;
  onSectionChange: (section: SettingsSection) => void;
}

const SECTIONS: Array<{ id: SettingsSection; label: string }> = [
  { id: 'network', label: 'Network' },
  { id: 'thresholds', label: 'Thresholds' },
  { id: 'presets', label: 'Presets' },
  { id: 'display', label: 'Display' },
  { id: 'system', label: 'System' },
];

export function SettingsMenu({ activeSection, onSectionChange }: SettingsMenuProps) {
  return (
    <nav className="w-[200px] bg-card border border-card-border rounded-lg p-2" data-testid="settings-menu">
      <ul className="space-y-1" role="tablist" aria-label="Settings sections">
        {SECTIONS.map(({ id, label }) => (
          <li key={id}>
            <button
              type="button"
              onClick={() => onSectionChange(id)}
              role="tab"
              aria-selected={activeSection === id}
              className={`w-full min-h-[60px] px-4 py-3 text-left rounded-lg font-medium transition-colors focus-ring ${
                activeSection === id
                  ? 'bg-blue-600 text-white'
                  : 'hover:bg-white/10'
              }`}
              data-testid={`menu-${id}`}
            >
              {activeSection === id ? '▶ ' : '  '}
              {label}
            </button>
          </li>
        ))}
      </ul>
    </nav>
  );
}
