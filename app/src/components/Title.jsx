// A heading in the NIBIRU-inspired style: uppercase and heavy, its first word in the accent pink, the rest white.
export default function Title({ text, className = '' }) {
  const [first, ...rest] = String(text ?? '').trim().split(/\s+/)
  return (
    <span className={`title ${className}`.trim()}>
      <span className="accent">{first}</span>
      {rest.length > 0 && ` ${rest.join(' ')}`}
    </span>
  )
}
