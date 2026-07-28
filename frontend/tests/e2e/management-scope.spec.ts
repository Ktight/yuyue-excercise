import { expect, test } from '@playwright/test';

async function login(page: import('@playwright/test').Page, phone: string) {
  await page.goto('/login');
  await page.getByLabel('手机号').fill(phone);
  await page.getByLabel('密码').fill('12345678');
  await page.getByRole('button', { name: '登录' }).click();
  await expect(page).toHaveURL(/\/admin$/);
}

test('company administrator stays inside the assigned company', async ({ page }) => {
  await login(page, '13800000004');

  await page.getByRole('link', { name: '公司资料' }).click();
  await expect(page).toHaveURL(/\/admin\/companies\/1$/);

  await page.getByRole('link', { name: '门店管理', exact: true }).click();
  await expect(page.getByText('示范门店 A')).toBeVisible();
  await expect(page.getByText('示范门店 B')).toHaveCount(0);

  await page.goto('/admin/companies');
  await expect(page).toHaveURL(/\/forbidden$/);
});

test('store manager opens only the assigned store', async ({ page }) => {
  await login(page, '13800000005');

  await page.getByRole('link', { name: '我的门店' }).click();
  await expect(page).toHaveURL(/\/admin\/stores\/1$/);
  await expect(page.getByRole('heading', { name: '示范门店 A' })).toBeVisible();

  await page.goto('/admin/stores');
  await expect(page).toHaveURL(/\/forbidden$/);
});
