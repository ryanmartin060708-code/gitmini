import { test, expect } from '@playwright/test';

test('real repository: DAG, details, staging, commit, branch and explorer', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Your work, versioned.' })).toBeVisible();
  await page.getByRole('link', { name: 'Commit Graph', exact: true }).click();
  await expect(page.locator('.react-flow__node')).toHaveCount(4);
  await expect(page.locator('.react-flow__edge')).toHaveCount(4);
  await expect(page.locator('.node-branches').getByText('main', { exact: true })).toBeVisible();
  await page.screenshot({ path: '../docs/screenshots/commit-graph.png', fullPage: true });
  await page.locator('.commit-node').filter({ hasText: 'Merge feature/graph' }).click();
  await expect(page.getByRole('complementary', { name: 'Commit details' })).toBeVisible();
  await expect(page.locator('.detail-panel .text-button')).toHaveCount(2);
  await expect(page.locator('.detail-panel .patch')).toHaveCount(1);
  await page.getByRole('button', { name: 'Close details' }).click();
  await page.getByRole('button', { name: 'Zoom in' }).click();
  await page.getByRole('button', { name: 'Fit view' }).click();
  await page.getByLabel('Filter graph by branch').selectOption('feature/graph');
  await expect(page.locator('.react-flow__node')).toHaveCount(2);
  await page.getByRole('link', { name: 'Changes', exact: true }).click();
  await page.getByRole('button', { name: 'Stage notes.txt', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Unstage notes.txt', exact: true })).toBeVisible();
  await page.getByLabel('Commit message').fill('Review the graph in the browser');
  await page.getByRole('button', { name: 'Commit changes' }).click();
  await expect(page.getByLabel('Commit message')).toHaveValue('');
  await page.getByRole('link', { name: 'Branches', exact: true }).click();
  await page.getByLabel('New branch').fill('browser-review');
  await page.getByRole('button', { name: 'Create branch' }).click();
  await expect(page.locator('.branch-row').filter({ hasText: 'browser-review' })).toBeVisible();
  await page.getByRole('link', { name: 'Repository Explorer' }).click();
  await page.getByRole('button', { name: 'notes.txt' }).click();
  await expect(page.locator('.source-view')).toHaveText('Review the new graph.');
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.getByRole('heading', { name: 'Repository explorer' })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  expect(errors).toEqual([]);
});

test('empty, loading, and connection error states', async ({ page }) => {
  await page.route('**/api/repositories?*', async route => {
    await new Promise(resolve => setTimeout(resolve, 300));
    await route.continue();
  });
  await page.goto('/');
  await expect(page.getByRole('status')).toBeVisible();
  await expect(page.getByLabel('Repository', { exact: true })).toBeVisible();
  await page.getByLabel('Repository', { exact: true }).selectOption('1');
  await expect(page.getByRole('button', { name: 'Initialize repository' })).toBeVisible();
  await page.getByRole('button', { name: 'Initialize repository' }).click();
  await page.getByRole('link', { name: 'Commit Graph', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Your story starts with a commit' })).toBeVisible();
  await page.route('**/api/repositories?*', route => route.fulfill({ status: 503, json: { error: { message: 'Engine unavailable' } } }));
  await page.reload();
  await expect(page.getByRole('alert')).toContainText('Engine unavailable');
});

test('resolve a real merge conflict and preserve both parents', async ({ page }) => {
  await page.goto('/changes');
  await page.getByLabel('Repository', { exact: true }).selectOption('2');
  await expect(page.getByRole('heading', { name: 'Merge in progress' })).toBeVisible();
  await expect(page.locator('.conflict-sides')).toContainText('main change');
  await expect(page.locator('.conflict-sides')).toContainText('feature change');
  await page.getByRole('button', { name: 'Use theirs', exact: true }).click();
  await expect(page.getByText('All conflicts resolved. Commit to finish the merge.')).toBeVisible();
  await page.getByLabel('Commit message').fill('Resolve conflict in dashboard');
  await page.getByRole('button', { name: 'Complete merge' }).click();
  await expect(page.getByRole('heading', { name: 'Merge in progress' })).toHaveCount(0);
  await page.getByRole('link', { name: 'Commit Graph', exact: true }).click();
  await page.locator('.commit-node').filter({ hasText: 'Resolve conflict in dashboard' }).click();
  await expect(page.locator('.detail-panel .text-button')).toHaveCount(2);
});
