export default function Logo({ size = 32 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
      <defs><linearGradient id="dv-g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#1FB6FF" /><stop offset="1" stopColor="#6D3BF2" /></linearGradient></defs>
      <path d="M8 6h14c12 0 20 8 20 18s-8 18-20 18H8z" fill="none" stroke="url(#dv-g)" strokeWidth="6" strokeLinejoin="round" />
      <rect x="15" y="25" width="5" height="9" rx="1.5" fill="#1FB6FF" />
      <rect x="22" y="19" width="5" height="15" rx="1.5" fill="#1F5BFF" />
      <rect x="29" y="13" width="5" height="21" rx="1.5" fill="#6D3BF2" />
    </svg>
  );
}
