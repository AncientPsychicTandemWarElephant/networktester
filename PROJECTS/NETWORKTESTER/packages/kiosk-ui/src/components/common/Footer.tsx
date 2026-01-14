// SOW-062: Updated footer with Settings button
import { Link } from 'react-router-dom';

// App version - bump on each UI change
const APP_VERSION = '1.10.0';

export interface FooterProps {
  kioskIp?: string;
  version?: string;
  showSettings?: boolean; // SOW-062: Show settings button (default true on main menu)
}

export function Footer({ showSettings = true }: FooterProps) {
  return (
    <footer className="h-[60px] border-t border-card-border px-6 flex items-center justify-between">
      {/* Version on left */}
      <span className="text-gray-500 text-sm" data-testid="version">
        v{APP_VERSION}
      </span>

      {/* SOW-062 REQ-14: Settings button in footer */}
      {showSettings && (
        <Link
          to="/settings"
          className="w-[50px] h-[50px] flex items-center justify-center
                     bg-gray-700 hover:bg-gray-600 rounded-lg text-2xl
                     transition-colors"
          aria-label="Settings"
          data-testid="settings-button"
        >
          ⚙
        </Link>
      )}
    </footer>
  );
}
