# 16 UI categories (sweep after measuring)

Category list follows ui-ux-audit-skill (MIT, EnchStyle); checks written for PXD, with Android additions.

| # | Category | Web checks | Android / Compose checks |
|---|---|---|---|
| 1 | Typography & text breaking | widows, wrapped buttons, <12px text, line length | sp units, font scale 1.3 truncation, ellipsis on key labels |
| 2 | Layout & spacing | rhythm, section padding census | 4/8dp grid, edge-to-edge insets |
| 3 | Visual hierarchy | one primary action, heading proximity | top app bar, FAB vs primary button |
| 4 | Colour, contrast, dark mode | WCAG AA 4.5:1 / 3:1 | dynamic colour, dark theme, text on video/images |
| 5 | Component states | hover, focus, active, disabled, loading | pressed ripple, disabled, selected, loading |
| 6 | Forms | labels, errors, input types | IME action, keyboard covering fields |
| 7 | Touch & interaction | 44px targets (24px floor) | 48dp targets, gestures discoverable, long-press only actions |
| 8 | Responsive | 360/768/1280 overflow | small phones, foldables, landscape |
| 9 | Accessibility | names, roles, focus order | contentDescription, TalkBack order, mergeDescendants |
| 10 | Alignment, consistency, tokens | near-miss edges, radii/shadow census | theme tokens vs hard-coded dp/colours |
| 11 | Navigation & icons | icon meaning, active state | system back, bottom nav, icon labels |
| 12 | Motion | reduced motion, purpose | animator scale 0, transitions not blocking |
| 13 | Performance & layout shift | media without size, CLS | jank, cold start time, image placeholders |
| 14 | Visual quality & distinctiveness | AI-slop patterns | generic Material defaults with no brand |
| 15 | Content, copy, honesty | clear, honest, consistent naming | same, plus store listing vs app |
| 16 | Charts, tables, dashboards | alignment, legends, units | same |

Measured candidates (uicheck / android_audit) are confirmed on screenshots before they become findings. Do not flag taste, intentional choices stated by the team, or correct platform conventions.
