// SOW-025: Profile Drop-Up Menu Component

import { memo, useRef, useEffect } from 'react';
import type { TrafficProfile } from '../../types/profiles';

export interface ProfileMenuProps {
  profiles: TrafficProfile[];
  currentProfileId: string | null;
  onSelectProfile: (id: string) => void;
  onCreateNew: () => void;
  isOpen: boolean;
  onToggle: () => void;
  disabled?: boolean;
}

export const ProfileMenu = memo(function ProfileMenu({
  profiles,
  currentProfileId,
  onSelectProfile,
  onCreateNew,
  isOpen,
  onToggle,
  disabled = false,
}: ProfileMenuProps) {
  const menuRef = useRef<HTMLDivElement>(null);

  // Handle click outside to close
  useEffect(() => {
    if (!isOpen) return;

    const handleClickOutside = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        onToggle();
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [isOpen, onToggle]);

  // Handle escape key
  useEffect(() => {
    if (!isOpen) return;

    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onToggle();
      }
    };

    window.addEventListener('keydown', handleEscape);
    return () => window.removeEventListener('keydown', handleEscape);
  }, [isOpen, onToggle]);

  const currentProfile = profiles.find((p) => p.id === currentProfileId);

  return (
    <div className="relative" ref={menuRef}>
      {/* Trigger Button */}
      <button
        type="button"
        onClick={onToggle}
        disabled={disabled}
        className={`w-[560px] h-[60px] rounded-xl font-bold text-lg
          transition-all focus-ring btn-press
          flex items-center justify-between px-4
          ${disabled
            ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
            : 'bg-gray-700 hover:bg-gray-600 text-white'
          }`}
        aria-expanded={isOpen}
        aria-haspopup="listbox"
        aria-label="Select profile"
        data-testid="profile-menu-button"
      >
        <span className="truncate flex-1 text-left">
          {currentProfile ? (
            <>
              {currentProfile.isProductionProfile && (
                <span className="text-yellow-400 mr-1">★</span>
              )}
              {currentProfile.name}
            </>
          ) : (
            'No Profile'
          )}
        </span>
        <span className="ml-2">{isOpen ? '▼' : '▲'}</span>
      </button>

      {/* Drop-Up Menu */}
      {isOpen && !disabled && (
        <div
          className="absolute bottom-[70px] left-0 w-[560px] bg-gray-800 border border-gray-600 rounded-lg shadow-2xl overflow-hidden z-50"
          role="listbox"
          aria-label="Available profiles"
          data-testid="profile-menu-dropdown"
        >
          {/* Profile List */}
          <div className="max-h-[300px] overflow-y-auto">
            {profiles.length === 0 ? (
              <div className="px-4 py-3 text-gray-400 text-sm">
                No profiles saved
              </div>
            ) : (
              profiles.map((profile) => {
                const isSelected = profile.id === currentProfileId;
                return (
                  <button
                    key={profile.id}
                    type="button"
                    role="option"
                    aria-selected={isSelected}
                    onClick={() => {
                      onSelectProfile(profile.id);
                      onToggle();
                    }}
                    className={`w-full px-4 py-3 flex items-center justify-between text-left
                      transition-colors hover:bg-gray-700 focus-ring
                      ${isSelected ? 'bg-blue-600/20 border-l-4 border-blue-500' : 'border-l-4 border-transparent'}
                    `}
                    data-testid={`profile-item-${profile.id}`}
                  >
                    <span className="flex items-center gap-2 truncate">
                      {profile.isProductionProfile && (
                        <span className="text-yellow-400">★</span>
                      )}
                      <span className="truncate">{profile.name}</span>
                    </span>
                    {isSelected && (
                      <span className="text-blue-400">✓</span>
                    )}
                  </button>
                );
              })
            )}
          </div>

          {/* Create New */}
          <button
            type="button"
            onClick={() => {
              onCreateNew();
              onToggle();
            }}
            className="w-full px-4 py-3 flex items-center gap-2
              border-t border-gray-600
              text-blue-400 hover:bg-gray-700 transition-colors focus-ring"
            data-testid="create-new-profile"
          >
            <span>+</span>
            <span>Create New</span>
          </button>
        </div>
      )}
    </div>
  );
});
