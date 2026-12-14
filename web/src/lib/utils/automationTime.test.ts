import { expect, it } from 'vitest';
import { automationTime } from './automationTime';

it('uses the configured date and clock across midnight and the DST jump', () => {
	const zone = 'America/New_York';
	expect(automationTime(new Date('2026-03-08T04:30:00Z'), zone)).toBe('2026-03-07T23:30');
	expect(automationTime(new Date('2026-03-08T05:00:00Z'), zone)).toBe('2026-03-08T00:00');
	expect(automationTime(new Date('2026-03-08T07:00:00Z'), zone)).toBe('2026-03-08T03:00');
});
