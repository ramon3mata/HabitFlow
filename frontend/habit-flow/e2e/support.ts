import { randomUUID } from 'node:crypto';
import { expect, type APIRequestContext, type Page } from '@playwright/test';

export const api = '/api/users';

export function newAccount() {
  const username = `e2e-${randomUUID()}`;
  return { username, email: `${username}@example.test`, password: 'BrowserTest47' };
}

export async function register(request: APIRequestContext) {
  const account = newAccount();
  const response = await request.post(`${api}/register/`, { data: account });
  expect(response.status()).toBe(201);
  return account;
}

export async function submitLogin(page: Page, account: { username: string; password: string }) {
  await page.getByPlaceholder('Username').fill(account.username);
  await page.getByPlaceholder('Password', { exact: true }).fill(account.password);
  await page.getByRole('button', { name: 'Login', exact: true }).click();
}
