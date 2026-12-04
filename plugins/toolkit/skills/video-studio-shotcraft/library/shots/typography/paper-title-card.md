---
id: typography/paper-title-card
name: "Paper Title Card"
summary: "A single sentence is pressed onto paper word by word, one word is marked in accent-color italic, and a short dash closes it."
use: "Chapter transitions or value-proposition title cards; a lead-in card before an important feature appears; a breathing beat in the film."
duration: "1.7-1.8s (50-55f)"
energy: 1
tags: [title-card, letterpress, paper, transition, rhythm]
---

> Energy: a breathing beat that separates two high-energy shots.

## Intent
Between two segments of product footage, give viewers one sentence to catch their breath: say clearly "what comes next and what it is worth". The letterpress texture puts the title card in the same world as paper-and-ink style product footage.

## Motion essentials
- Single-sentence copy enters word by word: scale presses down from large to 1 + blur to 0 + opacity (the letterpress recipe); the demo copy is the video-shotcraft slogan
  "Direct the film. / Let the agent shoot it." (emphasis word *shoot*); the word list can mark `br` to force a line break, keep the two lines close in length with no orphan word
- Each sentence has exactly one key word: italic + accent color (amber in the template film)
- An accent-color short underline closes it with scaleX 0 to 1
- At the end the whole card fades out to hand off; can carry a small mono subline + DigitRoll digits

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Word-by-word entrance | word i delay = 4 + i·4, 9f, bezier(0.2,0.75,0.3,1); scale 1.28 to 1 + blur 7px to 0 + opacity | A scale start of 1.28 is the sweet spot for the "pressed" read; compare the dark-field TitleCard which uses a 40px rise + blur 10, the same recipe in light and dark versions |
| Key word | italic + accent color oklch(52% 0.115 65), exactly one accent per sentence | Two accents equal no accent; pick a feature name or benefit word as the key word (C2) |
| Underline | 16 to 34f scaleX 0 to 1, 220×6px accent color | The underline is the closing signal; its appearance announces the card is about to end |
| Duration | all 4 title cards in the film are 50-55f (≈1.8s) | Title card duration is standardized: the time it takes viewers to read one sentence; longer drags the rhythm, shorter cannot be read |
| Layout | font size 116/serif; paper ground oklch(97.5% 0.008 82) + central warm radial light; 8f fade out at the end | Paper ground + warm light in the same color family as the product footage keeps the card from looking like an ad break |
| Subline | small mono text + DigitRoll (demo "12 shots rendered today"); digit-roll parameters are in the counter row of the list-stack-press card | A concrete number in the subline is most persuasive; the digit roll must land before this card fades out (lesson learned), so plan the beats backward from the card's fade-out frame |

## Sound
Title card entrances are uniformly pinned to swoosh-quick (the template film pins its four title cards at f220/565/725/885 with the same sound). Same sound for the same kind of element is vocabulary discipline (S2); the card itself has no landing accent, leaving the energy to the shots before and after.

## Known pitfalls
- Copy must be concrete: include a product feature name + a concrete benefit. Abstract metaphor words were rewritten word for word by the user (C2: "one board" changed to "one place to go", "Paper Radar" added); rewrite the copy once against the final shots after the picture is locked (C1)
- An important feature needs a lead-in title card before it appears (C2 ruling: a lead-in line should come before the document shot, such as "Every project, linked to your weekly report"). The title card is a chapter signpost, not decoration

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/paper-title-card/PaperTitleCard.tsx (originally template/src/aifl/PaperTitleCard.tsx, parameterized: words/sub/subDigits accept swapped copy)
