'use client'

import { useState } from 'react'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { 
  HomeIcon, 
  PlayIcon,
  DocumentTextIcon,
  ChartBarIcon,
  CogIcon,
  BeakerIcon,
  EyeIcon,
  PhotoIcon,
  UsersIcon,
  ServerIcon
} from '@heroicons/react/24/outline'
import { NavItem } from '@/types'

const navigation: NavItem[] = [
  { name: 'Dashboard', href: '/', icon: HomeIcon },
  { name: 'Test Plans', href: '/test-plans', icon: DocumentTextIcon },
  { name: 'Execute Tests', href: '/execute', icon: PlayIcon },
  { name: 'Test Results', href: '/results', icon: BeakerIcon },
  { name: 'Evidence', href: '/evidence', icon: PhotoIcon },
  { name: 'Reports', href: '/reports', icon: ChartBarIcon },
  { name: 'Browser Sessions', href: '/browsers', icon: EyeIcon },
  { name: 'Collaboration', href: '/collaboration', icon: UsersIcon },
  { name: 'System Health', href: '/health', icon: ServerIcon },
  { name: 'Settings', href: '/settings', icon: CogIcon },
]

export default function Sidebar() {
  const pathname = usePathname()
  const [collapsed, setCollapsed] = useState(false)

  return (
    <div className={`flex flex-col h-full bg-white border-r border-gray-200 transition-all duration-300 ${
      collapsed ? 'w-16' : 'w-64'
    }`}>
      {/* Logo */}
      <div className="flex items-center justify-between p-4 border-b border-gray-200">
        <div className="flex items-center space-x-3">
          <div className="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center">
            <BeakerIcon className="w-5 h-5 text-white" />
          </div>
          {!collapsed && (
            <div>
              <h1 className="text-lg font-bold text-gray-900">WinTestLab</h1>
              <p className="text-xs text-gray-500">v7.0.0</p>
            </div>
          )}
        </div>
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="p-1 rounded-md hover:bg-gray-100 transition-colors"
        >
          <svg
            className={`w-4 h-4 text-gray-500 transition-transform ${
              collapsed ? 'rotate-180' : ''
            }`}
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M15 19l-7-7 7-7"
            />
          </svg>
        </button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-4 space-y-1 overflow-y-auto">
        {navigation.map((item) => {
          const isActive = pathname === item.href
          return (
            <Link
              key={item.name}
              href={item.href}
              className={`flex items-center space-x-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors group ${
                isActive
                  ? 'bg-primary-50 text-primary-700 border border-primary-200'
                  : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
              }`}
              title={collapsed ? item.name : undefined}
            >
              <item.icon className={`w-5 h-5 ${
                isActive ? 'text-primary-600' : 'text-gray-400 group-hover:text-gray-500'
              }`} />
              {!collapsed && (
                <>
                  <span>{item.name}</span>
                  {item.badge && (
                    <span className="ml-auto bg-primary-100 text-primary-600 text-xs px-2 py-1 rounded-full">
                      {item.badge}
                    </span>
                  )}
                </>
              )}
            </Link>
          )
        })}
      </nav>

      {/* Status Bar */}
      {!collapsed && (
        <div className="p-4 border-t border-gray-200">
          <div className="flex items-center space-x-3 text-sm">
            <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
            <span className="text-gray-600">System Online</span>
          </div>
          <div className="mt-2 text-xs text-gray-500">
            Evidence: \\\\10.0.0.24\\SharedFolder\\WinTestLab\\results\\
          </div>
        </div>
      )}
    </div>
  )
}