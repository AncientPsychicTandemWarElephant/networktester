// SOW-023: Profile Editor Main Container

import { memo, useState, useCallback } from 'react';
import type { TrafficProfile } from '../../types/profiles';
import { SettingsTab } from './SettingsTab';
import { ChannelsTab } from './ChannelsTab';
import { TimelineTab } from './TimelineTab';

export interface ProfileEditorProps {
  profile: TrafficProfile;
  onSave: (profile: TrafficProfile) => void;
  onCancel: () => void;
}

type TabType = 'settings' | 'channels' | 'timeline';

export const ProfileEditor = memo(function ProfileEditor({
  profile: initialProfile,
  onSave,
  onCancel,
}: ProfileEditorProps) {
  const [profile, setProfile] = useState<TrafficProfile>(initialProfile);
  const [activeTab, setActiveTab] = useState<TabType>('settings');
  const [hasChanges, setHasChanges] = useState(false);

  const updateProfile = useCallback((updates: Partial<TrafficProfile>) => {
    setProfile((prev) => ({ ...prev, ...updates }));
    setHasChanges(true);
  }, []);

  const handleSave = () => {
    onSave(profile);
  };

  const tabs: { id: TabType; label: string }[] = [
    { id: 'settings', label: 'SETTINGS' },
    { id: 'channels', label: 'CHANNELS' },
    { id: 'timeline', label: 'TIMELINE' },
  ];

  return (
    <div
      className="flex flex-col h-full"
      data-testid="profile-editor"
    >
      {/* Header */}
      <header className="h-[60px] bg-card border-b border-card-border px-6 flex items-center justify-between">
        <button
          type="button"
          onClick={onCancel}
          className="min-w-[100px] min-h-[60px] px-4 flex items-center gap-2 hover:bg-white/10 rounded-lg focus-ring"
          aria-label="Cancel editing"
        >
          <span>◄</span>
          <span>BACK</span>
        </button>

        <h1 className="text-xl font-bold">
          EDIT PROFILE: {profile.name}
          {hasChanges && <span className="text-yellow-500 ml-2">*</span>}
        </h1>

        <button
          type="button"
          onClick={handleSave}
          className="px-6 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg font-bold focus-ring"
          disabled={!hasChanges}
        >
          SAVE
        </button>
      </header>

      {/* Tabs */}
      <div className="border-b border-card-border">
        <div className="flex gap-2 px-6 py-2" role="tablist" aria-label="Profile editor sections">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={activeTab === tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`
                px-6 py-3 rounded-t-lg font-medium transition-colors focus-ring
                ${activeTab === tab.id
                  ? 'bg-gray-800 text-white'
                  : 'bg-gray-900/50 text-gray-400 hover:text-white hover:bg-gray-800/50'}
              `}
              data-testid={`${tab.id}-tab`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Content */}
      <main className="flex-1 overflow-auto p-6">
        {activeTab === 'settings' && (
          <SettingsTab
            settings={profile.settings}
            onChange={(settings) => updateProfile({ settings })}
          />
        )}

        {activeTab === 'channels' && (
          <ChannelsTab
            channels={profile.channels}
            onChange={(channels) => updateProfile({ channels })}
          />
        )}

        {activeTab === 'timeline' && (
          <TimelineTab
            timeline={profile.timeline}
            channels={profile.channels}
            onChange={(timeline) => updateProfile({ timeline })}
          />
        )}
      </main>

      {/* Footer */}
      <footer className="h-[80px] border-t border-card-border px-6 flex items-center justify-end gap-4">
        <button
          type="button"
          onClick={onCancel}
          className="w-[140px] h-[60px] rounded-xl font-bold text-lg bg-gray-700 hover:bg-gray-600 focus-ring btn-press"
          aria-label="Cancel editing profile"
          data-testid="cancel-button"
        >
          CANCEL
        </button>
        <button
          type="button"
          onClick={handleSave}
          disabled={!hasChanges}
          className={`
            w-[140px] h-[60px] rounded-xl font-bold text-lg focus-ring btn-press
            ${hasChanges
              ? 'bg-blue-600 hover:bg-blue-700'
              : 'bg-gray-700 text-gray-400 cursor-not-allowed'}
          `}
          aria-label="Apply profile changes"
          data-testid="apply-button"
        >
          APPLY
        </button>
      </footer>
    </div>
  );
});
