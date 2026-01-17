'use client'

import { useState, useEffect } from 'react'
import Sidebar from '@/components/Sidebar'
import Header from '@/components/Header'
import {
  PlayIcon,
  PauseIcon,
  StopIcon,
  CogIcon,
  EyeIcon,
  DocumentTextIcon,
  ClockIcon
} from '@heroicons/react/24/outline'
import { TestPlan, ExecuteTestForm, BrowserSession } from '@/types'

// Mock data
const mockTestPlans: TestPlan[] = [
  {
    id: 'plan_001',
    name: 'Login & Authentication Tests',
    description: 'Comprehensive testing of login functionality',
    testCases: [
      {
        id: 'case_001',
        name: 'Valid Login Test',
        description: 'Test login with valid credentials',
        priority: 'high',
        steps: [],
        expectedResult: 'User should be logged in successfully',
        tags: ['authentication', 'login'],
        estimatedDuration: 120
      },
      {
        id: 'case_002',
        name: 'Invalid Login Test',
        description: 'Test login with invalid credentials',
        priority: 'high',
        steps: [],
        expectedResult: 'Error message should be displayed',
        tags: ['authentication', 'validation'],
        estimatedDuration: 90
      }
    ],
    environment: 'production',
    tags: ['authentication', 'smoke'],
    createdAt: '2024-01-01T00:00:00Z',
    updatedAt: '2024-01-01T00:00:00Z',
    status: 'active'
  },
  {
    id: 'plan_002',
    name: 'E-commerce Checkout Flow',
    description: 'End-to-end checkout process testing',
    testCases: [
      {
        id: 'case_003',
        name: 'Add to Cart Test',
        description: 'Test adding products to cart',
        priority: 'high',
        steps: [],
        expectedResult: 'Products added to cart successfully',
        tags: ['ecommerce', 'cart'],
        estimatedDuration: 180
      },
      {
        id: 'case_004',
        name: 'Payment Processing Test',
        description: 'Test payment gateway integration',
        priority: 'critical',
        steps: [],
        expectedResult: 'Payment processed successfully',
        tags: ['payment', 'integration'],
        estimatedDuration: 300
      }
    ],
    environment: 'staging',
    tags: ['ecommerce', 'regression'],
    createdAt: '2024-01-01T00:00:00Z',
    updatedAt: '2024-01-01T00:00:00Z',
    status: 'active'
  }
]

const mockBrowserSessions: BrowserSession[] = [
  {
    id: 'session_001',
    browserType: 'chromium',
    status: 'idle',
    startTime: '2024-01-01T10:00:00Z',
    currentUrl: 'https://example.com'
  },
  {
    id: 'session_002',
    browserType: 'firefox',
    status: 'busy',
    startTime: '2024-01-01T10:05:00Z',
    currentUrl: 'https://staging.example.com',
    testExecutionId: 'exec_001'
  }
]

