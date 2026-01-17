const { pathsToModuleNameMapper } = require('ts-jest');

module.exports = {
  // Test environment
  testEnvironment: 'jsdom',

  // File extensions to consider
  moduleFileExtensions: ['ts', 'tsx', 'js', 'jsx', 'json'],

  // Transform configuration
  transform: {
    '^.+\\.(ts|tsx)$': 'ts-jest',
    '^.+\\.(js|jsx)$': 'babel-jest',
  },

  // Test file patterns
  testMatch: [
    '**/__tests__/**/*.(ts|tsx|js)',
    '**/*.(test|spec).(ts|tsx|js)',
  ],

  // Module name mapping for absolute imports
  moduleNameMapper: {
    '^@/(.*)$': '<rootDir>/src/$1',
    '^@test-utils/(.*)$': '<rootDir>/test-utils/$1',
    '\\.(css|less|scss|sass)$': 'identity-obj-proxy',
    '\\.(jpg|jpeg|png|gif|eot|otf|webp|svg|ttf|woff|woff2|mp4|webm|wav|mp3|m4a|aac|oga)$': 'jest-transform-stub',
  },

  // Setup files
  setupFilesAfterEnv: ['<rootDir>/test-utils/setup.ts'],

  // Coverage configuration
  collectCoverage: true,
  coverageDirectory: 'coverage',
  coverageReporters: ['text', 'lcov', 'html', 'json'],

  collectCoverageFrom: [
    'src/**/*.{ts,tsx}',
    '!src/**/*.d.ts',
    '!src/**/index.ts',
    '!src/**/*.stories.tsx',
    '!src/test-utils/**',
  ],

  // Coverage thresholds for comprehensive testing
  coverageThreshold: {
    global: {
      branches: 80,
      functions: 80,
      lines: 80,
      statements: 80,
    },
    './src/components/TechTreeVisualization.tsx': {
      branches: 85,
      functions: 90,
      lines: 85,
      statements: 85,
    },
    './src/components/Timeline.tsx': {
      branches: 85,
      functions: 90,
      lines: 85,
      statements: 85,
    },
    './src/store/GraphStore.ts': {
      branches: 90,
      functions: 95,
      lines: 90,
      statements: 90,
    },
    './src/utils/Export.ts': {
      branches: 80,
      functions: 85,
      lines: 80,
      statements: 80,
    },
  },

  // Test timeout for comprehensive parameter testing
  testTimeout: 30000, // 30 seconds for large dataset tests

  // Global test configuration
  globals: {
    'ts-jest': {
      tsconfig: {
        jsx: 'react-jsx',
        esModuleInterop: true,
        allowSyntheticDefaultImports: true,
      },
    },
  },

  // Module paths
  modulePaths: ['<rootDir>/src', '<rootDir>/'],

  // Ignore patterns
  testPathIgnorePatterns: [
    '<rootDir>/node_modules/',
    '<rootDir>/dist/',
    '<rootDir>/build/',
  ],

  // Watch plugins for development
  watchPlugins: [
    'jest-watch-typeahead/filename',
    'jest-watch-typeahead/testname',
  ],

  // Reporter configuration
  reporters: [
    'default',
    [
      'jest-junit',
      {
        outputDirectory: 'test-results',
        outputName: 'junit.xml',
        classNameTemplate: '{classname}',
        titleTemplate: '{title}',
        ancestorSeparator: ' › ',
        usePathForSuiteName: true,
      },
    ],
    [
      'jest-html-reporters',
      {
        publicPath: 'test-results',
        filename: 'test-report.html',
        expand: true,
        hideIcon: false,
        pageTitle: 'NEXXISTECHMAP Parameter Validation Tests',
        logoImgPath: undefined,
        inlineSource: false,
      },
    ],
  ],

  // Performance testing configuration
  maxWorkers: '50%', // Use half of available CPU cores

  // Error handling
  errorOnDeprecated: true,
  verbose: true,

  // Clear mocks between tests
  clearMocks: true,
  restoreMocks: true,

  // Mock reset configuration
  resetMocks: false,
  resetModules: false,

  // Test results processor for custom reporting
  testResultsProcessor: '<rootDir>/test-utils/resultsProcessor.js',

  // Custom test sequencer for parameter validation tests
  testSequencer: '<rootDir>/test-utils/testSequencer.js',

  // Project-specific test configurations
  projects: [
    {
      displayName: 'Parameter Validation Tests',
      testMatch: ['**/*.test.tsx'],
      setupFilesAfterEnv: ['<rootDir>/test-utils/parameterTestSetup.ts'],
    },
    {
      displayName: 'Performance Tests',
      testMatch: ['**/*.perf.test.tsx'],
      testTimeout: 60000, // 1 minute for performance tests
      setupFilesAfterEnv: ['<rootDir>/test-utils/performanceTestSetup.ts'],
    },
    {
      displayName: 'Integration Tests',
      testMatch: ['**/*.integration.test.tsx'],
      testTimeout: 45000,
    },
  ],

  // Custom environment variables for testing
  testEnvironmentOptions: {
    url: 'http://localhost:3000',
    userAgent: 'NEXXISTECHMAP-Test-Agent/1.0.0',
  },

  // Dependency extraction
  dependencyExtractor: '<rootDir>/test-utils/dependencyExtractor.js',

  // Snapshot configuration
  snapshotFormat: {
    escapeString: true,
    printBasicPrototype: true,
  },

  // Transform ignore patterns
  transformIgnorePatterns: [
    'node_modules/(?!(d3|d3-.*|internmap|delaunator|robust-predicates)/)',
  ],

  // Global setup and teardown
  globalSetup: '<rootDir>/test-utils/globalSetup.js',
  globalTeardown: '<rootDir>/test-utils/globalTeardown.js',

  // Memory management for large parameter testing
  maxConcurrency: 5,
  workerIdleMemoryLimit: '512MB',

  // Custom matchers
  setupFilesAfterEnv: ['<rootDir>/test-utils/customMatchers.ts'],
};