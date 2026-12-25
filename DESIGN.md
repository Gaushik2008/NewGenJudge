# Design — NewGenJudge app

The look of a well-set law report crossed with a research tool: paper, ink, ruled lines, one accent.

## Tokens

| Token | Value | Use |
|---|---|---|
| paper | `#FAF8F3` | page background |
| panel | `#F2EEE5` | sidebar, toolbars, table heads |
| ink | `#1C1D21` | text |
| muted | `#5B5E66` | secondary text (6:1 on paper) |
| rule | `#D8D2C4` | borders, dividers |
| navy | `#1F3A5F` | primary actions, links, current selection, focus ring |
| navy-tint | `#E6ECF3` | selected row, active nav |
| burgundy | `#7A1F2B` | errors, warnings, the non-binding notice |
| burgundy-tint | `#F5E8E9` | error/notice background |

No other colours. No gradients, shadows only on the citation inspector (offset 0 4px, blur 16px, 8% ink).

## Type

- Headings in legal content (page titles, case titles, judgment titles, report headings): **Source Serif 4**, weight 600.
- Everything else: **IBM Plex Sans**, 14px/1.5 body, 13px tables and labels, tabular numerals in every table and figure.
- Fixed scale: 13, 14, 16, 20, 26. No fluid sizes. Prose measure max 72ch.
- Both self-hosted through `@fontsource` packages (no third-party font requests).

## Shape and density

- Radius 2px everywhere. 1px rules. Rows 32–36px. Spacing steps 4, 8, 12, 16, 24, 32.
- Structure comes from rules, tables and definition lists. No card grids, no nested boxes, no icons standing in for words, no badges for decoration. Status is a word in small caps-free plain text, coloured only for error/attention.
- No kicker labels above headings. No modals: detail opens in the collapsible inspector or inline.

## Components

- Button: primary (navy fill, paper text), secondary (1px rule border), danger (burgundy text, border). States: hover, focus-visible (2px navy ring, 2px offset), disabled (50% opacity, no pointer), busy ("Working…" text).
- Inputs: 1px rule border, paper fill, 32px high, label above in 13px muted, error text below in burgundy naming the problem and the fix.
- Tables: panel-coloured head, 1px row rules, hover navy-tint, left-aligned text, right-aligned numbers.
- Notice: 1px burgundy border, burgundy-tint fill, full border (never a side bar).
- Loading: skeleton rows. Empty: one sentence saying what will appear here and the action that fills it.
- Text selection navy-tint; caret navy; scrollbars thin, rule-coloured thumb.

## Courtroom

Three columns on ≥1024px: Advocate A | Bench | Advocate B, each scrolling independently, separated by 1px rules. Below 1024px: tabs (Advocate A, Bench, Advocate B). Every citation (evidence #, statute, case) is a link that opens the citation inspector: a right-hand panel, collapsible, showing the verified source text.

## Motion

150–200ms on hover/focus and inspector open. Nothing else moves. `prefers-reduced-motion` removes it.
