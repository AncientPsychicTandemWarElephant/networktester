'use client'

import { useState, useEffect } from 'react'
import Sidebar from '@/components/Sidebar'
import Header from '@/components/Header'
import { 
  ChartBarIcon, 
  PlayIcon, 
  CheckCircleIcon, 
  XCircleIcon,
  ClockIcon,
  ServerIcon,
  EyeIcon,
  DocumentTextIcon
} from '@heroicons/react/24/outline'
import { DashboardStats, TestExecution, SystemHealth } from '@/types'

// Mock data for demonstration
const mockStats: DashboardStats = {
  testsToday: 45,
  passRateToday: 92.3,
  avgExecutionTime: 2.4,
  activeSessions: 3,
  systemHealth: {
    status: 'healthy',
    healthScore: 95,
    components: {
      database: { status: 'ok', lastCheck: new Date().toISOString() },
      browser: { status: 'ok', lastCheck: new Date().toISOString() },
      storage: { status: 'ok', lastCheck: new Date().toISOString() },
      network: { status: 'ok', lastCheck: new Date().toISOString() }
    },
    lastCheck: new Date().toISOString()
  },
  recentExecutions: [
    {
      id: 'exec_001',
      testPlanId: 'plan_001',
      testCaseId: 'case_001',
      status: 'passed',
      startTime: '2024-01-01T10:30:00Z',
      endTime: '2024-01-01T10:32:15Z',
      duration: 135000,
      browserType: 'chromium',
      environment: 'production',
      screenshots: [],
      logs: [],
      evidence: []
    },
    {
      id: 'exec_002',
      testPlanId: 'plan_001',
      testCaseId: 'case_002',
      status: 'failed',
      startTime: '2024-01-01T10:32:30Z',
      endTime: '2024-01-01T10:35:10Z',
      duration: 160000,
      browserType: 'chromium',
      environment: 'production',
      errorMessage: 'Element not found: #submit-button',
      screenshots: [],
      logs: [],
      evidence: []
    },
    {
      id: 'exec_003',
      testPlanId: 'plan_002',
      testCaseId: 'case_003',
      status: 'running',
      startTime: '2024-01-01T10:35:15Z',
      browserType: 'firefox',
      environment: 'staging',
      screenshots: [],
      logs: [],
      evidence: []
    }
  ],
  topFailures: [
    { test: 'Login Form Validation', count: 5, lastFailure: '2024-01-01T09:30:00Z' },
    { test: 'Payment Processing', count: 3, lastFailure: '2024-01-01T08:15:00Z' },
    { test: 'Search Functionality', count: 2, lastFailure: '2024-01-01T07:45:00Z' }
  ]
}

