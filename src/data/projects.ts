export interface Project {
  title: string;
  summary: string;
  stack: string[];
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
    stack: ['Next.js', 'TypeScript', 'Tailwind', 'Supabase', 'Cloudflare R2'],
    live: 'https://catalyst-inspo.vercel.app',
    source: 'https://github.com/jwon253/catalyst',
    image: '/projects/catalyst.png',
    accent: ['#f97316', '#db2777'],
  },
  {
    title: 'Auckland Mapping',
    summary:
      'An interactive map of major central-Auckland companies and how many roles each is hiring for, updated automatically every week.',
    stack: ['JavaScript', 'Leaflet', 'Node.js', 'GitHub Actions'],
    live: 'https://jwon253.github.io/Mapping/',
    source: 'https://github.com/jwon253/Mapping',
    image: '/projects/auckland-mapping.png',
    accent: ['#10b981', '#3b82f6'],
  },
  {
    title: 'Price Tracker',
    summary:
      'A self-hosted price tracker. Add a product URL and it records price and stock daily, with a chart of each product’s price history.',
    stack: ['Python', 'Flask', 'SQLite', 'JavaScript'],
    live: 'https://pricetracker.tail34e1b3.ts.net/#/',
    source: 'https://github.com/jwon253/Price-Tracker',
    image: '/projects/price-tracker.png',
    accent: ['#eab308', '#ef4444'],
  },
  {
    title: 'LCK Draft Predictor',
    summary:
      'Predicts the next pick or ban in a professional esports draft. Each team’s box shows the six options it’s most likely to choose next.',
    stack: ['Python', 'LightGBM', 'JavaScript'],
    live: 'https://jwon253.github.io/Draft-Predictions/',
    source: 'https://github.com/jwon253/Draft-Predictions',
    image: '/projects/draft-predictor.png',
    accent: ['#6366f1', '#06b6d4'],
  },
];
