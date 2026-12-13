# Bundled typefaces

The admin panel is drawn in the same typefaces as the design and the panel
itself. They are served from this directory rather than fetched from Google
Fonts: a Home Assistant install is often on a network that cannot reach the
internet, and an admin page should not tell a third party who is looking at
it.

| File | Family | Weights | Source |
| --- | --- | --- | --- |
| `barlow-400/500/600/700.woff2` | Barlow | 400, 500, 600, 700 | the panel app's `res/font/barlow_*.ttf`, converted to woff2 |
| `roboto-mono-latin.woff2` | Roboto Mono | 400–500 (variable) | Google Fonts, Latin subset |
| `roboto-cyrillic.woff2` | Roboto (as Barlow's Cyrillic) | 400–700 (variable) | Google Fonts, Cyrillic subset |
| `roboto-mono-cyrillic.woff2` | Roboto Mono | 400–500 (variable) | Google Fonts, Cyrillic subset |

Both are licensed under the SIL Open Font License 1.1, which permits
redistribution as part of this integration; see `OFL.txt`.

Barlow has no Cyrillic. Entity names are often Cyrillic ("Датчик у коридорі"), and
without a face of their own they fell back to the browser's serif. The Cyrillic
subset of Roboto — what Android draws them in on the panel, where Barlow has no
Cyrillic either — is declared as part of the Barlow family for the Cyrillic
range only (`unicode-range`), at the same four weights; Roboto Mono gets its own
Cyrillic subset the same way. Together they add 38 KB, fetched only when a page
shows a Cyrillic letter.
