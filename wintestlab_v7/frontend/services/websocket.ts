import { io, Socket } from 'socket.io-client'
import { WebSocketMessage } from '@/types'

class WebSocketService {
  private socket: Socket | null = null
  private reconnectAttempts = 0
  private maxReconnectAttempts = 5
  private reconnectDelay = 1000

  connect(url: string = 'ws://localhost:3000') {
    if (this.socket?.connected) {
      return this.socket
    }

    this.socket = io(url, {
      transports: ['websocket', 'polling'],
      upgrade: true,
      rememberUpgrade: true,
      timeout: 20000,
    })

    this.setupEventHandlers()
    return this.socket
  }

  private setupEventHandlers() {
    if (!this.socket) return

    this.socket.on('connect', () => {
      console.log('✅ WebSocket connected to WinTestLab backend')
      this.reconnectAttempts = 0
    })

    this.socket.on('disconnect', (reason) => {
      console.log('🔌 WebSocket disconnected:', reason)
      this.handleReconnection()
    })

    this.socket.on('connect_error', (error) => {
      console.error('❌ WebSocket connection error:', error)
      this.handleReconnection()
    })

    // WinTestLab-specific events
    this.socket.on('test_execution_update', (data) => {
      this.handleMessage({
        type: 'execution_update',
        data,
        timestamp: new Date().toISOString()
      })
    })

    this.socket.on('system_health_update', (data) => {
      this.handleMessage({
        type: 'system_health',
        data,
        timestamp: new Date().toISOString()
      })
    })

    this.socket.on('browser_session_event', (data) => {
      this.handleMessage({
        type: 'browser_event',
        data,
        timestamp: new Date().toISOString()
      })
    })

    this.socket.on('test_completed', (data) => {
      this.handleMessage({
        type: 'test_complete',
        data,
        timestamp: new Date().toISOString()
      })
    })
  }

  private handleReconnection() {
    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++
      const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1)
      
      console.log(`🔄 Attempting to reconnect (${this.reconnectAttempts}/${this.maxReconnectAttempts}) in ${delay}ms`)
      
      setTimeout(() => {
        this.socket?.connect()
      }, delay)
    } else {
      console.error('❌ Max reconnection attempts reached')
    }
  }

  private messageHandlers: Map<string, Set<(message: WebSocketMessage) => void>> = new Map()

  private handleMessage(message: WebSocketMessage) {
    const handlers = this.messageHandlers.get(message.type)
    if (handlers) {
      handlers.forEach(handler => handler(message))
    }
  }

  // Subscribe to specific message types
  subscribe(messageType: string, handler: (message: WebSocketMessage) => void) {
    if (!this.messageHandlers.has(messageType)) {
      this.messageHandlers.set(messageType, new Set())
    }
    this.messageHandlers.get(messageType)!.add(handler)

    // Return unsubscribe function
    return () => {
      const handlers = this.messageHandlers.get(messageType)
      if (handlers) {
        handlers.delete(handler)
        if (handlers.size === 0) {
          this.messageHandlers.delete(messageType)
        }
      }
    }
  }

  // Send messages to backend
  emit(event: string, data: any) {
    if (this.socket?.connected) {
      this.socket.emit(event, data)
    } else {
      console.warn('⚠️ WebSocket not connected, message not sent:', event, data)
    }
  }

  // Execute test plan via WebSocket
  executeTestPlan(testPlanId: string, config: any) {
    this.emit('execute_test_plan', { testPlanId, config })
  }

  // Stop test execution
  stopExecution(executionId: string) {
    this.emit('stop_execution', { executionId })
  }

  // Request system health update
  requestHealthUpdate() {
    this.emit('request_health_update', {})
  }

  // Join execution room for real-time updates
  joinExecutionRoom(executionId: string) {
    this.emit('join_execution_room', { executionId })
  }

  // Leave execution room
  leaveExecutionRoom(executionId: string) {
    this.emit('leave_execution_room', { executionId })
  }

  disconnect() {
    if (this.socket) {
      this.socket.disconnect()
      this.socket = null
    }
    this.messageHandlers.clear()
    this.reconnectAttempts = 0
  }

  get isConnected(): boolean {
    return this.socket?.connected || false
  }

  get connectionState(): string {
    if (!this.socket) return 'disconnected'
    if (this.socket.connected) return 'connected'
    if (this.socket.connecting) return 'connecting'
    return 'disconnected'
  }
}

// Create singleton instance
const wsService = new WebSocketService()

export default wsService

// React hook for using WebSocket in components
export function useWebSocket() {
  return {
    connect: (url?: string) => wsService.connect(url),
    subscribe: (type: string, handler: (message: WebSocketMessage) => void) => 
      wsService.subscribe(type, handler),
    emit: (event: string, data: any) => wsService.emit(event, data),
    executeTestPlan: (testPlanId: string, config: any) => 
      wsService.executeTestPlan(testPlanId, config),
    stopExecution: (executionId: string) => wsService.stopExecution(executionId),
    requestHealthUpdate: () => wsService.requestHealthUpdate(),
    joinExecutionRoom: (executionId: string) => wsService.joinExecutionRoom(executionId),
    leaveExecutionRoom: (executionId: string) => wsService.leaveExecutionRoom(executionId),
    isConnected: wsService.isConnected,
    connectionState: wsService.connectionState,
    disconnect: () => wsService.disconnect()
  }
}