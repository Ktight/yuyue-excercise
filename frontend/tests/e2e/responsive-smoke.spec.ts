import { expect, test } from '@playwright/test';

test('mock preview offers five role entrances on a phone viewport', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/login');
  await expect(page.getByRole('heading', { name: '选择演示身份' })).toBeVisible();
  await expect(page.getByRole('button', { name: /超级管理员/ })).toBeVisible();
  await expect(page.getByRole('button', { name: /公司管理员/ })).toBeVisible();
  await expect(page.getByRole('button', { name: /门店管理员/ })).toBeVisible();
  await expect(page.getByRole('button', { name: /教练/ })).toBeVisible();
  await expect(page.getByRole('button', { name: /学员/ })).toBeVisible();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
  );
  expect(overflow).toBe(false);
});

test('student navigation and reports fit a mobile viewport', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/login');
  await page.getByLabel('手机号').fill('13800000003');
  await page.getByLabel('密码').fill('12345678');
  await page.getByRole('button', { name: '登录' }).click();
  await expect(page.getByRole('navigation', { name: '学员端主导航' })).toBeVisible();
  await page.goto('/student/reports');
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
  );
  expect(overflow).toBe(false);
});

test('trainer workspace and classroom media remain operable on a phone viewport', async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/login');
  await page.getByLabel('手机号').fill('13800000002');
  await page.getByLabel('密码').fill('12345678');
  await page.getByRole('button', { name: '登录', exact: true }).click();
  await expect(page.getByRole('navigation', { name: '训练师主导航' })).toBeVisible();
  await page.goto('/trainer/class-records/1');
  await expect(page.getByRole('heading', { name: '课堂图片与视频' })).toBeVisible();
  await expect(page.getByText('添加图片或视频', { exact: true })).toBeVisible();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
  );
  expect(overflow).toBe(false);
});

test('management menu and dashboard remain operable at tablet width', async ({ page }) => {
  await page.setViewportSize({ width: 768, height: 1024 });
  await page.goto('/login?redirect=/admin/analytics');
  await page.getByLabel('手机号').fill('13800000001');
  await page.getByLabel('密码').fill('12345678');
  await page.getByRole('button', { name: '登录' }).click();
  await expect(page.getByRole('heading', { name: '数据看板' })).toBeVisible();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
  );
  expect(overflow).toBe(false);
});
