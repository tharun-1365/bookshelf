import styles from './Switch.module.css'

interface Props {
  checked: boolean
  onChange: (next: boolean) => void
  label: string
  disabled?: boolean
}

/** On/off control. A real button with role="switch", so it works by keyboard and screen reader. */
export function Switch({ checked, onChange, label, disabled = false }: Props) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      className={styles.switch}
      onClick={() => onChange(!checked)}
      disabled={disabled}
    >
      <span aria-hidden="true" className={styles.track} data-on={checked}>
        <span className={styles.knob} />
      </span>
      {label}
    </button>
  )
}
