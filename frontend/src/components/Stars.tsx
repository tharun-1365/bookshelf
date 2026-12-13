import styles from './Stars.module.css'

/** Rating as five glyphs plus text, so it does not depend on colour or shape alone. */
export function Stars({ rating }: { rating: number | null }) {
  if (rating === null) {
    return <span>Not rated</span>
  }
  return (
    <span>
      <span aria-hidden="true" className={styles.glyphs}>
        {'★'.repeat(rating)}
        {'☆'.repeat(5 - rating)}
      </span>{' '}
      {rating} of 5
    </span>
  )
}
