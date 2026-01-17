'use client'

import { createContext, useContext, useEffect, useState, ReactNode } from 'react'
import { useWebSocket } from '@/services/websocket'
import { WebSocketMessage, SystemHealth, TestExecution } from '@/types'
import toast from 'react-hot-toast'

interface WebSocketContextType {
  isConnected: boolean
  connectionState: string
  systemHealth: SystemHealth | null
  activeExecutions: TestExecution[]
  recentMessages: WebSocketMessage[]
}

const WebSocketContext = createContext<WebSocketContextType>({
  isConnected: false,
  connectionState: 'disconnected',
  systemHealth: null,
  activeExecutions: [],
  recentMessages: []
})

interface WebSocketProviderProps {
  children: ReactNode
}

export function WebSocketProvider({ children }: WebSocketProviderProps) {
  const ws = useWebSocket()
  const [isConnected, setIsConnected] = useState(false)
  const [connectionState, setConnectionState] = useState('disconnected')
  const [systemHealth, setSystemHealth] = useState<SystemHealth | null>(null)
  const [activeExecutions, setActiveExecutions] = useState<TestExecution[]>([])
  const [recentMessages, setRecentMessages] = useState<WebSocketMessage[]>([])

  useEffect(() => {
    // Connect to WebSocket when component mounts
    const socket = ws.connect('ws://localhost:3000')
    
    // Check connection status periodically
    const statusInterval = setInterval(() => {
      setIsConnected(ws.isConnected)
      setConnectionState(ws.connectionState)
    }, 1000)

    // Subscribe to system health updates
    const unsubscribeHealth = ws.subscribe('system_health', (message) => {
      setSystemHealth(message.data)
      addRecentMessage(message)
      
      // Show toast for critical health issues
      if (message.data.status === 'critical') {
        toast.error(`System health critical: ${message.data.healthScore}%`)
      } else if (message.data.status === 'warning') {
        toast.error(`System health warning: ${message.data.healthScore}%`)
      }
    })

    // Subscribe to execution updates
    const unsubscribeExecution = ws.subscribe('execution_update', (message) => {
      setActiveExecutions(prev => {
        const existing = prev.find(exec => exec.id === message.data.id)
        if (existing) {
          // Update existing execution
          return prev.map(exec => 
            exec.id === message.data.id ? { ...exec, ...message.data } : exec
          )
        } else {
          // Add new execution
          return [...prev, message.data]
        }
      })
      addRecentMessage(message)

      // Show toast for execution events
      if (message.data.status === 'failed') {
        toast.error(`Test failed: ${message.data.testCaseId}`)
      } else if (message.data.status === 'passed') {
        toast.success(`Test passed: ${message.data.testCaseId}`)
      }
    })

    // Subscribe to test completion
    const unsubscribeComplete = ws.subscribe('test_complete', (message) => {
      addRecentMessage(message)
      
      // Remove from active executions
      setActiveExecutions(prev => 
        prev.filter(exec => exec.id !== message.data.executionId)
      )

      // Show completion toast
      const { totalTests, passedTests, failedTests } = message.data
      if (failedTests > 0) {
        toast.error(`Tests completed: ${passedTests}/${totalTests} passed`)
      } else {
        toast.success(`All tests passed: ${passedTests}/${totalTests}`)
      }
    })

    // Subscribe to browser events
    const unsubscribeBrowser = ws.subscribe('browser_event', (message) => {
      addRecentMessage(message)
      
      if (message.data.event === 'crashed') {
        toast.error(`Browser session crashed: ${message.data.sessionId}`)
      } else if (message.data.event === 'started') {
        toast.success(`Browser session started: ${message.data.browserType}`)
      }
    })

    // Request initial health update
    setTimeout(() => {
      if (ws.isConnected) {
        ws.requestHealthUpdate()
      }
    }, 1000)

    return () => {
      clearInterval(statusInterval)
      unsubscribeHealth()
      unsubscribeExecution()
      unsubscribeComplete()
      unsubscribeBrowser()
      ws.disconnect()
    }
  }, [])

  const addRecentMessage = (message: WebSocketMessage) => {
    setRecentMessages(prev => [message, ...prev.slice(0, 49)]) // Keep last 50 messages
  }

  return (
    <WebSocketContext.Provider value={{
      isConnected,
      connectionState,
      systemHealth,
      activeExecutions,
      recentMessages
    }}>
      {children}
    </WebSocketContext.Provider>
  )
}

export function useWebSocketContext() {
  const context = useContext(WebSocketContext)
  if (!context) {
    throw new Error('useWebSocketContext must be used within a WebSocketProvider')
  }
  return context
}