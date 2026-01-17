/**
 * SOW-110: Tab Navigation Component (REQ-1)
 *
 * Tab navigation for Network Scan page to switch between Devices and Cameras views.
 */

export type NetworkScanTab = 'devices' | 'cameras';

export interface TabNavigationProps {
  activeTab: NetworkScanTab;
  onTabChange: (tab: NetworkScanTab) => void;
  cameraCount?: number;
  hasLivePreview?: boolean;
}

export function TabNavigation({
  activeTab,
  onTabChange,
  cameraCount = 0,
  hasLivePreview = false,
}: TabNavigationProps) {
  return (
    <div
      className="flex gap-1 bg-gray-800 p-1 rounded-lg"
      role="tablist"
      aria-label="Network scan views"
    >
      <button
        role="tab"
        aria-selected={activeTab === 'devices'}
        aria-controls="devices-panel"
        onClick={() => onTabChange('devices')}
        className={`
          px-6 py-2 rounded-md font-medium transition-all
          ${
            activeTab === 'devices'
              ? 'bg-blue-600 text-white'
              : 'text-gray-400 hover:text-white hover:bg-gray-700'
          }
        `}
        data-testid="tab-devices"
      >
        DEVICES
      </button>
      <button
        role="tab"
        aria-selected={activeTab === 'cameras'}
        aria-controls="cameras-panel"
        onClick={() => onTabChange('cameras')}
        className={`
          px-6 py-2 rounded-md font-medium transition-all flex items-center gap-2
          ${
            activeTab === 'cameras'
              ? 'bg-blue-600 text-white'
              : 'text-gray-400 hover:text-white hover:bg-gray-700'
          }
        `}
        data-testid="tab-cameras"
      >
        CAMERAS
        {cameraCount > 0 && (
          <span className="bg-gray-600 px-2 py-0.5 rounded-full text-xs">{cameraCount}</span>
        )}
        {hasLivePreview && <span className="w-2 h-2 bg-red-500 rounded-full animate-pulse" />}
      </button>
    </div>
  );
}
