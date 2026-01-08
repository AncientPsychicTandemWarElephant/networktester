import { useNavigate } from 'react-router-dom';

// App version - bump on each UI change
const APP_VERSION = '1.6.0';

export interface FooterProps {
  kioskIp?: string;
  version?: string;
}

export function Footer({ }: FooterProps) {
  const navigate = useNavigate();

  const handleSettings = () => {
    navigate('/settings');
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      handleSettings();
    }
  };

  return (
    <footer className="h-[60px] border-t border-card-border px-6 flex items-center justify-between">
      {/* Version on left */}
      <span className="text-gray-500 text-sm" data-testid="version">
        v{APP_VERSION}
      </span>

      {/* Spacer */}
      <div className="flex-1" />

      {/* Settings icon on right */}
      <button
        type="button"
        onClick={handleSettings}
        onKeyDown={handleKeyDown}
        tabIndex={0}
        aria-label="Open settings"
        className="
          w-[70px] h-[50px]
          rounded-lg
          flex items-center justify-center gap-1
          text-gray-400 hover:text-white hover:bg-white/10
          focus-ring btn-press transition-all duration-100
        "
        data-testid="settings-button"
      >
        <span aria-hidden="true" className="text-2xl">⚙</span>
      </button>
    </footer>
  );
}
