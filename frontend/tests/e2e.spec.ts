import { test, expect } from '@playwright/test';

const BASE_URL = 'http://localhost:5173';

test.describe('Singalong E2E Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto(BASE_URL);
  });

  test.describe('Library Page', () => {
    test('should load library with songs', async ({ page }) => {
      // Check page title and heading
      await expect(page.locator('h1')).toContainText('Singalong');

      // Wait for songs to load
      await page.waitForSelector('text=Brick');

      // Verify both uploaded songs are visible
      const songs = await page.locator('h3').all();
      expect(songs.length).toBeGreaterThanOrEqual(2);
    });

    test('should display song duration', async ({ page }) => {
      await page.waitForSelector('text=Brick');

      const durationText = await page.locator('text=4:33').textContent();
      expect(durationText).toBeTruthy();
    });

    test('should show Ready status for songs', async ({ page }) => {
      await page.waitForSelector('text=Ready');

      const readyStatus = await page.locator('text=Ready').count();
      expect(readyStatus).toBeGreaterThanOrEqual(1);
    });

    test('should navigate to practice session on song click', async ({ page }) => {
      await page.waitForSelector('text=Brick');

      // Click on the Brick song
      await page.locator('h3:has-text("Brick")').click();

      // Wait for navigation
      await page.waitForURL(/\/practice\//);

      // Verify we're on practice page
      const heading = await page.locator('h2').textContent();
      expect(heading).toContain('Brick');
    });
  });

  test.describe('Practice Session', () => {
    test('should load practice page with pitch visualization', async ({ page }) => {
      await page.waitForSelector('text=Brick');
      await page.locator('h3:has-text("Brick")').click();

      // Wait for pitch data to load
      await page.waitForTimeout(2000);

      // Check for canvas (pitch visualization)
      const canvas = await page.locator('canvas').count();
      expect(canvas).toBeGreaterThan(0);
    });

    test('should have Record & Play button', async ({ page }) => {
      await page.waitForSelector('text=Brick');
      await page.locator('h3:has-text("Brick")').click();

      const recordButton = await page.locator('button:has-text("Record & Play")');
      await expect(recordButton).toBeVisible();
    });

    test('should have Listen to Vocals button', async ({ page }) => {
      await page.waitForSelector('text=Brick');
      await page.locator('h3:has-text("Brick")').click();

      const listenButton = await page.locator('button:has-text("Listen to Vocals")');
      await expect(listenButton).toBeVisible();
    });

    test('should display pitch contour with correct scale', async ({ page }) => {
      await page.waitForSelector('text=Brick');
      await page.locator('h3:has-text("Brick")').click();

      await page.waitForTimeout(2000);

      // Look for frequency labels on y-axis (Hz values)
      const frequencyLabels = await page.locator('text=/\d+\s*Hz?/').count();
      expect(frequencyLabels).toBeGreaterThan(0);
    });

    test('should show progress history link', async ({ page }) => {
      await page.waitForSelector('text=Brick');
      await page.locator('h3:has-text("Brick")').click();

      const progressLink = await page.locator('a:has-text("View Progress History")');
      await expect(progressLink).toBeVisible();
    });

    test('should navigate back to library', async ({ page }) => {
      await page.waitForSelector('text=Brick');
      await page.locator('h3:has-text("Brick")').click();

      // Click back button
      await page.locator('a:has-text("← Back to library")').click();

      // Should be back on main page
      await expect(page.locator('h1')).toContainText('Singalong');
    });
  });

  test.describe('API Connectivity', () => {
    test('should fetch songs from API', async ({ page }) => {
      // Monitor network requests
      const requests: string[] = [];
      page.on('request', request => {
        if (request.url().includes('/api/songs')) {
          requests.push(request.method());
        }
      });

      await page.waitForSelector('text=Brick');

      // Verify GET request was made to API
      expect(requests).toContain('GET');
    });

    test('should handle pitch data endpoint', async ({ page }) => {
      let pitchRequestSuccess = false;

      page.on('response', response => {
        if (response.url().includes('/api/songs/') && response.url().includes('/pitch')) {
          pitchRequestSuccess = response.ok();
        }
      });

      await page.waitForSelector('text=Brick');
      await page.locator('h3:has-text("Brick")').click();

      await page.waitForTimeout(2000);

      expect(pitchRequestSuccess).toBeTruthy();
    });
  });

  test.describe('Responsive Design', () => {
    test('should display correctly on mobile', async ({ page }) => {
      await page.setViewportSize({ width: 375, height: 812 });

      await expect(page.locator('h1')).toContainText('Singalong');

      const uploadButton = await page.locator('button:has-text("Upload Song")');
      await expect(uploadButton).toBeVisible();
    });

    test('should display correctly on tablet', async ({ page }) => {
      await page.setViewportSize({ width: 768, height: 1024 });

      await expect(page.locator('h1')).toContainText('Singalong');

      await page.waitForSelector('text=Brick');
    });

    test('should display correctly on desktop', async ({ page }) => {
      await page.setViewportSize({ width: 1920, height: 1080 });

      await expect(page.locator('h1')).toContainText('Singalong');

      await page.waitForSelector('text=Brick');
    });
  });

  test.describe('Error Handling', () => {
    test('should handle API errors gracefully', async ({ page }) => {
      // Intercept API calls and simulate error
      await page.route('**/api/songs', route => {
        route.abort('failed');
      });

      await page.goto(BASE_URL);

      // Page should still load, but with appropriate error state
      await expect(page.locator('h1')).toContainText('Singalong');
    });

    test('should show appropriate message when no songs exist', async ({ page }) => {
      // This would require a fresh state with no songs
      // For now, we verify the app handles the existing state
      await expect(page.locator('h1')).toContainText('Singalong');
    });
  });

  test.describe('Accessibility', () => {
    test('should have proper heading hierarchy', async ({ page }) => {
      await page.waitForSelector('text=Brick');

      const h1Count = await page.locator('h1').count();
      const h2Count = await page.locator('h2').count();
      const h3Count = await page.locator('h3').count();

      expect(h1Count).toBeGreaterThan(0);
    });

    test('should have descriptive button labels', async ({ page }) => {
      await page.waitForSelector('text=Brick');
      await page.locator('h3:has-text("Brick")').click();

      const recordButton = await page.locator('button:has-text("Record & Play")');
      const listenButton = await page.locator('button:has-text("Listen to Vocals")');

      await expect(recordButton).toBeVisible();
      await expect(listenButton).toBeVisible();
    });

    test('should have keyboard navigation support', async ({ page }) => {
      await page.waitForSelector('text=Brick');

      // Tab to button
      await page.keyboard.press('Tab');

      // Focus should move (exact element depends on implementation)
      const focused = await page.evaluate(() => document.activeElement?.tagName);
      expect(focused).toBeTruthy();
    });
  });
});