export default function ExecuteTests() {
  const [selectedPlan, setSelectedPlan] = useState<string>('')
  const [form, setForm] = useState<ExecuteTestForm>({
    testPlanId: '',
    browserType: 'chromium',
    environment: 'production',
    parallelExecutions: 1,
    retryAttempts: 1,
    captureScreenshots: true,
    captureLogs: true
  })
  const [isExecuting, setIsExecuting] = useState(false)
  const [executionProgress, setExecutionProgress] = useState(0)
  const [currentTest, setCurrentTest] = useState<string>('')

  const handleExecute = async () => {
    setIsExecuting(true)
    setExecutionProgress(0)
    
    // Simulate test execution
    const selectedTestPlan = mockTestPlans.find(plan => plan.id === form.testPlanId)
    if (selectedTestPlan) {
      const totalTests = selectedTestPlan.testCases.length
      
      for (let i = 0; i < totalTests; i++) {
        setCurrentTest(selectedTestPlan.testCases[i].name)
        
        // Simulate test execution time
        for (let progress = 0; progress <= 100; progress += 10) {
          setExecutionProgress(((i * 100) + progress) / totalTests)
          await new Promise(resolve => setTimeout(resolve, 200))
        }
      }
    }
    
    setIsExecuting(false)
    setExecutionProgress(100)
    setCurrentTest('Execution completed')
  }

  const handleStop = () => {
    setIsExecuting(false)
    setExecutionProgress(0)
    setCurrentTest('Execution stopped')
  }

  const selectedTestPlan = mockTestPlans.find(plan => plan.id === form.testPlanId)
  const estimatedDuration = selectedTestPlan?.testCases.reduce((total, test) => total + test.estimatedDuration, 0) || 0

  return (
    <div className="flex h-screen bg-gray-50">
      <Sidebar />
      
      <div className="flex-1 flex flex-col overflow-hidden">
        <Header 
          title="Execute Tests" 
          subtitle="Run test plans and monitor execution"
        />
        
        <main className="flex-1 overflow-y-auto p-6">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Configuration Panel */}
            <div className="lg:col-span-2 space-y-6">
              {/* Test Plan Selection */}
              <div className="card">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Select Test Plan</h3>
                
                <div className="grid grid-cols-1 gap-4">
                  {mockTestPlans.map((plan) => (
                    <div
                      key={plan.id}
                      className={`border rounded-lg p-4 cursor-pointer transition-all ${
                        form.testPlanId === plan.id
                          ? 'border-primary-500 bg-primary-50'
                          : 'border-gray-200 hover:border-gray-300'
                      }`}
                      onClick={() => setForm({ ...form, testPlanId: plan.id })}
                    >
                      <div className="flex items-start justify-between">
                        <div className="flex-1">
                          <h4 className="font-medium text-gray-900">{plan.name}</h4>
                          <p className="text-sm text-gray-600 mt-1">{plan.description}</p>
                          <div className="flex items-center space-x-4 mt-2">
                            <span className="text-sm text-gray-500">
                              {plan.testCases.length} test cases
                            </span>
                            <span className="text-sm text-gray-500">
                              {plan.environment}
                            </span>
                            <div className="flex space-x-1">
                              {plan.tags.map((tag) => (
                                <span key={tag} className="bg-gray-100 text-gray-600 px-2 py-1 rounded text-xs">
                                  {tag}
                                </span>
                              ))}
                            </div>
                          </div>
                        </div>
                        <input
                          type="radio"
                          checked={form.testPlanId === plan.id}
                          onChange={() => setForm({ ...form, testPlanId: plan.id })}
                          className="w-4 h-4 text-primary-600 focus:ring-primary-500"
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Execution Configuration */}
              <div className="card">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Execution Configuration</h3>
                
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Browser Type
                    </label>
                    <select
                      value={form.browserType}
                      onChange={(e) => setForm({ ...form, browserType: e.target.value as any })}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                    >
                      <option value="chromium">Chromium</option>
                      <option value="firefox">Firefox</option>
                      <option value="webkit">WebKit</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Environment
                    </label>
                    <select
                      value={form.environment}
                      onChange={(e) => setForm({ ...form, environment: e.target.value })}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                    >
                      <option value="production">Production</option>
                      <option value="staging">Staging</option>
                      <option value="development">Development</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Parallel Executions
                    </label>
                    <input
                      type="number"
                      min="1"
                      max="5"
                      value={form.parallelExecutions}
                      onChange={(e) => setForm({ ...form, parallelExecutions: parseInt(e.target.value) })}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Retry Attempts
                    </label>
                    <input
                      type="number"
                      min="0"
                      max="3"
                      value={form.retryAttempts}
                      onChange={(e) => setForm({ ...form, retryAttempts: parseInt(e.target.value) })}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                    />
                  </div>
                </div>

                <div className="mt-4 space-y-3">
                  <div className="flex items-center">
                    <input
                      type="checkbox"
                      checked={form.captureScreenshots}
                      onChange={(e) => setForm({ ...form, captureScreenshots: e.target.checked })}
                      className="w-4 h-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                    />
                    <label className="ml-2 text-sm text-gray-700">
                      Capture Screenshots
                    </label>
                  </div>

                  <div className="flex items-center">
                    <input
                      type="checkbox"
                      checked={form.captureLogs}
                      onChange={(e) => setForm({ ...form, captureLogs: e.target.checked })}
                      className="w-4 h-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                    />
                    <label className="ml-2 text-sm text-gray-700">
                      Capture Console Logs
                    </label>
                  </div>
                </div>
              </div>

              {/* Execution Progress */}
              {(isExecuting || executionProgress > 0) && (
                <div className="card">
                  <h3 className="text-lg font-semibold text-gray-900 mb-4">Execution Progress</h3>
                  
                  <div className="space-y-4">
                    <div>
                      <div className="flex justify-between text-sm text-gray-600 mb-2">
                        <span>Progress: {Math.round(executionProgress)}%</span>
                        <span>{currentTest}</span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-primary-600 h-2 rounded-full transition-all duration-300"
                          style={{ width: `${executionProgress}%` }}
                        ></div>
                      </div>
                    </div>

                    <div className="flex items-center space-x-4 text-sm text-gray-600">
                      <div className="flex items-center">
                        <ClockIcon className="w-4 h-4 mr-1" />
                        <span>Elapsed: 2m 15s</span>
                      </div>
                      <div className="flex items-center">
                        <EyeIcon className="w-4 h-4 mr-1" />
                        <span>Screenshots: 8</span>
                      </div>
                    </div>

                    {isExecuting && (
                      <div className="flex space-x-2">
                        <button
                          onClick={handleStop}
                          className="btn-danger"
                        >
                          <StopIcon className="w-4 h-4 mr-2" />
                          Stop Execution
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* Sidebar */}
            <div className="space-y-6">
              {/* Execution Summary */}
              <div className="card">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Execution Summary</h3>
                
                {selectedTestPlan ? (
                  <div className="space-y-3">
                    <div className="flex justify-between">
                      <span className="text-sm text-gray-600">Test Cases:</span>
                      <span className="text-sm font-medium">{selectedTestPlan.testCases.length}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-sm text-gray-600">Estimated Time:</span>
                      <span className="text-sm font-medium">
                        {Math.floor(estimatedDuration / 60)}m {estimatedDuration % 60}s
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-sm text-gray-600">Browser:</span>
                      <span className="text-sm font-medium capitalize">{form.browserType}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-sm text-gray-600">Environment:</span>
                      <span className="text-sm font-medium">{form.environment}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-sm text-gray-600">Parallel:</span>
                      <span className="text-sm font-medium">{form.parallelExecutions}</span>
                    </div>
                  </div>
                ) : (
                  <p className="text-sm text-gray-500">Select a test plan to see details</p>
                )}
              </div>

              {/* Execute Button */}
              <div className="card">
                <button
                  onClick={handleExecute}
                  disabled={!form.testPlanId || isExecuting}
                  className="w-full btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {isExecuting ? (
                    <>
                      <PauseIcon className="w-4 h-4 mr-2" />
                      Executing...
                    </>
                  ) : (
                    <>
                      <PlayIcon className="w-4 h-4 mr-2" />
                      Execute Tests
                    </>
                  )}
                </button>
                
                <p className="text-xs text-gray-500 mt-2 text-center">
                  Evidence will be saved to:<br />
                  \\\\10.0.0.24\\SharedFolder\\WinTestLab\\results\\
                </p>
              </div>

              {/* Active Browser Sessions */}
              <div className="card">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Browser Sessions</h3>
                
                <div className="space-y-2">
                  {mockBrowserSessions.map((session) => (
                    <div key={session.id} className="flex items-center justify-between p-2 bg-gray-50 rounded-lg">
                      <div>
                        <p className="text-sm font-medium capitalize">{session.browserType}</p>
                        <p className="text-xs text-gray-500">
                          {session.status === 'busy' ? 'Running test' : 'Idle'}
                        </p>
                      </div>
                      <div className={`w-2 h-2 rounded-full ${
                        session.status === 'busy' ? 'bg-blue-400 animate-pulse' : 'bg-green-400'
                      }`}></div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </main>
      </div>
    </div>
  )
}