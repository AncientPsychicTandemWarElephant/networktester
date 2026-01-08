import { useNavigate } from 'react-router-dom';

export interface FooterProps {
  kioskIp: string;
  version: string;
}

export function Footer({ kioskIp, version }: FooterProps) {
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
    <footer className="h-[100px] border-t border-card-border px-6 flex items-center justify-between">
      <span className="text-gray-400" data-testid="kiosk-ip">
        Kiosk: {kioskIp}
      </span>

      <button
        type="button"
        onClick={handleSettings}
        onKeyDown={handleKeyDown}
        tabIndex={0}
        aria-label="Open settings"
        className="
          min-w-[200px] h-[60px] px-6
          bg-card border-2 border-card-border rounded-lg
          flex items-center justify-center gap-2
          hover:bg-[#1a3a5c] hover:border-blue-500
          focus-ring btn-press transition-all duration-100
        "
        data-testid="settings-button"
      >
        <span aria-hidden="true" className="text-xl">
          &#x2699;
        </span>
        <span className="font-medium">SETTINGS</span>
      </button>

      <span className="text-gray-400" data-testid="version">
        v{version}
      </span>
    </footer>
  );
}
