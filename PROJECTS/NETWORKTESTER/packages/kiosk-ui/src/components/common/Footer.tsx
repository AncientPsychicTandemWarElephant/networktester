// SOW-062: Updated footer with Settings button
// SOW-066: Added warning message display
import { Link } from 'react-router-dom';

// App version - bump on each UI change
const APP_VERSION = '1.10.0';

export interface FooterProps {
  kioskIp?: string;
  version?: string;
  showSettings?: boolean; // SOW-062: Show settings button (default true on main menu)
  warningMessage?: string; // SOW-066: Warning message to display in footer
}

export function Footer({ showSettings = true, warningMessage }: FooterProps) {
  // SOW-066: Increase height when warning is shown
  const hasWarning = !!warningMessage;
  const footerHeight = hasWarning ? 'h-[80px]' : 'h-[60px]';

  return (
    <footer className={`${footerHeight} border-t border-card-border px-6 flex flex-col justify-center`}>
      {/* SOW-066: Warning banner inside footer */}
      {hasWarning && (
        <div
          className="bg-yellow-600/20 text-yellow-400 text-sm px-3 py-1 rounded mb-1 text-center"
          data-testid="footer-warning-banner"
          role="alert"
        >
          ⚠ {warningMessage}
        </div>
      )}

      <div className="flex items-center justify-between">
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
      </div>
    </footer>
  );
}
