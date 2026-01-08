import { useNavigate } from 'react-router-dom';

export interface TestButtonProps {
  title: string;
  descriptionLine1: string;
  descriptionLine2: string;
  href: string;
  disabled?: boolean;
  'aria-label'?: string;
}

export function TestButton({
  title,
  descriptionLine1,
  descriptionLine2,
  href,
  disabled = false,
  'aria-label': ariaLabel,
}: TestButtonProps) {
  const navigate = useNavigate();

  const handleClick = () => {
    if (!disabled) {
      navigate(href);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if ((e.key === 'Enter' || e.key === ' ') && !disabled) {
      e.preventDefault();
      navigate(href);
    }
  };

  return (
    <button
      type="button"
      onClick={handleClick}
      onKeyDown={handleKeyDown}
      disabled={disabled}
      aria-label={ariaLabel || title}
      aria-disabled={disabled}
      tabIndex={0}
      className={`
        w-[400px] h-[220px] rounded-xl border-2 p-6
        flex flex-col items-center justify-center gap-4
        transition-all duration-100 focus-ring btn-press
        ${
          disabled
            ? 'bg-card/50 border-card-border opacity-50 cursor-not-allowed'
            : 'bg-card border-card-border hover:bg-[#1a3a5c] hover:border-blue-500 cursor-pointer'
        }
      `}
      data-testid={`test-button-${title.toLowerCase().replace(/\s+/g, '-')}`}
    >
      <h2 className="text-[28px] font-bold text-white">{title}</h2>
      <div className="w-48 h-0.5 bg-white/30" />
      <div className="text-[18px] text-gray-300 text-center">
        <p>{descriptionLine1}</p>
        <p>{descriptionLine2}</p>
      </div>
    </button>
  );
}
