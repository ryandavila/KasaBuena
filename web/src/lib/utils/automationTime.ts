/** The schedule API stores wall-clock labels with minute precision. */
export function automationTime(instant: Date, zone?: string | null): string {
	const parts = new Intl.DateTimeFormat('en-CA', {
		timeZone: zone ?? undefined,
		year: 'numeric',
		month: '2-digit',
		day: '2-digit',
		hour: '2-digit',
		minute: '2-digit',
		hourCycle: 'h23'
	}).formatToParts(instant);
	const fields = Object.fromEntries(parts.map(({ type, value }) => [type, value]));
	return `${fields.year}-${fields.month}-${fields.day}T${fields.hour}:${fields.minute}`;
}
