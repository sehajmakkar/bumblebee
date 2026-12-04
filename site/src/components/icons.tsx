import type { ReactNode, SVGProps } from "react";

// Small line icons (24px grid, 1.8 stroke) so the page has one icon voice.
const base = (props: SVGProps<SVGSVGElement>, children: ReactNode) => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" aria-hidden {...props}>
    {children}
  </svg>
);

export const IconMic = (p: SVGProps<SVGSVGElement>) =>
  base(p, <><rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0 0 14 0M12 18v3" /></>);
export const IconChat = (p: SVGProps<SVGSVGElement>) =>
  base(p, <path d="M4 5h16v11H9l-5 4z" />);
export const IconTerminal = (p: SVGProps<SVGSVGElement>) =>
  base(p, <><rect x="3" y="4" width="18" height="16" rx="3" /><path d="m7 9 3 3-3 3M13 15h4" /></>);
export const IconMail = (p: SVGProps<SVGSVGElement>) =>
  base(p, <><rect x="3" y="5" width="18" height="14" rx="2.5" /><path d="m4 7 8 6 8-6" /></>);
export const IconBell = (p: SVGProps<SVGSVGElement>) =>
  base(p, <path d="M6 16V11a6 6 0 1 1 12 0v5l1.5 2h-15zM10 20.5a2 2 0 0 0 4 0" />);
export const IconGrid = (p: SVGProps<SVGSVGElement>) =>
  base(p, <><rect x="4" y="4" width="7" height="7" rx="2" /><rect x="13" y="4" width="7" height="7" rx="2" /><rect x="4" y="13" width="7" height="7" rx="2" /><rect x="13" y="13" width="7" height="7" rx="2" /></>);
export const IconMusic = (p: SVGProps<SVGSVGElement>) =>
  base(p, <><path d="M9 18V6l11-2v12" /><circle cx="6.5" cy="18" r="2.5" /><circle cx="17.5" cy="16" r="2.5" /></>);
export const IconGlobe = (p: SVGProps<SVGSVGElement>) =>
  base(p, <><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3c3 3.2 3 14.8 0 18M12 3c-3 3.2-3 14.8 0 18" /></>);
export const IconCode = (p: SVGProps<SVGSVGElement>) =>
  base(p, <path d="m8 7-5 5 5 5M16 7l5 5-5 5" />);
export const IconCalendar = (p: SVGProps<SVGSVGElement>) =>
  base(p, <><rect x="3" y="5" width="18" height="16" rx="2.5" /><path d="M3 10h18M8 3v4M16 3v4" /></>);
export const IconEye = (p: SVGProps<SVGSVGElement>) =>
  base(p, <><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" /></>);
export const IconCursor = (p: SVGProps<SVGSVGElement>) =>
  base(p, <path d="m5 3 14 7-6 2-2 6z" />);
export const IconShield = (p: SVGProps<SVGSVGElement>) =>
  base(p, <><path d="M12 3 4 6v6c0 4.5 3.4 8 8 9 4.6-1 8-4.5 8-9V6z" /><path d="m9 12 2 2 4-4" /></>);
export const IconStop = (p: SVGProps<SVGSVGElement>) =>
  base(p, <><circle cx="12" cy="12" r="9" /><rect x="9" y="9" width="6" height="6" rx="1" /></>);
export const IconBolt = (p: SVGProps<SVGSVGElement>) =>
  base(p, <path d="M13 3 5 13h6l-1 8 8-10h-6z" />);
export const IconPen = (p: SVGProps<SVGSVGElement>) =>
  base(p, <path d="M4 20h4L19 9l-4-4L4 16zM14 6l4 4" />);
export const IconSparkle = (p: SVGProps<SVGSVGElement>) =>
  base(p, <path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5 18 18M6 18l2.5-2.5M15.5 8.5 18 6" />);
export const IconTag = (p: SVGProps<SVGSVGElement>) =>
  base(p, <><path d="M3 12V4h8l10 10-8 8z" /><circle cx="7.5" cy="8.5" r="1.5" /></>);