export default function Dashboard() {
  const [stats, setStats] = useState<DashboardStats>(mockStats)
  const [isLoading, setIsLoading] = useState(false)

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'passed':
        return <CheckCircleIcon className="w-5 h-5 text-green-500" />
      case 'failed':
        return <XCircleIcon className="w-5 h-5 text-red-500" />
      case 'running':
        return <ClockIcon className="w-5 h-5 text-blue-500 animate-spin" />
      default:
        return <ClockIcon className="w-5 h-5 text-gray-400" />
    }
  }

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'passed':
        return <span className="badge-success">Passed</span>
      case 'failed':
        return <span className="badge-error">Failed</span>
      case 'running':
        return <span className="badge-info">Running</span>
      case 'pending':
        return <span className="badge-warning">Pending</span>
      default:
        return <span className="bg-gray-100 text-gray-700 px-2 py-1 rounded-full text-sm">{status}</span>
    }
  }

  const formatDuration = (ms: number) => {
    const seconds = Math.floor(ms / 1000)
    const minutes = Math.floor(seconds / 60)
    return minutes > 0 ? `${minutes}m ${seconds % 60}s` : `${seconds}s`
  }

  return (
    <div className="flex h-screen bg-gray-50">
      <Sidebar />
      
      <div className="flex-1 flex flex-col overflow-hidden">
        <Header 
          title="Dashboard" 
          subtitle="WinTestLab v7 Enterprise Testing Platform"
          actions={
            <button className="btn-primary">
              <PlayIcon className="w-4 h-4 mr-2" />
              Run Tests
            </button>
          }
        />
        
        <main className="flex-1 overflow-y-auto p-6">
          {/* Key Metrics */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
            <div className="card">
              <div className="flex items-center">
                <div className="p-2 bg-blue-100 rounded-lg">
                  <ChartBarIcon className="w-6 h-6 text-blue-600" />
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Tests Today</p>
                  <p className="text-2xl font-bold text-gray-900">{stats.testsToday}</p>
                </div>
              </div>
            </div>

            <div className="card">
              <div className="flex items-center">
                <div className="p-2 bg-green-100 rounded-lg">
                  <CheckCircleIcon className="w-6 h-6 text-green-600" />
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Pass Rate</p>
                  <p className="text-2xl font-bold text-gray-900">{stats.passRateToday.toFixed(1)}%</p>
                </div>
              </div>
            </div>

            <div className="card">
              <div className="flex items-center">
                <div className="p-2 bg-purple-100 rounded-lg">
                  <ClockIcon className="w-6 h-6 text-purple-600" />
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Avg Duration</p>
                  <p className="text-2xl font-bold text-gray-900">{stats.avgExecutionTime}m</p>
                </div>
              </div>
            </div>

            <div className="card">
              <div className="flex items-center">
                <div className="p-2 bg-orange-100 rounded-lg">
                  <EyeIcon className="w-6 h-6 text-orange-600" />
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Active Sessions</p>
                  <p className="text-2xl font-bold text-gray-900">{stats.activeSessions}</p>
                </div>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Recent Test Executions */}
            <div className="lg:col-span-2 card">
              <div className="flex items-center justify-between mb-6">
                <h3 className="text-lg font-semibold text-gray-900">Recent Test Executions</h3>
                <button className="text-primary-600 hover:text-primary-700 text-sm font-medium">
                  View All
                </button>
              </div>
              
              <div className="space-y-4">
                {stats.recentExecutions.map((execution) => (
                  <div key={execution.id} className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
                    <div className="flex items-center space-x-4">
                      {getStatusIcon(execution.status)}
                      <div>
                        <p className="font-medium text-gray-900">Test Case {execution.testCaseId}</p>
                        <p className="text-sm text-gray-600">
                          {execution.browserType} • {execution.environment}
                          {execution.duration && ` • ${formatDuration(execution.duration)}`}
                        </p>
                        {execution.errorMessage && (
                          <p className="text-sm text-red-600 mt-1">{execution.errorMessage}</p>
                        )}
                      </div>
                    </div>
                    <div className="flex items-center space-x-3">
                      {getStatusBadge(execution.status)}
                      <span className="text-xs text-gray-500">
                        {new Date(execution.startTime).toLocaleTimeString()}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* System Health & Top Failures */}
            <div className="space-y-6">
              {/* System Health */}
              <div className="card">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-semibold text-gray-900">System Health</h3>
                  <div className="flex items-center space-x-2">
                    <div className={`w-3 h-3 rounded-full ${
                      stats.systemHealth.status === 'healthy' ? 'bg-green-400' :
                      stats.systemHealth.status === 'warning' ? 'bg-yellow-400' : 'bg-red-400'
                    } animate-pulse`}></div>
                    <span className="text-sm font-medium text-gray-700">
                      {stats.systemHealth.healthScore}%
                    </span>
                  </div>
                </div>
                
                <div className="space-y-3">
                  {Object.entries(stats.systemHealth.components).map(([component, status]) => (
                    <div key={component} className="flex items-center justify-between">
                      <span className="text-sm text-gray-600 capitalize">{component}</span>
                      <div className="flex items-center space-x-2">
                        <div className={`w-2 h-2 rounded-full ${
                          status.status === 'ok' ? 'bg-green-400' :
                          status.status === 'warning' ? 'bg-yellow-400' : 'bg-red-400'
                        }`}></div>
                        <span className="text-sm font-medium">
                          {status.responseTime ? `${status.responseTime}ms` : 'OK'}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Top Failures */}
              <div className="card">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Top Failures</h3>
                <div className="space-y-3">
                  {stats.topFailures.map((failure, index) => (
                    <div key={index} className="flex items-center justify-between">
                      <div>
                        <p className="text-sm font-medium text-gray-900">{failure.test}</p>
                        <p className="text-xs text-gray-500">
                          Last: {new Date(failure.lastFailure).toLocaleString()}
                        </p>
                      </div>
                      <span className="bg-red-100 text-red-700 px-2 py-1 rounded-full text-xs font-medium">
                        {failure.count}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Quick Actions */}
              <div className="card">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Quick Actions</h3>
                <div className="space-y-2">
                  <button className="w-full btn-primary text-left">
                    <PlayIcon className="w-4 h-4 mr-2" />
                    Execute Test Plan
                  </button>
                  <button className="w-full btn-secondary text-left">
                    <DocumentTextIcon className="w-4 h-4 mr-2" />
                    Create Test Plan
                  </button>
                  <button className="w-full btn-secondary text-left">
                    <ChartBarIcon className="w-4 h-4 mr-2" />
                    Generate Report
                  </button>
                </div>
              </div>
            </div>
          </div>
        </main>
      </div>
    </div>
  )
}