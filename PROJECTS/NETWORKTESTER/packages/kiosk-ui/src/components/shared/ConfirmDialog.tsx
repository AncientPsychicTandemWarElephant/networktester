// SOW-027: Pre-start confirmation dialog

import { useEffect, useCallback } from 'react';

export interface ConfirmDialogProps {
  isOpen: boolean;
  title: string;
  message: string;
  confirmLabel?: string;
  cancelLabel?: string;
  variant?: 'warning' | 'danger' | 'info';
  onConfirm: () => void;
  onCancel: () => void;
}

const VARIANT_CLASSES = {
  warning: {
    bg: 'bg-yellow-600',
    hover: 'hover:bg-yellow-700',
    border: 'border-yellow-500',
  },
  danger: {
    bg: 'bg-red-600',
    hover: 'hover:bg-red-700',
    border: 'border-red-500',
  },
  info: {
    bg: 'bg-blue-600',
    hover: 'hover:bg-blue-700',
    border: 'border-blue-500',
  },
};

export function ConfirmDialog({
  isOpen,
  title,
  message,
  confirmLabel = 'CONFIRM',
  cancelLabel = 'CANCEL',
  variant = 'warning',
  onConfirm,
  onCancel,
}: ConfirmDialogProps) {
  // Handle escape key
  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isOpen) {
        onCancel();
      }
    },
    [isOpen, onCancel]
  );

  useEffect(() => {
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [handleKeyDown]);

  if (!isOpen) return null;

  const variantClasses = VARIANT_CLASSES[variant];

  return (
    <div
      className="fixed inset-0 bg-black/80 flex items-center justify-center z-50"
      role="alertdialog"
      aria-modal="true"
      aria-labelledby="confirm-dialog-title"
      aria-describedby="confirm-dialog-message"
      data-testid="confirm-dialog"
    >
      <div className={`bg-card border-2 ${variantClasses.border} rounded-xl p-6 max-w-md w-full mx-4`}>
        <h2
          id="confirm-dialog-title"
          className="text-xl font-bold mb-4 text-center"
        >
          {title}
        </h2>

        <p
          id="confirm-dialog-message"
          className="text-gray-300 text-center mb-6"
        >
          {message}
        </p>

        <div className="flex justify-center gap-4">
          <button
            type="button"
            onClick={onCancel}
            className="min-w-[120px] h-[60px] px-6 bg-gray-700 hover:bg-gray-600
              rounded-lg font-bold transition-colors focus-ring btn-press"
            data-testid="confirm-cancel-button"
          >
            {cancelLabel}
          </button>
          <button
            type="button"
            onClick={onConfirm}
            className={`min-w-[120px] h-[60px] px-6 ${variantClasses.bg} ${variantClasses.hover}
              rounded-lg font-bold text-white transition-colors focus-ring btn-press`}
            data-testid="confirm-confirm-button"
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
