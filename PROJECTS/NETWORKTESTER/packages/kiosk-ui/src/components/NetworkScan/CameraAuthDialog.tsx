/**
 * SOW-110: Camera Authentication Dialog (REQ-14)
 *
 * Dialog for entering camera credentials when authentication is required.
 */

import { useState } from 'react';

export interface CameraAuthDialogProps {
  cameraIp: string;
  onSubmit: (username: string, password: string) => void;
  onCancel: () => void;
  isLoading?: boolean;
  error?: string | null;
}

export function CameraAuthDialog({
  cameraIp,
  onSubmit,
  onCancel,
  isLoading = false,
  error = null,
}: CameraAuthDialogProps) {
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('');
  const [rememberCredentials, setRememberCredentials] = useState(true);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(username, password);
  };

  return (
    <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50">
      <div className="bg-gray-800 rounded-lg p-6 w-96">
        <h3 className="text-xl font-semibold mb-4">Camera Authentication</h3>
        <p className="text-gray-400 text-sm mb-4">Enter credentials for {cameraIp}</p>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm text-gray-400 mb-1">Username</label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
              autoComplete="username"
              data-testid="camera-auth-username"
            />
          </div>

          <div>
            <label className="block text-sm text-gray-400 mb-1">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
              autoComplete="current-password"
              data-testid="camera-auth-password"
            />
          </div>

          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={rememberCredentials}
              onChange={(e) => setRememberCredentials(e.target.checked)}
              className="rounded"
            />
            <span className="text-gray-400">Remember for this session</span>
          </label>

          {error && <div className="text-red-400 text-sm">{error}</div>}

          <div className="flex gap-3 justify-end pt-2">
            <button
              type="button"
              onClick={onCancel}
              className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isLoading || !password}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded disabled:opacity-50"
              data-testid="camera-auth-submit"
            >
              {isLoading ? 'Connecting...' : 'Connect'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
