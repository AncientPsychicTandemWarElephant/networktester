// SOW-079 Part M REQ-M1: Kiosk Detection Hook
// Returns true if running on the kiosk (localhost), false for remote browser access

export function useIsKiosk(): boolean {
  const hostname = window.location.hostname;
  // Kiosk mode = localhost access (on the Pi itself)
  // Remote mode = any other hostname (accessing via IP)
  return hostname === 'localhost' || hostname === '127.0.0.1';
}
