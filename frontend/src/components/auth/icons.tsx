// Stroke icons for the auth status tiles (24px grid, ink colour).
const common = {
  width: 26,
  height: 26,
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 2.4,
  strokeLinecap: "round" as const,
  strokeLinejoin: "round" as const,
};

export const MailIcon = () => (
  <svg {...common}>
    <rect x="3" y="5" width="18" height="14" rx="2" />
    <path d="m3 7 9 6 9-6" />
  </svg>
);

export const CheckIcon = () => (
  <svg {...common}>
    <path d="M5 12.5 10 17 19 7" />
  </svg>
);

export const AlertIcon = () => (
  <svg {...common}>
    <path d="M12 8v5" />
    <path d="M12 16.5v.5" />
    <circle cx="12" cy="12" r="9" />
  </svg>
);

export const KeyIcon = () => (
  <svg {...common}>
    <circle cx="8" cy="15" r="4" />
    <path d="m11 12 9-9" />
    <path d="m17 6 3 3" />
  </svg>
);
