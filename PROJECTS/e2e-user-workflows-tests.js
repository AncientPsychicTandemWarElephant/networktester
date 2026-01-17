/**
 * CLAUDETECHMAP - End-to-End User Workflow Tests
 * Complete user journey testing from registration to complex operations
 */

const { Builder, By, until, Key } = require('selenium-webdriver');
const { Options } = require('selenium-webdriver/chrome');
const supertest = require('supertest');

// Test Configuration
const E2E_CONFIG = {
  frontend: {
    baseUrl: process.env.E2E_BASE_URL || 'http://localhost:3000',
    timeout: 30000
  },
  api: {
    baseUrl: process.env.API_BASE_URL || 'http://localhost:3001'
  },
  browser: {
    headless: process.env.HEADLESS !== 'false',
    windowSize: { width: 1920, height: 1080 }
  }
};

// Page Object Models
class BasePage {
  constructor(driver) {
    this.driver = driver;
    this.baseUrl = E2E_CONFIG.frontend.baseUrl;
  }

  async waitForElement(selector, timeout = 10000) {
    return await this.driver.wait(
      until.elementLocated(By.css(selector)),
      timeout
    );
  }

  async waitForElementVisible(selector, timeout = 10000) {
    const element = await this.waitForElement(selector, timeout);
    await this.driver.wait(until.elementIsVisible(element), timeout);
    return element;
  }

  async clickElement(selector) {
    const element = await this.waitForElementVisible(selector);
    await this.driver.executeScript('arguments[0].scrollIntoView(true);', element);
    await element.click();
  }

  async typeText(selector, text, clear = true) {
    const element = await this.waitForElementVisible(selector);
    if (clear) {
      await element.clear();
    }
    await element.sendKeys(text);
  }

  async getText(selector) {
    const element = await this.waitForElement(selector);
    return await element.getText();
  }

  async waitForUrl(urlPattern, timeout = 10000) {
    await this.driver.wait(
      until.urlMatches(urlPattern),
      timeout
    );
  }
}

class LandingPage extends BasePage {
  async navigate() {
    await this.driver.get(this.baseUrl);
  }

  async clickGetStarted() {
    await this.clickElement('[data-testid="get-started-btn"]');
  }

  async clickLogin() {
    await this.clickElement('[data-testid="login-link"]');
  }

  async clickSignUp() {
    await this.clickElement('[data-testid="signup-link"]');
  }
}

class AuthPage extends BasePage {
  async fillLoginForm(email, password) {
    await this.typeText('[data-testid="email-input"]', email);
    await this.typeText('[data-testid="password-input"]', password);
  }

  async fillRegistrationForm(userData) {
    await this.typeText('[data-testid="first-name-input"]', userData.firstName);
    await this.typeText('[data-testid="last-name-input"]', userData.lastName);
    await this.typeText('[data-testid="email-input"]', userData.email);
    await this.typeText('[data-testid="password-input"]', userData.password);
    await this.typeText('[data-testid="confirm-password-input"]', userData.confirmPassword);
  }

  async submitLogin() {
    await this.clickElement('[data-testid="login-submit-btn"]');
  }

  async submitRegistration() {
    await this.clickElement('[data-testid="register-submit-btn"]');
  }

  async isLoggedIn() {
    try {
      await this.waitForUrl(/\/dashboard/, 5000);
      return true;
    } catch {
      return false;
    }
  }
}

class DashboardPage extends BasePage {
  async navigate() {
    await this.driver.get(`${this.baseUrl}/dashboard`);
  }

  async createProject(projectData) {
    await this.clickElement('[data-testid="create-project-btn"]');
    await this.typeText('[data-testid="project-name-input"]', projectData.name);
    await this.typeText('[data-testid="project-description-textarea"]', projectData.description);

    // Select technologies
    for (const tech of projectData.technologies) {
      await this.clickElement(`[data-testid="tech-${tech.toLowerCase()}"]`);
    }

    await this.clickElement('[data-testid="save-project-btn"]');
  }

  async getProjectCount() {
    const elements = await this.driver.findElements(By.css('[data-testid^="project-card-"]'));
    return elements.length;
  }

