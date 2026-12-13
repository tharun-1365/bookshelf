const dateFormat = new Intl.DateTimeFormat('en-GB', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
})

/** "2026-11-02" -> "2 Nov 2026". Built from parts so no time zone shift can move the day. */
export function formatDate(isoDate: string): string {
  const [year, month, day] = isoDate.split('-').map(Number)
  return dateFormat.format(new Date(year, month - 1, day))
}

const COVER_COUNT = 8

/** Stable cover colour for a title: the same book always gets the same swatch. */
export function coverColor(title: string): string {
  let hash = 0
  for (const char of title) {
    hash = (hash * 31 + char.codePointAt(0)!) >>> 0
  }
  return `var(--cover-${(hash % COVER_COUNT) + 1})`
}

/** "3 books finished", plus " · 1 reading" only when something is being read. */
export function shelfSummary(finished: number, reading: number): string {
  const done = `${finished} ${finished === 1 ? 'book' : 'books'} finished`
  return reading > 0 ? `${done} · ${reading} reading` : done
}
