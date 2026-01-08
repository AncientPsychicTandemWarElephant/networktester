import { useEffect } from 'react';
import { useNavigate } from 'react-router-dom';

export interface PageLayoutProps {
  children: React.ReactNode;
  title?: string;
}

export function PageLayout({ children, title }: PageLayoutProps) {
  const navigate = useNavigate();

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        navigate('/');
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [navigate]);

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {title && (
        <div className="sr-only" aria-live="polite">
          {title}
        </div>
      )}
      {children}
    </div>
  );
}
