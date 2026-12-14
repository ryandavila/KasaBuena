import { sveltekit } from '@sveltejs/kit/vite';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vitest/config';

// SvelteKit resolves virtual imports such as $app/paths in untested
// components, so coverage can count them alongside the rune-based stores.
// 'browser' resolve conditions pull in Svelte's client runtime so runes work
// outside a real component instance.
export default defineConfig({
	plugins: [sveltekit({})],
	resolve: {
		alias: {
			'#lib': fileURLToPath(new URL('./src/lib', import.meta.url))
		},
		conditions: ['browser']
	},
	test: {
		environment: 'jsdom',
		coverage: {
			provider: 'v8',
			include: ['src/**/*.{ts,svelte}'],
			exclude: ['**/*.{test,spec}.ts', '**/*.d.ts'],
			reporter: ['text-summary', 'json-summary'],
			reportsDirectory: '../build/coverage'
		},
		include: ['src/**/*.{test,spec}.ts']
	}
});
