// SOW-025: Profile Settings Panel Component

import { memo, useState } from 'react';
import type { TrafficProfile } from '../../types/profiles';

export interface ProfileSettingsPanelProps {
  profile: TrafficProfile;
  onUpdateName: (name: string) => void;
  onSetProductionProfile: (isProduction: boolean) => void;
  onUseAsTemplate: () => void;
  onDelete: () => void;
  onClose: () => void;
}

export const ProfileSettingsPanel = memo(function ProfileSettingsPanel({
  profile,
  onUpdateName,
  onSetProductionProfile,
  onUseAsTemplate,
  onDelete,
  onClose,
}: ProfileSettingsPanelProps) {
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [nameValue, setNameValue] = useState(profile.name);

  const handleNameChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setNameValue(e.target.value);
  };

  const handleNameBlur = () => {
    if (nameValue.trim() && nameValue !== profile.name) {
      onUpdateName(nameValue.trim());
    }
  };

  const handleNameKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter') {
      e.currentTarget.blur();
    }
  };

  const handleDeleteClick = () => {
    setShowDeleteConfirm(true);
  };

  const handleDeleteConfirm = () => {
    onDelete();
    setShowDeleteConfirm(false);
  };

  const handleDeleteCancel = () => {
    setShowDeleteConfirm(false);
  };

  return (
    <div
      className="bg-gray-800 border border-gray-600 rounded-lg p-6"
      data-testid="profile-settings-panel"
    >
      <h3 className="font-bold text-lg mb-6">PROFILE SETTINGS</h3>

      {/* Profile Name */}
      <div className="mb-6">
        <label className="block text-sm text-gray-400 mb-2" htmlFor="profile-name-input">
          Profile Name:
        </label>
        <input
          type="text"
          id="profile-name-input"
          value={nameValue}
          onChange={handleNameChange}
          onBlur={handleNameBlur}
          onKeyDown={handleNameKeyDown}
          className="w-full h-[50px] px-4 bg-gray-700 border border-gray-600 rounded-lg
            text-white text-lg focus-ring"
          placeholder="Enter profile name"
          data-testid="profile-name-input"
          aria-label="Profile name"
        />
      </div>

      {/* Production Profile Checkbox */}
      <div className="mb-8">
        <label className="flex items-start gap-3 cursor-pointer">
          <input
            type="checkbox"
            checked={profile.isProductionProfile || false}
            onChange={(e) => onSetProductionProfile(e.target.checked)}
            className="w-6 h-6 mt-0.5 rounded border-gray-600 bg-gray-700
              checked:bg-blue-600 focus-ring"
            data-testid="production-profile-checkbox"
          />
          <div>
            <span className="font-medium block">Use as Production Test Profile</span>
            <span className="text-sm text-gray-400">
              This profile will be used by the Production Test page
            </span>
          </div>
        </label>
      </div>

      {/* Action Buttons */}
      <div className="flex gap-3">
        <button
          type="button"
          onClick={onUseAsTemplate}
          className="flex-1 h-[60px] rounded-lg font-bold
            bg-gray-700 hover:bg-gray-600 text-white
            transition-colors focus-ring btn-press"
          data-testid="use-as-template-button"
          aria-label="Use profile as template"
        >
          USE AS<br />TEMPLATE
        </button>

        <button
          type="button"
          onClick={handleDeleteClick}
          className="flex-1 h-[60px] rounded-lg font-bold
            bg-red-600/20 hover:bg-red-600/40 text-red-400
            border border-red-600/50
            transition-colors focus-ring btn-press"
          data-testid="delete-profile-button"
          aria-label="Delete profile"
        >
          DELETE
        </button>

        <button
          type="button"
          onClick={onClose}
          className="flex-1 h-[60px] rounded-lg font-bold
            bg-blue-600 hover:bg-blue-700 text-white
            transition-colors focus-ring btn-press"
          data-testid="profile-settings-done"
          aria-label="Done editing profile"
        >
          DONE
        </button>
      </div>

      {/* Delete Confirmation Dialog */}
      {showDeleteConfirm && (
        <div
          className="fixed inset-0 bg-black/70 flex items-center justify-center z-50"
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-confirm-title"
        >
          <div className="bg-gray-800 border border-gray-600 rounded-xl p-6 max-w-md mx-4">
            <h4 id="delete-confirm-title" className="font-bold text-lg mb-4">
              Delete Profile?
            </h4>
            <p className="text-gray-300 mb-6">
              Are you sure you want to delete "{profile.name}"?
              This action cannot be undone.
            </p>
            <div className="flex gap-3">
              <button
                type="button"
                onClick={handleDeleteCancel}
                className="flex-1 h-[50px] rounded-lg font-bold
                  bg-gray-700 hover:bg-gray-600 text-white
                  transition-colors focus-ring btn-press"
              >
                CANCEL
              </button>
              <button
                type="button"
                onClick={handleDeleteConfirm}
                className="flex-1 h-[50px] rounded-lg font-bold
                  bg-red-600 hover:bg-red-700 text-white
                  transition-colors focus-ring btn-press"
              >
                DELETE
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
});
