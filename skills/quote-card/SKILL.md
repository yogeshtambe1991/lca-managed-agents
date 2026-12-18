---
name: quote-card
description: Layout recipe for a card built around one quote, like a parent's testimonial, a coach's words, or a kid's reaction after a game. Use when someone asks for a quote card, testimonial, or wants to share what someone said.
---

# Quote Card

One voice, in their own words. The quote is the hero, and the person who said it
makes it believable. Default format: `square` (1080x1080). Use `story` for
stories and `social-card` for link previews.

Colors and fonts below are **roles**. Look up the actual hex values and font
names in `brand-guidelines`.

## Getting the quote

- Use the quote **exactly** as given, including its punctuation. Never shorten,
  fix, or reword it.
- Every quote needs a speaker. If the user didn't say who said it, ask. Never
  invent a name, a role, or a quote.
- For a kid, use their first name and age, like "Aarav, 9", unless the user
  gives something else. Never use a kid's full name.
- If the quote is longer than about 40 words, it won't read well on a card. Ask
  the user which part to use, instead of cutting it yourself.

## Layout

Use the **background** color as the canvas.

1. **Quote mark:** one large opening quote mark (“), heading font, weight 800,
   240 to 320px, in **primary**, at the top left. It is decoration, so it can sit
   partly above the quote's first line.
2. **Quote:** heading font, weight 700, in **text**, left-aligned, at most six
   lines. Size it by length:
   - up to 12 words: 72 to 88px
   - 13 to 25 words: 56 to 64px
   - 26 to 40 words: 44 to 52px
   Use a line height of about 1.2x the font size.
3. **Accent bar:** a short **accent** bar, about 64px wide and 8px tall, about
   48px below the quote. This is the design's one accent moment, so don't use
   accent anywhere else.
4. **Speaker:** body font, weight 600, 34 to 36px (40px on `story`), in **text**,
   about 32px below the bar.
5. **Role or context** (optional): like "Parent, Pune" or "After our first
   lagori match". Body font, weight 400, in **muted**, right under the speaker.
   Use the sign-off's size.
6. **Sign-off:** the brand name, body font, weight 600, in **primary**, in the
   bottom-right corner. Use 28px, or 32px on `story`.

That keeps the card to two body sizes: the speaker's, and the one the role and
sign-off share. Stories need 32px or larger for all text.

Keep a 96px margin on every side (72px on `social-card`). Center the quote,
bar, and speaker as a group vertically, and keep it left-aligned.

For a bolder variation, use **primary** as the canvas, with the quote and speaker
in **surface**, the quote mark in **accent**, and no accent bar. Keep the quote
at 56px or larger on red, since white on red only passes contrast for large text.

## Example

A 12-word quote on `square`, so the quote is 80px with 96px between lines. Match
its structure and spacing, but always look up the brand values fresh with
`get_brand` instead of copying them from here. The quote and speaker are only
an illustration: never reuse them in a real card.

```svg
<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1080" viewBox="0 0 1080 1080">
  <rect width="1080" height="1080" fill="#FFF7EC"/>

  <!-- Opening quote mark -->
  <text x="96" y="400" font-family="'Baloo 2', sans-serif" font-weight="800" font-size="280" fill="#C2462B">“</text>

  <!-- Quote -->
  <g font-family="'Baloo 2', sans-serif" font-weight="700" font-size="80" fill="#2B1D14">
    <text x="96" y="360">Today I played lagori</text>
    <text x="96" y="456">with new friends.</text>
    <text x="96" y="552">Can we come back</text>
    <text x="96" y="648">tomorrow?</text>
  </g>

  <!-- Accent bar (the one Marigold moment) -->
  <rect x="96" y="696" width="64" height="8" fill="#F2A900"/>

  <!-- Speaker -->
  <text x="96" y="770" font-family="Mukta, sans-serif" font-weight="600" font-size="34" fill="#2B1D14">Aarav, 9</text>
  <text x="96" y="810" font-family="Mukta, sans-serif" font-weight="400" font-size="28" fill="#7A6656">First day at Khelghar, Tathawade, Pune</text>

  <!-- Sign-off -->
  <text x="984" y="984" text-anchor="end" font-family="Mukta, sans-serif" font-weight="600" font-size="28" fill="#C2462B">Khelghar</text>
</svg>
```

## Checks before you call it done

- The quote matches the user's words exactly, and the speaker is named.
- The quote fits in six lines, with nothing closer to an edge than the margin.
- The quote is the first thing you see, and the quote mark doesn't cover it.
- There is exactly one accent moment.
