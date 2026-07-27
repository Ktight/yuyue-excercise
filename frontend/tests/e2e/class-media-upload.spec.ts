import { expect, test } from '@playwright/test';

test('trainer uploads and manages classroom media from the record detail', async ({ page }) => {
  await page.goto('/login');
  await page.getByLabel('手机号').fill('13800000002');
  await page.getByLabel('密码').fill('12345678');
  await page.getByRole('button', { name: '登录' }).click();
  await expect(page).toHaveURL(/\/trainer$/);

  await page.goto('/trainer/class-records/1');
  await expect(page.getByRole('heading', { name: '课堂图片与视频' })).toBeVisible();
  await page.getByLabel('本次上传说明（选填）').fill('战士二式动作复盘');
  await page.locator('input[type="file"]').setInputFiles({
    name: 'warrior-pose.png',
    mimeType: 'image/png',
    buffer: Buffer.from('mock-image'),
  });

  await expect(page.getByText('战士二式动作复盘', { exact: true })).toBeVisible();
  await expect(page.getByText('1 项媒体')).toBeVisible();
  const mediaArea = page.locator('.class-media');
  await expect(mediaArea.getByRole('button', { name: '编辑', exact: true })).toBeVisible();
  await expect(mediaArea.getByRole('button', { name: '移除', exact: true })).toBeVisible();
});
