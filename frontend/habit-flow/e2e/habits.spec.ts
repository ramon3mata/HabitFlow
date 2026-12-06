import { expect, test } from '@playwright/test';
import { api, register, submitLogin } from './support';

test('create, edit, complete, undo, and remove a habit', async ({ page, request }) => {
  const account = await register(request);
  await page.goto('/login');
  await submitLogin(page, account);
  await page.getByRole('button', { name: 'Add Habit' }).click();
  await page.getByPlaceholder('Habit Name').fill('Read fifteen minutes');
  await page.getByPlaceholder('Description (optional)').fill('After lunch');
  await page.getByRole('button', { name: 'Create Habit' }).click();
  await expect(page.getByRole('heading', { name: 'Read fifteen minutes' })).toBeVisible();
  await page.getByRole('button', { name: 'Close', exact: true }).click();

  await page.getByRole('button', { name: 'Edit', exact: true }).click();
  await page.getByPlaceholder('Habit Name').fill('Read twenty minutes');
  await page.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Read twenty minutes' })).toBeVisible();

  await page.getByRole('button', { name: 'Complete', exact: true }).click();
  await expect(page.getByText('Streak: 1 days')).toBeVisible();
  await expect(page.getByText('1/1', { exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByRole('button', { name: 'Completed', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Completed', exact: true }).click();
  await expect(page.getByText('Streak: 0 days')).toBeVisible();
  await expect(page.getByText('0/1', { exact: true })).toBeVisible();

  await page.getByRole('button', { name: 'Delete', exact: true }).click();
  await page.getByRole('button', { name: 'Remove', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Read twenty minutes' })).toHaveCount(0);
  const reloadedHabits = page.waitForResponse((response) =>
    new URL(response.url()).pathname === `${api}/habits/` && response.request().method() === 'GET',
  );
  await page.reload();
  expect(await (await reloadedHabits).json()).toEqual([]);
  await expect(page.getByRole('heading', { name: 'Read twenty minutes' })).toHaveCount(0);
});
