import styles from './StarPicker.module.css'

interface Props {
  value: number | null
  onChange: (value: number | null) => void
  labelledBy: string
}

/** Five toggle buttons. Choosing the current rating again clears it. */
export function StarPicker({ value, onChange, labelledBy }: Props) {
  return (
    <div role="group" aria-labelledby={labelledBy} className={styles.row}>
      {[1, 2, 3, 4, 5].map((n) => {
        const filled = value !== null && n <= value
        return (
          <button
            key={n}
            type="button"
            className={styles.star}
            data-filled={filled}
            aria-label={`Rate ${n} of 5`}
            aria-pressed={value === n}
            onClick={() => onChange(value === n ? null : n)}
          >
            ★
          </button>
        )
      })}
    </div>
  )
}
