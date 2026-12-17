// @ts-check
import { defineConfig } from 'astro/config';

// Static output: Vercel serves it with zero config.
// To add server code later (e.g. a contact form endpoint), run
// `npx astro add vercel` and mark that page/endpoint with `export const prerender = false`.
export default defineConfig({
  // Replace with your real domain once Vercel gives you one.
  site: 'https://portfolio-jason-w.vercel.app/',
});
