export function LogoMark({ size = 24 }: { size?: number }) {
  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M2.5 4h4v16h-4zM8.5 4h4v16h-4zM15 6.2l3.8-1 3 12.6-3.8 1z" />
    </svg>
  )
}
