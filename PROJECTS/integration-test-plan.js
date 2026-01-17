/**
 * CLAUDETECHMAP - Integration Test Plan
 * Comprehensive test suite for validating module interactions and system integration
 */

const { describe, it, beforeEach, afterEach, beforeAll, afterAll } = require('@jest/globals');
const supertest = require('supertest');
const WebSocket = require('ws');
const { Builder, By, until } = require('selenium-webdriver');

// Test Configuration
const TEST_CONFIG = {
  api: {
    baseUrl: process.env.API_BASE_URL || 'http://localhost:3001',
    timeout: 30000
  },
  frontend: {
    baseUrl: process.env.FRONTEND_BASE_URL || 'http://localhost:3000',
    timeout: 30000
  },
  websocket: {
    url: process.env.WS_URL || 'ws://localhost:3001/ws'
  },
  database: {
    testDb: process.env.TEST_DB || 'claudetechmap_test'
  }
};

// Test Data Factory
class TestDataFactory {
  static createUser(overrides = {}) {
    return {
      id: `user_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      email: `test.${Date.now()}@example.com`,
      username: `testuser${Date.now()}`,
      password: 'TestPassword123!',
      profile: {
        firstName: 'Test',
        lastName: 'User',
        preferences: {
          theme: 'dark',
          notifications: true
        }
      },
      ...overrides
    };
  }

  static createProject(userId, overrides = {}) {
    return {
      id: `project_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      name: `Test Project ${Date.now()}`,
      description: 'Integration test project',
      ownerId: userId,
      collaborators: [],
      technologies: ['React', 'Node.js', 'PostgreSQL'],
      status: 'active',
      createdAt: new Date().toISOString(),
      ...overrides
    };
  }

