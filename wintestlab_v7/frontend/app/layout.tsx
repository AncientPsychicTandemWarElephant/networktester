import type { Metadata } from 'next'
import './globals.css'
import { Toaster } from 'react-hot-toast'
import { WebSocketProvider } from '@/components/WebSocketProvider'

export const metadata: Metadata = {
  title: 'WinTestLab v7',
  description: 'Enterprise Testing Platform for Windows Desktop',
  authors: [{ name: 'WinTestLab Team' }],
  keywords: ['testing', 'automation', 'windows', 'desktop', 'qa'],
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" className="h-full">
      <head>
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap"
          rel="stylesheet"
        />
        <link
          href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="h-full bg-gray-50">
        <WebSocketProvider>
          <div className="min-h-screen">
            {children}
          </div>
        </WebSocketProvider>
        <Toaster
          position="top-right"
          toastOptions={{
            duration: 4000,
            style: {
              background: '#363636',
              color: '#fff',
            },
            success: {
              duration: 3000,
              iconTheme: {
                primary: '#22c55e',
                secondary: '#fff',
              },
            },
            error: {
              duration: 5000,
              iconTheme: {
                primary: '#ef4444',
                secondary: '#fff',
              },
            },
          }}
        />
      </body>
    </html>
  )
}