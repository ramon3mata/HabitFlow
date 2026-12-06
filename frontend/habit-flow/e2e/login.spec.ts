import { expect, test } from '@playwright/test';
import { newAccount, register, submitLogin } from './support';

test('valid credentials open the dashboard after one submit; sign-out guards it again', async ({ page, request }) => {
  const account = await register(request);
  await page.goto('/dashboard');
  await expect(page).toHaveURL(/\/login$/);

  await submitLogin(page, account);
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole('heading', { name: "Today's Habits" })).toBeVisible();

  await page.getByRole('button', { name: 'Sign Out' }).click();
  await expect(page.getByRole('heading', { name: 'Welcome to HabitFlow' })).toBeVisible();
  await page.goto('/profile');
  await expect(page).toHaveURL(/\/login$/);
});

test('invalid credentials show an error after one submit', async ({ page, request }) => {
  const account = await register(request);
  await page.goto('/login');
  await submitLogin(page, { ...account, password: 'incorrect' });

  await expect(page.getByText('Invalid username or password')).toBeVisible();
  await expect(page).toHaveURL(/\/login$/);
});

test('an account created in the browser can sign in and update its profile', async ({ page }) => {
  const account = newAccount();
  await page.goto('/');
  await page.getByRole('link', { name: 'Sign Up', exact: true }).click();
  await page.getByPlaceholder('Username').fill(account.username);
  await page.getByPlaceholder('Email').fill(account.email);
  await page.getByPlaceholder('Password', { exact: true }).fill(account.password);
  await page.getByPlaceholder('Confirm Password').fill(account.password);
  await page.getByRole('button', { name: 'Sign Up' }).click();
  await expect(page.getByText('Account created successfully!')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Welcome to HabitFlow' })).toBeVisible();

  await page.getByRole('link', { name: 'Login', exact: true }).click();
  await submitLogin(page, account);
  await expect(page).toHaveURL(/\/dashboard$/);
  await page.goto('/profile');
  await expect(page.getByPlaceholder('Enter new email')).toHaveValue(account.email);
  const updatedEmail = `updated-${account.email}`;
  await page.getByPlaceholder('Enter new email').fill(updatedEmail);
  await page.getByRole('button', { name: 'Save Changes' }).click();
  await expect(page.getByText('Profile updated successfully!')).toBeVisible();
  await page.reload();
  await expect(page.getByPlaceholder('Enter new email')).toHaveValue(updatedEmail);
});
