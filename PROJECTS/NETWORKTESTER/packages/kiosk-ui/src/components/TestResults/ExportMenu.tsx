// SOW-079 Part M REQ-M4: Export Menu Component
// Dropdown menu for export options, with browser download only for remote access

import { useState, useRef, useEffect } from 'react';

interface ExportMenuProps {
  testId: number;
  assetId?: string;
  onExportPdf: () => void;
  onExportUsb: () => void;
  onDownloadJson?: () => void;  // Only passed when not kiosk
  onDownloadCsv?: () => void;   // Only passed when not kiosk
}

export function ExportMenu({
  onExportPdf,
  onExportUsb,
  onDownloadJson,
  onDownloadCsv,
}: ExportMenuProps) {
  const [isOpen, setIsOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  // Close menu when clicking outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };

    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside);
    }

    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [isOpen]);

  return (
    <div className="relative" ref={menuRef}>
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-[100px] h-[60px] rounded-xl font-bold text-lg bg-gray-600 hover:bg-gray-500 btn-press flex items-center justify-center gap-1"
        data-testid="export-menu-btn"
      >
        EXPORT
        <span className="text-sm">{isOpen ? '▲' : '▼'}</span>
      </button>

      {/* REQ-M7: Menu opens upward since footer is at bottom of screen */}
      {isOpen && (
        <div
          className="absolute bottom-full mb-2 right-0 bg-card border border-card-border rounded-lg shadow-lg min-w-[180px] overflow-hidden z-50"
          data-testid="export-menu-dropdown"
        >
          <button
            onClick={() => { onExportPdf(); setIsOpen(false); }}
            className="w-full px-4 py-3 text-left hover:bg-gray-700 flex items-center gap-2 border-b border-gray-700"
            data-testid="export-pdf-option"
          >
            <span>🖨️</span>
            <span>Print / PDF</span>
          </button>
          <button
            onClick={() => { onExportUsb(); setIsOpen(false); }}
            className="w-full px-4 py-3 text-left hover:bg-gray-700 flex items-center gap-2 border-b border-gray-700"
            data-testid="export-usb-option"
          >
            <span>💾</span>
            <span>Save to USB</span>
          </button>
          {onDownloadJson && (
            <button
              onClick={() => { onDownloadJson(); setIsOpen(false); }}
              className="w-full px-4 py-3 text-left hover:bg-gray-700 flex items-center gap-2 border-b border-gray-700"
              data-testid="export-json-option"
            >
              <span>⬇️</span>
              <span>Download JSON</span>
            </button>
          )}
          {onDownloadCsv && (
            <button
              onClick={() => { onDownloadCsv(); setIsOpen(false); }}
              className="w-full px-4 py-3 text-left hover:bg-gray-700 flex items-center gap-2"
              data-testid="export-csv-option"
            >
              <span>⬇️</span>
              <span>Download CSV</span>
            </button>
          )}
        </div>
      )}
    </div>
  );
}

export type { ExportMenuProps };
