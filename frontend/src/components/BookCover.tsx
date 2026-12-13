import styles from './BookCover.module.css'
import { coverColor } from './format'

/**
 * Typographic cover: books have no cover images yet, so the title and author
 * are set on a colour derived from the title.
 */
export function BookCover({ title, author }: { title: string; author: string }) {
  return (
    <div aria-hidden="true" className={styles.cover} style={{ background: coverColor(title) }}>
      <span className={styles.title}>{title}</span>
      <span className={styles.author}>{author}</span>
    </div>
  )
}
