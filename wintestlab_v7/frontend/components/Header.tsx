'use client'

import { useState, useEffect } from 'react'
import { BellIcon, MagnifyingGlassIcon, UserCircleIcon } from '@heroicons/react/24/outline'
import { SystemHealth } from '@/types'

interface HeaderProps {
  title: string
  subtitle?: string
  actions?: React.ReactNode
}

export default function Header({ title, subtitle, actions }: HeaderProps) {
  const [systemHealth, setSystemHealth] = useState<SystemHealth>({
    status: 'healthy',
    healthScore: 95,
    components: {
      database: { status: 'ok', lastCheck: new Date().toISOString() },
      browser: { status: 'ok', lastCheck: new Date().toISOString() },
      storage: { status: 'ok', lastCheck: new Date().toISOString() },
      network: { status: 'ok', lastCheck: new Date().toISOString() }
    },
    lastCheck: new Date().toISOString()
  })
  const [currentTime, setCurrentTime] = useState(new Date())

  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentTime(new Date())
    }, 1000)

    return () => clearInterval(timer)
  }, [])

  const getHealthStatusColor = (status: string) => {
    switch (status) {
      case 'healthy':
        return 'bg-green-400'
      case 'warning':
        return 'bg-yellow-400'
      case 'critical':
        return 'bg-red-400'
      default:
        return 'bg-gray-400'
    }
  }

  return (
    <header className="bg-white border-b border-gray-200 px-6 py-4">
      <div className="flex items-center justify-between">
        {/* Title Section */}
        <div className="flex-1">
          <h1 className="text-2xl font-bold text-gray-900">{title}</h1>
          {subtitle && (
            <p className="text-sm text-gray-500 mt-1">{subtitle}</p>
          )}
        </div>

        {/* Search Bar */}
        <div className="flex-1 max-w-lg mx-8">
          <div className="relative">
            <MagnifyingGlassIcon className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
            <input
              type="text"
              placeholder="Search tests, plans, or results..."
              className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            />
          </div>
        </div>

        {/* Right Section */}
        <div className="flex items-center space-x-4">
          {/* System Status */}
          <div className="flex items-center space-x-2 px-3 py-1 bg-gray-50 rounded-lg">
            <div className={`w-2 h-2 rounded-full ${getHealthStatusColor(systemHealth.status)} animate-pulse`}></div>
            <span className="text-sm font-medium text-gray-700">
              {systemHealth.healthScore}%
            </span>
          </div>

          {/* Current Time */}
          <div className="text-sm text-gray-500 font-mono">
            {currentTime.toLocaleTimeString()}
          </div>

          {/* Notifications */}
          <button className="relative p-2 text-gray-400 hover:text-gray-600 transition-colors">
            <BellIcon className="w-6 h-6" />
            <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full"></span>
          </button>

          {/* User Menu */}
          <div className="flex items-center space-x-3">
            <div className="text-right">
              <p className="text-sm font-medium text-gray-900">Test Engineer</p>
              <p className="text-xs text-gray-500">Windows Desktop</p>
            </div>
            <UserCircleIcon className="w-8 h-8 text-gray-400" />
          </div>

          {/* Custom Actions */}
          {actions && (
            <div className="flex items-center space-x-2 ml-4 pl-4 border-l border-gray-200">
              {actions}
            </div>
          )}
        </div>
      </div>

      {/* Health Status Details (when expanded) */}
      <div className="mt-4 grid grid-cols-4 gap-4 text-xs">
        {Object.entries(systemHealth.components).map(([component, status]) => (
          <div key={component} className="flex items-center space-x-2">
            <div className={`w-2 h-2 rounded-full ${
              status.status === 'ok' ? 'bg-green-400' : 
              status.status === 'warning' ? 'bg-yellow-400' : 'bg-red-400'
            }`}></div>
            <span className="text-gray-600 capitalize">{component}</span>
            {status.responseTime && (
              <span className="text-gray-400">({status.responseTime}ms)</span>
            )}
          </div>
        ))}
      </div>
    </header>
  )
}