import { Leaf } from 'lucide-react'

interface BrandProps {
  compact?: boolean
  inverse?: boolean
}

export function Brand({ compact = false, inverse = false }: BrandProps) {
  return (
    <div className="flex items-center gap-3">
      <span
        className={`grid size-10 shrink-0 place-items-center rounded-xl shadow-sm ${
          inverse ? 'bg-white text-leaf' : 'bg-leaf text-white'
        }`}
      >
        <Leaf aria-hidden="true" size={21} strokeWidth={2.2} />
      </span>
      {!compact && (
        <span className="leading-tight">
          <span
            className={`block text-[1.05rem] font-bold tracking-tight ${
              inverse ? 'text-white' : 'text-ink'
            }`}
          >
            LankaBiz{' '}
            <span className={inverse ? 'text-lime' : 'text-leaf'}>AI</span>
          </span>
          <span
            className={`mt-1 block text-[0.66rem] font-medium tracking-[0.13em] uppercase ${
              inverse ? 'text-white/65' : 'text-muted'
            }`}
          >
            Retail workspace
          </span>
        </span>
      )}
    </div>
  )
}
