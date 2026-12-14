import { test, expect } from '@playwright/test';

test('reviews vacation settings and restores the downloaded backup', async ({ page, request }) => {
	const backup = await (await request.get('/api/backup')).json();
	expect(backup.backup_version).toBe(2);
	expect(backup.vacation.enabled).toBe(false);
	await page.goto('/');
	await page.getByRole('button', { name: 'Settings', exact: true }).click();
	await page.locator('input[type=file]').setInputFiles({
		name: 'backup.json',
		mimeType: 'application/json',
		buffer: Buffer.from(JSON.stringify(backup))
	});
	await expect(page.getByRole('listitem').filter({ hasText: 'Vacation mode' })).toContainText(
		'Disabled'
	);
	const restored = page.waitForResponse((response) =>
		response.url().endsWith('/api/backup/restore')
	);
	await page.getByRole('button', { name: 'Confirm restore' }).click();
	expect((await restored).status()).toBe(200);
	await expect(page.getByRole('button', { name: 'Confirm restore' })).toHaveCount(0);
});
