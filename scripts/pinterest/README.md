# MomRise → Pinterest pipeline

Automated, with one human click per week. Recipe pages on momrise.app become
Pinterest pins with MomRise-owned images, posted through the official API.

```
recipe pages (r/<slug>/)                         every site deploy
  └─ make_cards.py → r/<slug>/pin.png            (static.yml)
       page og:image / schema image → the card
queue.py  → PR "Pinterest batch <date>"          Mondays (pinterest-queue.yml)
  └─ a person reviews the previews, merges        ← the only manual step
publish.py → POST /v5/pins, 2 per day            daily (pinterest-publish.yml)
  └─ posted.json on the pinterest-state branch
```

## Why it is built this way (legal posture)

| Risk | What the pipeline does |
|---|---|
| **Copyright in food photos.** Every curated recipe's `image_url` hotlinks the source blogger's photo. | Never used. Pins and recipe pages use a card MomRise renders from facts (name, time, servings, ingredient list). Ingredient lists are facts, not copyrightable. `make_cards.py` also removed the blogger photos from all recipe pages, link previews and schema. |
| **Recipe text.** | Instructions on the pages were rewritten (see `generate-recipe-pages.js`), and every page, card and pin description says "Recipe adapted from <site>". |
| **Pinterest automation rules.** Community Guidelines: "Don't use automation that hasn't been explicitly approved by Pinterest." Developer Guidelines: for scheduled publishing "the end user must choose each Pin to be published." | Official API only, with an approved app. Nothing posts until a person merges the weekly batch PR. 2 pins/day cap, no duplicate pins (each recipe is pinned once). |
| **"No surprises" links.** | Each pin links to that recipe's own page. Never to the App Store from a recipe pin. |
| **Storing API data.** Developer Guidelines: "you may not store any information accessed through ... the API." | `posted.json` holds only our own slug + date. Nothing from API responses is saved. |
| **Font.** | Andika New Basic, SIL Open Font License, already bundled with the app. |

## One-time setup

1. **Pinterest business account** for MomRise. Claim the `momrise.app` domain in
   its settings. The repo's notes say Pinterest's new-domain spam filter blocked
   momrise.app; claiming the domain and appealing through Pinterest support has
   to clear that first, because every pin links there.
2. **Developer app** at developers.pinterest.com, owned by that account. Ask for
   Standard access and describe it as "first-party scheduler; a person approves
   every pin". Add redirect URI `http://localhost:8085/`.
3. **Boards**: create them (for example Dinners, Breakfast, Desserts, Snacks).
4. **Token + board IDs**: `python scripts/pinterest/get_token.py <APP_ID> <APP_SECRET>`.
5. **GitHub → Settings → Secrets and variables → Actions**:
   - `PINTEREST_APP_ID`, `PINTEREST_APP_SECRET`, `PINTEREST_REFRESH_TOKEN`
   - `PINTEREST_BOARD_ID` (default board) and optionally `PINTEREST_BOARD_MAP`,
     e.g. `{"Dinner":"123","Main":"123","Dessert":"456","Breakfast":"789"}`
     (matched against each recipe's category).
   - Optional variables: `PIN_BATCH_SIZE` (default 14), `PINS_PER_RUN` (default 2).
6. **GitHub → Settings → Actions → General**: tick "Allow GitHub Actions to
   create and approve pull requests" (the queue opens the approval PR).
7. Validate one recipe URL in Pinterest's Rich Pins validator.
8. Run "Pinterest — queue weekly batch" manually once, merge the PR, then run
   "Pinterest — publish approved pins" with dry run ticked to check it.

## Day to day

- Monday: a PR shows up with ~14 card previews. Delete any entry you don't want
  (add its slug to `skip.txt` on the `pinterest-state` branch to never see it
  again), then merge. That's it.
- Pins go out 2 a day. A failed post fails the workflow, and GitHub emails you.
- New recipes: run `scripts/generate-recipe-pages.js` as before; the next deploy
  renders their cards, and the next Monday batch includes them.
- If the refresh token is rotated, the publish log warns; paste the new one
  into the secret.

## Superseded: do not enable

- `functions/pinterest_autopin.js` (Aug 2026, never deployed, `config/pinterest.enabled = false`)
  posts with no human approval and uses `magazine_pin_url` images. Keep it off.
- The `magazine_pin_url` images (Firebase Storage `pins/*.png`) are the source
  blogger's photo with a "Photo: <site>" credit. A credit is not a license, so
  these are as risky as the raw photos, and they are publicly readable in the
  bucket. Recommended: delete `pins/` in Storage and the `magazine_pin_url` field.
- `admin/pin-generator.html` now uses the owned cards for manual pinning.

Not legal advice. The riskiest item (blogger photos) is removed entirely, but
the in-app recipe library still shows those hotlinked photos; that is outside
this pipeline.
