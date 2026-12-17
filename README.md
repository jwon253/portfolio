# Portfolio

My personal portfolio site, built with [Astro](https://astro.build) and deployed on Vercel.

## Run locally

```bash
npm install
npm run dev      # http://localhost:4321
npm run build    # production build into dist/
npm run preview  # serve the production build
```

## Editing content

| What | Where |
|---|---|
| Name, tagline, about text, links (email, LinkedIn, CV) | `src/config.ts` |
| Projects (text, stack, tags, links, screenshot) | `src/data/projects.ts` |
| Colours, fonts, spacing | `src/styles/global.css` |
| Screenshots, CV PDF, favicon | `public/` |

To add a screenshot, put it at e.g. `public/projects/catalyst.png` and set `image: '/projects/catalyst.png'` on the project. Without one, the card shows a gradient with the project name.

## Interactive features

- Light/dark theme toggle (remembers your choice, defaults to the system setting)
- Project filter chips, built from each project's `tags`
- **Recently worked on**: your latest GitHub repos, fetched live in the browser and cached for 30 minutes
- Scroll-in animations, a 3D tilt on the project cards, and a spotlight that follows the pointer in the hero
- Mobile menu and copy-email button
- Animations are turned off for visitors with "reduce motion" set

## Deploying to Vercel

1. Push this folder to a new GitHub repo.
2. On [vercel.com](https://vercel.com), choose **Add New → Project**, import the repo and click **Deploy**. Vercel detects Astro automatically, so there are no settings to change.
3. Every push to `main` redeploys the site. Pull requests get their own preview URL.
4. Set `site` in `astro.config.mjs` to your final URL.

To use a custom domain, go to **Project → Settings → Domains**.

## Adding server code later

The site is fully static right now. For something that needs a server, like a contact form that sends email or an API key that must stay secret:

```bash
npx astro add vercel
```

Then create an endpoint such as `src/pages/api/contact.ts` with `export const prerender = false`. It runs as a Vercel serverless function. Put secrets in **Project → Settings → Environment Variables**, never in the code.