  async openProject(projectName) {
    await this.clickElement(`[data-testid="project-card-${projectName.toLowerCase().replace(/\s+/g, '-')}"]`);
  }
}

class ProjectPage extends BasePage {
  async createTask(taskData) {
    await this.clickElement('[data-testid="add-task-btn"]');
    await this.typeText('[data-testid="task-title-input"]', taskData.title);
    await this.typeText('[data-testid="task-description-textarea"]', taskData.description);

    // Set priority
    await this.clickElement('[data-testid="priority-dropdown"]');
    await this.clickElement(`[data-testid="priority-${taskData.priority}"]`);

    // Set due date
    if (taskData.dueDate) {
      await this.typeText('[data-testid="due-date-input"]', taskData.dueDate);
    }

    await this.clickElement('[data-testid="create-task-btn"]');
  }

  async updateTaskStatus(taskTitle, newStatus) {
    const taskSelector = `[data-testid="task-${taskTitle.toLowerCase().replace(/\s+/g, '-')}"]`;
    await this.clickElement(`${taskSelector} [data-testid="task-status-dropdown"]`);
    await this.clickElement(`[data-testid="status-${newStatus}"]`);
  }

  async getTaskCount() {
    const elements = await this.driver.findElements(By.css('[data-testid^="task-"]'));
    return elements.length;
  }

  async inviteCollaborator(email) {
    await this.clickElement('[data-testid="invite-collaborator-btn"]');
    await this.typeText('[data-testid="collaborator-email-input"]', email);
    await this.clickElement('[data-testid="send-invite-btn"]');
  }
}

class ProfilePage extends BasePage {
  async navigate() {
    await this.driver.get(`${this.baseUrl}/profile`);
  }

  async updateProfile(profileData) {
    if (profileData.firstName) {
      await this.typeText('[data-testid="first-name-input"]', profileData.firstName);
    }

    if (profileData.lastName) {
      await this.typeText('[data-testid="last-name-input"]', profileData.lastName);
    }

    if (profileData.bio) {
      await this.typeText('[data-testid="bio-textarea"]', profileData.bio);
    }

    await this.clickElement('[data-testid="save-profile-btn"]');
  }

  async changePassword(currentPassword, newPassword) {
    await this.typeText('[data-testid="current-password-input"]', currentPassword);
    await this.typeText('[data-testid="new-password-input"]', newPassword);
    await this.typeText('[data-testid="confirm-new-password-input"]', newPassword);
    await this.clickElement('[data-testid="change-password-btn"]');
  }

  async uploadAvatar(imagePath) {
    const fileInput = await this.driver.findElement(By.css('[data-testid="avatar-upload-input"]'));
    await fileInput.sendKeys(imagePath);
    await this.clickElement('[data-testid="upload-avatar-btn"]');
  }
}

