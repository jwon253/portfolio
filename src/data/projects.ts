export interface Project {
  title: string;
  summary: string;
  highlights: string[];
  stack: string[];
  /** Used by the filter chips. Keep these short and reuse them across projects. */
  tags: string[];
  live?: string;
  source?: string;
  /** Optional screenshot in public/, e.g. '/projects/catalyst.png'. */
  image?: string;
  /** Two colours for the card's placeholder art when there's no image. */
  accent: [string, string];
}

export const projects: Project[] = [
  {
    title: 'Catalyst',
    summary:
      'A personal art reference board. Anyone can browse; only the owner can add or edit, and every piece is credited and linked back to its artist.',
    highlights: [
      'Paste an X link or image and the artist, images and tags fill in automatically',
      'Artist pages, categories, infinite scroll and two layout modes',
      'Images served from Cloudflare R2 through a Worker',
    ],
    stack: ['Next.js', 'TypeScript', 'Tailwind', 'Supabase', 'Cloudflare R2'],
    tags: ['Full-stack', 'Web app'],
    live: 'https://catalyst-inspo.vercel.app',
    source: 'https://github.com/jwon253/catalyst',
    accent: ['#f97316', '#db2777'],
  },
  {
    title: 'LCK Draft Predictor',
    summary:
      'Predicts the next pick or ban in a League of Legends pro draft. Each team’s box shows the six champions it’s most likely to choose next.',
    highlights: [
      'LightGBM models trained on Oracle’s Elixir match data',
      'Inference runs entirely in the browser: no server',
      'Supports fearless draft across a series',
    ],
    stack: ['Python', 'LightGBM', 'JavaScript'],
    tags: ['Machine learning', 'Web app'],
    live: 'https://jwon253.github.io/Draft-Predictions/',
    source: 'https://github.com/jwon253/Draft-Predictions',
    accent: ['#6366f1', '#06b6d4'],
  },
  {
    title: 'Auckland Mapping',
    summary:
      'An interactive map of major central-Auckland companies and how many roles each is hiring for, updated automatically every week.',
    highlights: [
      'Scrapes Workday, SuccessFactors, Workable and more, respecting robots.txt',
      'A weekly GitHub Action refreshes and publishes the data',
      'Plain HTML/CSS/JS with Leaflet, no build step',
    ],
    stack: ['JavaScript', 'Leaflet', 'Node.js', 'GitHub Actions'],
    tags: ['Data', 'Web app'],
    live: 'https://jwon253.github.io/Mapping/',
    source: 'https://github.com/jwon253/Mapping',
    accent: ['#10b981', '#3b82f6'],
  },
  {
    title: 'Price Tracker',
    summary:
      'A self-hosted price tracker. Add a product URL and it records price and stock daily, with a chart of each product’s price history.',
    highlights: [
      'Store-specific scrapers for six NZ retailers',
      'Pinning, drag-to-reorder, groups and a read-only public view',
      'Runs on a schedule via cron and systemd',
    ],
    stack: ['Python', 'Flask', 'SQLite', 'JavaScript'],
    tags: ['Full-stack', 'Data'],
    source: 'https://github.com/jwon253/Price-Tracker',
    accent: ['#eab308', '#ef4444'],
  },
];