  static createTask(projectId, overrides = {}) {
    return {
      id: `task_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      projectId,
      title: `Integration Test Task ${Date.now()}`,
      description: 'Test task for integration testing',
      status: 'todo',
      priority: 'medium',
      assignee: null,
      dueDate: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString(),
      ...overrides
    };
  }
}

// Integration Test Suite: Frontend-Backend Integration
describe('Frontend-Backend Integration Tests', () => {
  let app, api, driver;
  let testUser, authToken;

  beforeAll(async () => {
    // Initialize test environment
    driver = await new Builder().forBrowser('chrome').build();
    api = supertest(TEST_CONFIG.api.baseUrl);
  });

  afterAll(async () => {
    if (driver) await driver.quit();
  });

  beforeEach(async () => {
    // Create test user and authenticate
    testUser = TestDataFactory.createUser();
    const registerResponse = await api
      .post('/api/auth/register')
      .send(testUser)
      .expect(201);

    const loginResponse = await api
      .post('/api/auth/login')
      .send({
        email: testUser.email,
        password: testUser.password
      })
      .expect(200);

    authToken = loginResponse.body.token;
  });

  describe('API Communication Integration', () => {
    it('should handle complete CRUD operations with proper error handling', async () => {
      // Create project via API
      const project = TestDataFactory.createProject(testUser.id);
      const createResponse = await api
        .post('/api/projects')
        .set('Authorization', `Bearer ${authToken}`)
        .send(project)
        .expect(201);

      const createdProject = createResponse.body;
      expect(createdProject.id).toBeDefined();
      expect(createdProject.name).toBe(project.name);

      // Read project via API
      const readResponse = await api
        .get(`/api/projects/${createdProject.id}`)
        .set('Authorization', `Bearer ${authToken}`)
        .expect(200);

      expect(readResponse.body).toMatchObject(createdProject);

      // Update project via API
      const updatedData = { name: 'Updated Project Name' };
      const updateResponse = await api
        .put(`/api/projects/${createdProject.id}`)
        .set('Authorization', `Bearer ${authToken}`)
        .send(updatedData)
        .expect(200);

      expect(updateResponse.body.name).toBe(updatedData.name);

      // Delete project via API
      await api
        .delete(`/api/projects/${createdProject.id}`)
        .set('Authorization', `Bearer ${authToken}`)
        .expect(204);

      // Verify deletion
      await api
        .get(`/api/projects/${createdProject.id}`)
        .set('Authorization', `Bearer ${authToken}`)
        .expect(404);
    });

    it('should handle API rate limiting and retry logic', async () => {
      const requests = [];
      const maxRequests = 100;

      // Send multiple rapid requests to trigger rate limiting
      for (let i = 0; i < maxRequests; i++) {
        requests.push(
          api
            .get('/api/projects')
            .set('Authorization', `Bearer ${authToken}`)
        );
      }

      const responses = await Promise.allSettled(requests);
      const rateLimitedResponses = responses.filter(
        response => response.status === 'fulfilled' && response.value.status === 429
      );

      expect(rateLimitedResponses.length).toBeGreaterThan(0);

      // Test retry mechanism after rate limit
      await new Promise(resolve => setTimeout(resolve, 1000));

      const retryResponse = await api
        .get('/api/projects')
        .set('Authorization', `Bearer ${authToken}`)
        .expect(200);

      expect(retryResponse.body).toBeDefined();
    });

    it('should handle network failures gracefully', async () => {
      // Test timeout handling
      const timeoutPromise = api
        .get('/api/slow-endpoint')
        .set('Authorization', `Bearer ${authToken}`)
        .timeout(1000);

      await expect(timeoutPromise).rejects.toThrow();

      // Test invalid endpoint handling
      const invalidResponse = await api
        .get('/api/nonexistent')
        .set('Authorization', `Bearer ${authToken}`)
        .expect(404);

      expect(invalidResponse.body.error).toBeDefined();
    });
  });

  describe('Authentication Flow Integration', () => {
    it('should handle complete authentication lifecycle', async () => {
      await driver.get(TEST_CONFIG.frontend.baseUrl);

      // Navigate to login page
      const loginLink = await driver.findElement(By.css('[data-testid="login-link"]'));
      await loginLink.click();

      // Fill login form
      const emailInput = await driver.wait(
        until.elementLocated(By.css('[data-testid="email-input"]')),
        5000
      );
      const passwordInput = await driver.findElement(By.css('[data-testid="password-input"]'));
      const loginButton = await driver.findElement(By.css('[data-testid="login-button"]'));

      await emailInput.sendKeys(testUser.email);
      await passwordInput.sendKeys(testUser.password);
      await loginButton.click();

      // Verify successful login
      const dashboard = await driver.wait(
        until.elementLocated(By.css('[data-testid="dashboard"]')),
        10000
      );
      expect(await dashboard.isDisplayed()).toBe(true);

      // Verify token storage
      const token = await driver.executeScript('return localStorage.getItem("auth_token")');
      expect(token).toBeTruthy();

      // Verify API calls include auth token
      const userInfo = await driver.executeScript(`
        return fetch('${TEST_CONFIG.api.baseUrl}/api/user/profile', {
          headers: { 'Authorization': 'Bearer ' + localStorage.getItem('auth_token') }
        }).then(res => res.json())
      `);
      expect(userInfo.email).toBe(testUser.email);
    });

    it('should handle token refresh seamlessly', async () => {
      // Login and get initial token
      await driver.get(`${TEST_CONFIG.frontend.baseUrl}/login`);

      const emailInput = await driver.findElement(By.css('[data-testid="email-input"]'));
      const passwordInput = await driver.findElement(By.css('[data-testid="password-input"]'));
      const loginButton = await driver.findElement(By.css('[data-testid="login-button"]'));

      await emailInput.sendKeys(testUser.email);
      await passwordInput.sendKeys(testUser.password);
      await loginButton.click();

      const initialToken = await driver.executeScript('return localStorage.getItem("auth_token")');

      // Simulate token expiry by manipulating storage
      await driver.executeScript(`
        localStorage.setItem('auth_token', 'expired_token');
        localStorage.setItem('refresh_token', '${loginResponse.body.refreshToken}');
      `);

      // Make API call that should trigger refresh
      const result = await driver.executeScript(`
        return fetch('${TEST_CONFIG.api.baseUrl}/api/user/profile', {
          headers: { 'Authorization': 'Bearer expired_token' }
        }).then(res => res.status)
      `);

      // Verify token was refreshed
      const newToken = await driver.executeScript('return localStorage.getItem("auth_token")');
      expect(newToken).not.toBe('expired_token');
      expect(newToken).not.toBe(initialToken);
    });

    it('should handle logout and session cleanup', async () => {
      await driver.get(TEST_CONFIG.frontend.baseUrl);

      // Login first
      await driver.get(`${TEST_CONFIG.frontend.baseUrl}/login`);
      const emailInput = await driver.findElement(By.css('[data-testid="email-input"]'));
      const passwordInput = await driver.findElement(By.css('[data-testid="password-input"]'));
      const loginButton = await driver.findElement(By.css('[data-testid="login-button"]'));

      await emailInput.sendKeys(testUser.email);
      await passwordInput.sendKeys(testUser.password);
      await loginButton.click();

      // Verify logged in state
      const dashboard = await driver.wait(
        until.elementLocated(By.css('[data-testid="dashboard"]')),
        5000
      );
      expect(await dashboard.isDisplayed()).toBe(true);

      // Logout
      const userMenu = await driver.findElement(By.css('[data-testid="user-menu"]'));
      await userMenu.click();

      const logoutButton = await driver.findElement(By.css('[data-testid="logout-button"]'));
      await logoutButton.click();

      // Verify session cleanup
      const token = await driver.executeScript('return localStorage.getItem("auth_token")');
      expect(token).toBeNull();

      // Verify redirect to login
      const currentUrl = await driver.getCurrentUrl();
      expect(currentUrl).toContain('/login');
    });
  });

  describe('Data Synchronization Integration', () => {
    it('should maintain data consistency across multiple clients', async () => {
      // Create WebSocket connections for two clients
      const ws1 = new WebSocket(TEST_CONFIG.websocket.url, {
        headers: { 'Authorization': `Bearer ${authToken}` }
      });
      const ws2 = new WebSocket(TEST_CONFIG.websocket.url, {
        headers: { 'Authorization': `Bearer ${authToken}` }
      });

      const ws1Messages = [];
      const ws2Messages = [];

      ws1.on('message', (data) => ws1Messages.push(JSON.parse(data)));
      ws2.on('message', (data) => ws2Messages.push(JSON.parse(data)));

      await Promise.all([
        new Promise(resolve => ws1.on('open', resolve)),
        new Promise(resolve => ws2.on('open', resolve))
      ]);

      // Create project via API
      const project = TestDataFactory.createProject(testUser.id);
      const createResponse = await api
        .post('/api/projects')
        .set('Authorization', `Bearer ${authToken}`)
        .send(project)
        .expect(201);

      // Wait for WebSocket notifications
      await new Promise(resolve => setTimeout(resolve, 1000));

      // Verify both clients received the update
      expect(ws1Messages).toContainEqual(
        expect.objectContaining({
          type: 'PROJECT_CREATED',
          payload: expect.objectContaining({ id: createResponse.body.id })
        })
      );

      expect(ws2Messages).toContainEqual(
        expect.objectContaining({
          type: 'PROJECT_CREATED',
          payload: expect.objectContaining({ id: createResponse.body.id })
        })
      );

      ws1.close();
      ws2.close();
    });

    it('should handle offline/online synchronization', async () => {
      await driver.get(`${TEST_CONFIG.frontend.baseUrl}/dashboard`);

      // Login first
      await driver.get(`${TEST_CONFIG.frontend.baseUrl}/login`);
      const emailInput = await driver.findElement(By.css('[data-testid="email-input"]'));
      const passwordInput = await driver.findElement(By.css('[data-testid="password-input"]'));
      const loginButton = await driver.findElement(By.css('[data-testid="login-button"]'));

      await emailInput.sendKeys(testUser.email);
      await passwordInput.sendKeys(testUser.password);
      await loginButton.click();

      // Simulate offline mode
      await driver.executeScript('window.navigator.serviceWorker.controller.postMessage({type: "OFFLINE_MODE"})');

      // Create project while offline
      const createButton = await driver.findElement(By.css('[data-testid="create-project-button"]'));
      await createButton.click();

      const nameInput = await driver.findElement(By.css('[data-testid="project-name-input"]'));
      const saveButton = await driver.findElement(By.css('[data-testid="save-project-button"]'));

      await nameInput.sendKeys('Offline Project');
      await saveButton.click();

      // Verify offline indicator
      const offlineIndicator = await driver.findElement(By.css('[data-testid="offline-indicator"]'));
      expect(await offlineIndicator.isDisplayed()).toBe(true);

      // Simulate going back online
      await driver.executeScript('window.navigator.serviceWorker.controller.postMessage({type: "ONLINE_MODE"})');

      // Wait for synchronization
      await driver.wait(
        until.elementLocated(By.css('[data-testid="sync-complete"]')),
        10000
      );

      // Verify data was synchronized to server
      const projects = await api
        .get('/api/projects')
        .set('Authorization', `Bearer ${authToken}`)
        .expect(200);

      const offlineProject = projects.body.find(p => p.name === 'Offline Project');
      expect(offlineProject).toBeDefined();
    });
  });

  describe('Error Handling Integration', () => {
    it('should handle cascading errors gracefully', async () => {
      // Create a scenario that causes multiple interconnected errors

      // 1. Database connection error simulation
      const dbErrorResponse = await api
        .get('/api/projects')
        .set('Authorization', `Bearer invalid_token`)
        .expect(401);

      expect(dbErrorResponse.body.error).toContain('authentication');

      // 2. Frontend error handling
      await driver.get(`${TEST_CONFIG.frontend.baseUrl}/dashboard`);

      // Inject invalid token to trigger frontend error handling
      await driver.executeScript('localStorage.setItem("auth_token", "invalid_token")');

      // Refresh to trigger API calls with invalid token
      await driver.navigate().refresh();

      // Verify error boundary catches the error
      const errorBoundary = await driver.wait(
        until.elementLocated(By.css('[data-testid="error-boundary"]')),
        5000
      );
      expect(await errorBoundary.isDisplayed()).toBe(true);

      // 3. Test recovery mechanism
      const retryButton = await driver.findElement(By.css('[data-testid="retry-button"]'));
      await retryButton.click();

      // Should redirect to login
      const currentUrl = await driver.getCurrentUrl();
      expect(currentUrl).toContain('/login');
    });

    it('should handle API timeout errors with proper fallbacks', async () => {
      await driver.get(`${TEST_CONFIG.frontend.baseUrl}/dashboard`);

      // Mock slow API response
      await driver.executeScript(`
        const originalFetch = window.fetch;
        window.fetch = function(url, options) {
          if (url.includes('/api/projects')) {
            return new Promise(resolve => setTimeout(() => resolve(originalFetch(url, options)), 35000));
          }
          return originalFetch(url, options);
        };
      `);

      // Trigger API call
      const projectsButton = await driver.findElement(By.css('[data-testid="load-projects-button"]'));
      await projectsButton.click();

      // Verify loading state
      const loadingSpinner = await driver.findElement(By.css('[data-testid="loading-spinner"]'));
      expect(await loadingSpinner.isDisplayed()).toBe(true);

      // Wait for timeout and verify fallback UI
      const timeoutMessage = await driver.wait(
        until.elementLocated(By.css('[data-testid="timeout-message"]')),
        40000
      );
      expect(await timeoutMessage.isDisplayed()).toBe(true);

      // Verify cached data is shown if available
      const cachedDataIndicator = await driver.findElement(By.css('[data-testid="cached-data-indicator"]'));
      expect(await cachedDataIndicator.isDisplayed()).toBe(true);
    });
  });
});