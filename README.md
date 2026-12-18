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
| Name, role, location, about text, GitHub and LinkedIn links (tagline is the page description) | `src/config.ts` |
| Projects (text, stack, links, screenshot) | `src/data/projects.ts` |
| Colours, fonts, spacing | `src/styles/global.css` |
| Project screenshots, favicon | `public/` |

To add a screenshot, put it at e.g. `public/projects/catalyst.png` and set `image: '/projects/catalyst.png'` on the project. Without one, the card shows a gradient with the project name.

## Interactive features

- **Hero mesh** (`src/components/HeroMesh.astro`): low-poly mountain line art drawn from `src/data/heroMesh.json`. The current drawing is hand-traced: `tools/hero-mesh/traced.svg` (straight red lines) is converted by `python tools/hero-mesh/from-svg.py`, which joins line ends that meet. The hero's height follows the drawing's shape, up to the full screen height, so the whole drawing shows. It's centred; narrow screens crop the sides around the river. To zoom in and trim the bottom instead, set `CROP` above 1. To change the art, edit the SVG and rerun the script. Alternatives: `tools/hero-mesh/generate.py` builds a procedural panorama from a 3D terrain (needs numpy, scipy, opencv-python; its last output is saved in `tools/hero-mesh/generated.json`), and `tools/hero-mesh/traced-from-shirt.json` is an earlier photo trace. Copy either over `src/data/heroMesh.json` to use it. The knobs at the top of the component set the line opacity, glow and motion. Points drift gently, nearer parts sway more than the far peaks (parallax), and lines near the pointer brighten slightly. Hovering the mesh draws the shortest route along its lines (Dijkstra) from the nearest point to the closest summit, in the accent colour; the summits are found on the skyline by `from-svg.py` (`PEAK_DIP`). On wide screens the About text sits in the open river mouth of the art (`ABOUT_BOX`)
- Light/dark theme toggle (remembers your choice, defaults to the system setting); the mesh follows it
- Scroll-in animations and a 3D tilt on the project cards
- Motion is turned off for visitors with "reduce motion" set; they see a still mesh, and the hover path appears at once instead of drawing out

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