// E2E Test Suite
describe('End-to-End User Workflows', () => {
  let driver, api;
  let landingPage, authPage, dashboardPage, projectPage, profilePage;

  beforeAll(async () => {
    const options = new Options();
    if (E2E_CONFIG.browser.headless) {
      options.addArguments('--headless');
    }
    options.addArguments('--no-sandbox');
    options.addArguments('--disable-dev-shm-usage');
    options.addArguments(`--window-size=${E2E_CONFIG.browser.windowSize.width},${E2E_CONFIG.browser.windowSize.height}`);

    driver = await new Builder()
      .forBrowser('chrome')
      .setChromeOptions(options)
      .build();

    api = supertest(E2E_CONFIG.api.baseUrl);

    // Initialize page objects
    landingPage = new LandingPage(driver);
    authPage = new AuthPage(driver);
    dashboardPage = new DashboardPage(driver);
    projectPage = new ProjectPage(driver);
    profilePage = new ProfilePage(driver);
  });

  afterAll(async () => {
    if (driver) {
      await driver.quit();
    }
  });

  describe('Complete User Journey: Registration to Project Management', () => {
    const userData = {
      firstName: 'John',
      lastName: 'Doe',
      email: `test.${Date.now()}@example.com`,
      password: 'SecurePassword123!',
      confirmPassword: 'SecurePassword123!'
    };

    it('should complete full user registration and onboarding flow', async () => {
      // 1. Landing page interaction
      await landingPage.navigate();

      const pageTitle = await driver.getTitle();
      expect(pageTitle).toContain('CLAUDETECHMAP');

      await landingPage.clickSignUp();

      // 2. User registration
      await authPage.fillRegistrationForm(userData);
      await authPage.submitRegistration();

      // 3. Verify successful registration and auto-login
      const isLoggedIn = await authPage.isLoggedIn();
      expect(isLoggedIn).toBe(true);

      // 4. Verify dashboard access
      const currentUrl = await driver.getCurrentUrl();
      expect(currentUrl).toContain('/dashboard');

      // 5. Verify welcome message or onboarding
      const welcomeElement = await dashboardPage.waitForElement('[data-testid="welcome-message"]');
      const welcomeText = await welcomeElement.getText();
      expect(welcomeText).toContain('Welcome, John');
    });

    it('should handle user logout and login flow', async () => {
      // Assuming user is logged in from previous test

      // 1. Logout
      await driver.findElement(By.css('[data-testid="user-menu"]')).click();
      await driver.findElement(By.css('[data-testid="logout-btn"]')).click();

      // 2. Verify logout redirect
      await authPage.waitForUrl(/\/login/);

      // 3. Login with same credentials
      await authPage.fillLoginForm(userData.email, userData.password);
      await authPage.submitLogin();

      // 4. Verify successful login
      const isLoggedIn = await authPage.isLoggedIn();
      expect(isLoggedIn).toBe(true);
    });
  });

  describe('Multi-Step Project Creation and Management', () => {
    const projectData = {
      name: `E2E Test Project ${Date.now()}`,
      description: 'This is a comprehensive test project for E2E testing',
      technologies: ['React', 'Node.js', 'PostgreSQL']
    };

    beforeEach(async () => {
      await dashboardPage.navigate();
    });

    it('should create a complete project with tasks and collaborators', async () => {
      // 1. Create new project
      const initialProjectCount = await dashboardPage.getProjectCount();

      await dashboardPage.createProject(projectData);

      // 2. Verify project creation
      await driver.sleep(2000); // Wait for UI update
      const newProjectCount = await dashboardPage.getProjectCount();
      expect(newProjectCount).toBe(initialProjectCount + 1);

      // 3. Open the created project
      await dashboardPage.openProject(projectData.name);

      // 4. Add multiple tasks with different priorities
      const tasks = [
        {
          title: 'High Priority Task',
          description: 'Critical task that needs immediate attention',
          priority: 'high',
          dueDate: new Date(Date.now() + 3 * 24 * 60 * 60 * 1000).toISOString().split('T')[0]
        },
        {
          title: 'Medium Priority Task',
          description: 'Important task with moderate urgency',
          priority: 'medium',
          dueDate: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString().split('T')[0]
        },
        {
          title: 'Low Priority Task',
          description: 'Nice to have feature implementation',
          priority: 'low'
        }
      ];

      for (const task of tasks) {
        await projectPage.createTask(task);
        await driver.sleep(1000); // Wait for task creation
      }

      // 5. Verify all tasks were created
      const taskCount = await projectPage.getTaskCount();
      expect(taskCount).toBe(tasks.length);

      // 6. Update task statuses
      await projectPage.updateTaskStatus('High Priority Task', 'in-progress');
      await projectPage.updateTaskStatus('Low Priority Task', 'completed');

      // 7. Invite collaborator
      const collaboratorEmail = `collaborator.${Date.now()}@example.com`;
      await projectPage.inviteCollaborator(collaboratorEmail);

      // 8. Verify invitation was sent (check for success message)
      const successMessage = await driver.wait(
        until.elementLocated(By.css('[data-testid="invite-success-message"]')),
        5000
      );
      expect(await successMessage.isDisplayed()).toBe(true);
    });

    it('should handle project collaboration workflows', async () => {
      // This test would typically require a second user account
      // For now, we'll test the UI components

      await dashboardPage.openProject(projectData.name);

      // 1. Test real-time updates simulation
      await driver.executeScript(`
        // Simulate WebSocket message for task update
        window.dispatchEvent(new CustomEvent('websocket-message', {
          detail: {
            type: 'TASK_UPDATED',
            payload: {
              taskId: 'task-1',
              status: 'in-progress',
              updatedBy: 'collaborator@example.com'
            }
          }
        }));
      `);

      // 2. Check for real-time update indicator
      const updateIndicator = await driver.wait(
        until.elementLocated(By.css('[data-testid="real-time-update-indicator"]')),
        5000
      );
      expect(await updateIndicator.isDisplayed()).toBe(true);

      // 3. Test comment system
      await driver.findElement(By.css('[data-testid="add-comment-btn"]')).click();
      await driver.findElement(By.css('[data-testid="comment-textarea"]'))
        .sendKeys('This is a test comment for E2E testing');
      await driver.findElement(By.css('[data-testid="submit-comment-btn"]')).click();

      // 4. Verify comment was added
      const comments = await driver.findElements(By.css('[data-testid^="comment-"]'));
      expect(comments.length).toBeGreaterThan(0);
    });
  });

  describe('Data Persistence and Session Management', () => {
    it('should persist data across browser sessions', async () => {
      // 1. Create some data
      await dashboardPage.navigate();

      const projectData = {
        name: `Session Test Project ${Date.now()}`,
        description: 'Testing data persistence across sessions',
        technologies: ['Vue.js']
      };

      await dashboardPage.createProject(projectData);

      // 2. Store current project count
      const projectCountBeforeRefresh = await dashboardPage.getProjectCount();

      // 3. Refresh the page
      await driver.navigate().refresh();

      // 4. Wait for page to load and verify data persistence
      await driver.wait(until.elementLocated(By.css('[data-testid="dashboard"]')), 10000);

      const projectCountAfterRefresh = await dashboardPage.getProjectCount();
      expect(projectCountAfterRefresh).toBe(projectCountBeforeRefresh);

      // 5. Close and reopen browser tab (simulate session end)
      const currentUrl = await driver.getCurrentUrl();
      await driver.executeScript('window.open()');

      const handles = await driver.getAllWindowHandles();
      await driver.switchTo().window(handles[1]);
      await driver.get(currentUrl);

      // 6. Verify user is still logged in and data is available
      await driver.wait(until.elementLocated(By.css('[data-testid="dashboard"]')), 10000);

      const finalProjectCount = await dashboardPage.getProjectCount();
      expect(finalProjectCount).toBe(projectCountBeforeRefresh);

      // Clean up - close the new tab
      await driver.close();
      await driver.switchTo().window(handles[0]);
    });

    it('should handle offline data and sync when online', async () => {
      await dashboardPage.navigate();

      // 1. Go offline
      await driver.executeScript(`
        // Override fetch to simulate offline
        window.originalFetch = window.fetch;
        window.fetch = function() {
          return Promise.reject(new Error('Network error'));
        };
      `);

      // 2. Try to create project while offline
      const offlineProjectData = {
        name: `Offline Project ${Date.now()}`,
        description: 'Created while offline',
        technologies: ['React']
      };

      await dashboardPage.createProject(offlineProjectData);

      // 3. Verify offline indicator appears
      const offlineIndicator = await driver.wait(
        until.elementLocated(By.css('[data-testid="offline-indicator"]')),
        5000
      );
      expect(await offlineIndicator.isDisplayed()).toBe(true);

      // 4. Verify project is stored locally
      const pendingChanges = await driver.executeScript(
        'return JSON.parse(localStorage.getItem("pendingChanges") || "[]")'
      );
      expect(pendingChanges.length).toBeGreaterThan(0);

      // 5. Go back online
      await driver.executeScript('window.fetch = window.originalFetch;');

      // 6. Trigger sync
      await driver.findElement(By.css('[data-testid="sync-button"]')).click();

      // 7. Wait for sync completion
      await driver.wait(
        until.elementLocated(By.css('[data-testid="sync-success-indicator"]')),
        10000
      );

      // 8. Verify offline data was synced
      const syncedPendingChanges = await driver.executeScript(
        'return JSON.parse(localStorage.getItem("pendingChanges") || "[]")'
      );
      expect(syncedPendingChanges.length).toBe(0);
    });
  });

  describe('User Profile and Settings Management', () => {
    it('should complete profile management workflow', async () => {
      await profilePage.navigate();

      // 1. Update profile information
      const updatedProfile = {
        firstName: 'Johnny',
        lastName: 'Doe Updated',
        bio: 'This is my updated bio for E2E testing purposes.'
      };

      await profilePage.updateProfile(updatedProfile);

      // 2. Verify success message
      const successMessage = await driver.wait(
        until.elementLocated(By.css('[data-testid="profile-update-success"]')),
        5000
      );
      expect(await successMessage.isDisplayed()).toBe(true);

      // 3. Refresh and verify changes persist
      await driver.navigate().refresh();

      const firstNameValue = await driver.findElement(By.css('[data-testid="first-name-input"]'))
        .getAttribute('value');
      expect(firstNameValue).toBe(updatedProfile.firstName);

      // 4. Change password
      await profilePage.changePassword('SecurePassword123!', 'NewSecurePassword123!');

      // 5. Verify password change success
      const passwordChangeSuccess = await driver.wait(
        until.elementLocated(By.css('[data-testid="password-change-success"]')),
        5000
      );
      expect(await passwordChangeSuccess.isDisplayed()).toBe(true);

      // 6. Test login with new password
      await driver.findElement(By.css('[data-testid="user-menu"]')).click();
      await driver.findElement(By.css('[data-testid="logout-btn"]')).click();

      // Login with new password
      const userData = {
        email: `test.${Date.now()}@example.com`, // This should match the registered user
        password: 'NewSecurePassword123!'
      };

      await authPage.fillLoginForm(userData.email, userData.password);
      await authPage.submitLogin();

      const isLoggedIn = await authPage.isLoggedIn();
      expect(isLoggedIn).toBe(true);
    });
  });

  describe('Error Handling and Recovery Workflows', () => {
    it('should handle network errors gracefully', async () => {
      await dashboardPage.navigate();

      // 1. Simulate network failure during project creation
      await driver.executeScript(`
        const originalFetch = window.fetch;
        let requestCount = 0;

        window.fetch = function(...args) {
          requestCount++;
          if (requestCount === 1 && args[0].includes('/api/projects')) {
            return Promise.reject(new Error('Network timeout'));
          }
          return originalFetch.apply(this, args);
        };
      `);

      // 2. Try to create project
      const projectData = {
        name: `Error Test Project ${Date.now()}`,
        description: 'Testing error handling',
        technologies: ['Angular']
      };

      await dashboardPage.createProject(projectData);

      // 3. Verify error message appears
      const errorMessage = await driver.wait(
        until.elementLocated(By.css('[data-testid="error-message"]')),
        5000
      );
      expect(await errorMessage.isDisplayed()).toBe(true);

      // 4. Try retry mechanism
      const retryButton = await driver.findElement(By.css('[data-testid="retry-button"]'));
      await retryButton.click();

      // 5. Verify success after retry
      const successMessage = await driver.wait(
        until.elementLocated(By.css('[data-testid="success-message"]')),
        10000
      );
      expect(await successMessage.isDisplayed()).toBe(true);
    });

    it('should handle session expiry and re-authentication', async () => {
      await dashboardPage.navigate();

      // 1. Simulate expired token
      await driver.executeScript(`
        localStorage.setItem('auth_token', 'expired.token.here');
        localStorage.removeItem('refresh_token');
      `);

      // 2. Try to access protected resource
      await driver.navigate().refresh();

      // 3. Should be redirected to login
      await authPage.waitForUrl(/\/login/);

      // 4. Show session expired message
      const sessionExpiredMessage = await driver.findElement(
        By.css('[data-testid="session-expired-message"]')
      );
      expect(await sessionExpiredMessage.isDisplayed()).toBe(true);

      // 5. Re-authenticate
      const userData = {
        email: `test.${Date.now()}@example.com`,
        password: 'NewSecurePassword123!'
      };

      await authPage.fillLoginForm(userData.email, userData.password);
      await authPage.submitLogin();

      // 6. Should be redirected back to intended page
      const isLoggedIn = await authPage.isLoggedIn();
      expect(isLoggedIn).toBe(true);
    });
  });

  describe('Performance and User Experience Workflows', () => {
    it('should load pages within acceptable time limits', async () => {
      const performanceMetrics = [];

      // Helper function to measure page load time
      const measurePageLoad = async (navigationFn, pageName) => {
        const startTime = Date.now();
        await navigationFn();
        await driver.wait(until.elementLocated(By.css('[data-testid*="content"]')), 10000);
        const endTime = Date.now();

        const loadTime = endTime - startTime;
        performanceMetrics.push({ page: pageName, loadTime });

        return loadTime;
      };

      // Measure dashboard load time
      const dashboardLoadTime = await measurePageLoad(
        () => dashboardPage.navigate(),
        'Dashboard'
      );
      expect(dashboardLoadTime).toBeLessThan(3000); // 3 second limit

      // Measure profile page load time
      const profileLoadTime = await measurePageLoad(
        () => profilePage.navigate(),
        'Profile'
      );
      expect(profileLoadTime).toBeLessThan(2000); // 2 second limit

      // Create project and measure project page load
      await dashboardPage.navigate();
      const quickProject = {
        name: `Performance Test Project ${Date.now()}`,
        description: 'Quick project for performance testing',
        technologies: ['JavaScript']
      };

      await dashboardPage.createProject(quickProject);

      const projectLoadTime = await measurePageLoad(
        () => dashboardPage.openProject(quickProject.name),
        'Project'
      );
      expect(projectLoadTime).toBeLessThan(2500); // 2.5 second limit

      console.log('Performance Metrics:', performanceMetrics);
    });

    it('should handle large datasets efficiently', async () => {
      await dashboardPage.navigate();

      // Create a project for bulk testing
      const bulkTestProject = {
        name: `Bulk Test Project ${Date.now()}`,
        description: 'Project for testing large dataset handling',
        technologies: ['React', 'Node.js']
      };

      await dashboardPage.createProject(bulkTestProject);
      await dashboardPage.openProject(bulkTestProject.name);

      // Create multiple tasks quickly
      const taskCreationPromises = [];
      const numberOfTasks = 50;

      for (let i = 0; i < numberOfTasks; i++) {
        const task = {
          title: `Bulk Task ${i + 1}`,
          description: `Auto-generated task ${i + 1} for bulk testing`,
          priority: ['low', 'medium', 'high'][i % 3]
        };

        // Use JavaScript to create tasks more efficiently
        taskCreationPromises.push(
          driver.executeScript(`
            return fetch('/api/tasks', {
              method: 'POST',
              headers: {
                'Content-Type': 'application/json',
                'Authorization': 'Bearer ' + localStorage.getItem('auth_token')
              },
              body: JSON.stringify(${JSON.stringify(task)})
            }).then(res => res.json());
          `)
        );
      }

      // Wait for all tasks to be created
      await Promise.all(taskCreationPromises);

      // Refresh to see all tasks
      await driver.navigate().refresh();

      // Measure how long it takes to load page with many tasks
      const startTime = Date.now();
      await driver.wait(until.elementsLocated(By.css('[data-testid^="task-"]')), 10000);
      const loadTime = Date.now() - startTime;

      expect(loadTime).toBeLessThan(5000); // Should load within 5 seconds

      // Test scrolling performance with many items
      const taskElements = await driver.findElements(By.css('[data-testid^="task-"]'));
      expect(taskElements.length).toBe(numberOfTasks);

      // Test filtering/searching performance
      const searchInput = await driver.findElement(By.css('[data-testid="task-search-input"]'));
      await searchInput.sendKeys('Bulk Task 1');

      const filteredTasks = await driver.wait(
        until.elementsLocated(By.css('[data-testid^="task-"]:not([style*="display: none"])')),
        3000
      );

      // Should find tasks containing "Bulk Task 1" (1, 10, 11-19, etc.)
      expect(filteredTasks.length).toBeGreaterThan(0);
    });
  });
});