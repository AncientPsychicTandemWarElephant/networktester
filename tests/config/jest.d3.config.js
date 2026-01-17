module.exports = {
  displayName: 'D3.js Integration Tests',
  testMatch: [
    '<rootDir>/tests/integration/d3/**/*.test.ts'
  ],

  // Environment setup
  testEnvironment: 'node',
  setupFilesAfterEnv: [
    '<rootDir>/tests/setup/d3TestSetup.ts'
  ],

  // Module resolution
  moduleNameMapping: {
    '^@/(.*)$': '<rootDir>/src/$1',
    '^@tests/(.*)$': '<rootDir>/tests/$1'
  },

  // Transform configuration
  transform: {
    '^.+\\.tsx?$': ['ts-jest', {
      tsconfig: '<rootDir>/tests/tsconfig.json'
    }]
  },

  // Coverage configuration
  collectCoverage: true,
  coverageDirectory: '<rootDir>/coverage/d3-integration',
  coverageReporters: [
    'text',
    'html',
    'json-summary',
    'lcov'
  ],
  collectCoverageFrom: [
    'src/**/*.ts',
    '!src/**/*.d.ts',
    '!src/**/*.test.ts',
    '!src/**/*.spec.ts'
  ],
  coverageThreshold: {
    global: {
      branches: 80,
      functions: 80,
      lines: 80,
      statements: 80
    }
  },

  // Test execution configuration
  testTimeout: 30000, // 30 seconds for integration tests
  maxWorkers: '50%', // Use half available CPU cores
  workerThreads: true,

  // Memory and performance
  logHeapUsage: true,
  detectOpenHandles: true,
  detectLeaks: true,

  // Reporters
  reporters: [
    'default',
    ['jest-html-reporters', {
      publicPath: '<rootDir>/test-reports/d3-integration',
      filename: 'report.html',
      expand: true,
      hideIcon: false,
      pageTitle: 'D3.js Integration Test Report'
    }],
    ['jest-junit', {
      outputDirectory: '<rootDir>/test-reports/d3-integration',
      outputName: 'junit.xml',
      classNameTemplate: 'D3Integration.{classname}',
      titleTemplate: '{title}',
      ancestorSeparator: ' › ',
      usePathForSuiteName: true
    }]
  ],

  // Global setup and teardown
  globalSetup: '<rootDir>/tests/setup/d3GlobalSetup.ts',
  globalTeardown: '<rootDir>/tests/setup/d3GlobalTeardown.ts',

  // Additional Jest configuration
  verbose: true,
  bail: false,
  errorOnDeprecated: true,

  // Custom matchers and utilities
  setupFilesAfterEnv: [
    '<rootDir>/tests/setup/d3TestSetup.ts',
    '<rootDir>/tests/matchers/d3CustomMatchers.ts'
  ],

  // Mock configuration
  clearMocks: true,
  restoreMocks: true,
  resetMocks: true,

  // File watching (for development)
  watchPathIgnorePatterns: [
    '<rootDir>/node_modules/',
    '<rootDir>/coverage/',
    '<rootDir>/test-reports/'
  ],

  // Performance monitoring
  slowTestThreshold: 5000, // 5 seconds

  // Node.js specific configuration for D3 testing
  testEnvironmentOptions: {
    // Enable experimental features if needed
  },

  // Dependencies that should not be mocked
  transformIgnorePatterns: [
    'node_modules/(?!(d3|d3-.*)/)'
  ]
};