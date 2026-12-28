# CFT Gramplet — Development notes

[README.md](README.md) ● [Help.md](Help.md) ● [DEVELOPMENT.md](DEVELOPMENT.md)

Development build 1.1.0 dev31 — compact details, represented parent relationships and numeric-only defaults. Registration is set to 1.1.0 (BETA).

## 1.1.0 dev31 — Compact details and numeric-only defaults

- Keep the original panel spacing, margins, buttons and label styles. Combine name/ID and event date/place, and show one line for each represented parent with the original relationship type. Use the same child-family record selection as the graphical biological classification; exclude the extra ancestry generation and collapsed duplicate rows. Preserve the existing own-family listing.
- Restore defaults only resets the numeric visual controls, including numeric annotation controls and the manual time scale; preserve Auto/manual mode, all checkboxes, font, annotation text and parental family ordering. No changes to export defaults or saved preference validation.
- Update Help and translations. Live Gramps validation remains pending.

## 1.1.0 dev30 — Non-modal details and keyboard pan

- Make the person details popover non-modal so a pointer press outside it reaches the CFT canvas; the existing press handler closes the popover and can immediately start a drag. Esc closes the panel from the canvas or popover. Existing double-click navigation, selection highlight and anchor geometry retained.
- Make the canvas keyboard-focusable, grant focus on a primary click or wheel zoom, and pan by 40 viewport pixels in the arrow-key direction only when the focused, active canvas is enlarged. Existing viewport bounds apply; modified keys and keys in other widgets are not intercepted. The same interaction is available in the independent legend.
- Update Help in both languages and the Changelog. No change to drawing, settings, navigation targets or export. Live GTK/Gramps interaction remains to be verified.

## 1.1.0 dev29 — Details panel placement

- Anchor the GTK details popover to the visible bounds of the clicked person box or child glyph, rather than to the mouse pointer. Use the nearest matching glyph for name-label clicks; transform the hit region through the current zoom/pan, and prefer the side with more space. GTK retains its window-constrained placement fallback. No viewport, hit-testing, drawing, settings or export changes.
- Standalone coordinate tests cover unzoomed and zoomed/panned views, clipped glyphs, repeated IDs and label clicks. Live Gramps placement remains to be tested.

## 1.1.0 dev28 — Selection highlight and relationship types

- Preserve the original serialized Gramps relationship type separately for father and mother in each parental family of the normalized snapshot. Missing parents occupy a None slot. Retain the existing family-level biological flag, eligibility, ordering and child-symbol encoding unchanged.
- Double the original outline thickness of every visible adult box and child symbol with the inspected person's ID while their details popover is open. Selection is local to the interactive canvas; closing the popover or resetting the interaction clears it. Export, legend, fills, hatching, arrows, hit geometry and layout are unchanged.
- Standalone Cairo checks: unselected rendering is pixel-identical to dev27 on the repeated-ancestor test; hit regions remain identical with or without selection; repeated adult boxes, child symbols, mixed relationships and dashed boxes highlight. Mocked adapter and controller checks passed. Live Gramps interaction remains to be tested.

## 1.1.0 dev27 — Title baseline calibration

- Preserve the established visual title size at factor 1.0 by changing the underlying reference from 16 to 20.8 (16 × 1.3). The title fitting, reserved band and font policy remain unchanged. Existing explicit factors are not rewritten; use 1.0 for the reference size.

## 1.1.0 dev26 — Clearance above the union line

- When a dated union line is drawn, raise the entire name block slightly if there is sufficient free space. Respect measured ink, line thickness, box boundaries and local obstacles, keeping aligned partner names aligned. Existing name spacing, date/age positioning, fonts and other preferences remain unchanged.

## 1.1.0 dev25 — Title size default

- Set Title font size factor to 1.0 for new preferences and Restore defaults. Existing saved values remain unchanged until explicitly reset. No other visual default or drawing logic changes.

## 1.1.0 dev24 — Name-line readability

- Slightly increase the measured gap between the two name lines when space permits, moving only the upper line. Preserve existing box and ring clearances, aligned name blocks, font sizes, date and age positions, and compact fallback behavior.
- Verify every shared visual default and the generation default against 1.0.0 RC14. Keep Enable single-person roots disabled and Biological parents first; retain the Restore defaults exception for interaction hints. No preference value changes are required.

## 1.1.0 dev23 — Individual versus family root

- Individual root: no selected family, no child glyphs, disabled family menu. All own families appear as centred edge ticks (without a before/after reference).
- Family root: selected complete or single-parent family, with children. Both single-person layouts remain centred. The action is available for any eligible own family.
- Automatic navigation selects the first eligible own family, or the individual when none exists; preserve the original complete-couple mode and parental fallback when the setting is disabled.
- Rename the setting to Enable single-person roots; keep its stored key and default. Remove the obsolete projected-family caption and update documentation and translations.

## 1.1.0 dev22 — Missing partner label

- Use “No partner recorded” rather than “Unknown partner” when an own family has no identified partner. This describes the available data without inferring the existence or absence of a partner.
- Update both Help guides and all seven translation catalogs. No changes to data selection, root navigation or chart rendering.

## 1.1.0 dev21 — Family details and setting label

- Display every own family once, in Gramps family order, headed by “Family – {relationship}” using the recorded relationship type. Include unmarried and single-parent families, with marriage dates and places when recorded.
- Rename the display setting to “Enable individual root representation”; retain its preference key, default and behavior.
- Update both Help guides, README and all seven translation catalogs. Chart rendering, parental family selection and root navigation remain unchanged.

## 1.1.0 dev20 — Context-sensitive root actions

- When individual roots are enabled, show the couple-root action only if the selected person has an identified partner in an own family; otherwise the individual-root button uses the full width. Reuse the existing details-panel family scan, without adding any read or ancestry traversal to chart construction.
- Revalidate own-couple eligibility at action time. If a record edit removes the last partner of an explicit couple root, return to automatic individual-root navigation. Keep the original parental fallback when the setting is disabled, and default double-click behavior unchanged.
- Update both Help guides and README. No renderer or translation string changes.

## 1.1.0 dev19 — Enable individual root

- Rename the existing display option to Enable individual root. Retain the stored preference key and default. When disabled, restore original couple-based root navigation and the original Set as CFT root action; when enabled, offer both individual and couple root actions.
- When the option is turned off, clear explicit root mode and reselect the corresponding complete family when possible; otherwise use the usual parental fallback. Reject stale explicit navigation actions when disabled.
- Reduce the details panel's minimum content width from 540 to 400 pixels. Keep the two buttons equal-width when available, and retain wrapping for long details.
- Update both Help guides and all seven translation catalogs. The CFT drawing and relationship logic are unchanged.
- Validation: 12 feature-gate and preference-transition checks (including clearing the explicit mode and preserving the selected family where possible); Python syntax checked and all seven MO catalogs verified. Native Gramps/GTK testing remains pending.

## 1.1.0 dev18 — Individual-root child caption

- Place the individual/couple root actions side by side in an equal-width GTK row, below the full-width Edit person action.
- When the explicit individual root has children in the selected family and an identified hidden partner, draw a localized “Children with {partner}” caption below the child symbols. Use the partner's recorded display name; do not normalize or traverse the partner's ancestry. Omit the caption for standalone roots, families without children, and families without an identified partner.
- Fit the complete caption using the existing font style, and reserve its measured ink for the root label fallback and existing vertical envelope. No other drawing or navigation changes.
- Update both Help guides and all seven translation catalogs.
- Validation: 36 caption renderings across short and normal lifespans, depths 2/4/7 and both root positions using standalone Cairo; caption bounds, separation and text checked. 18 no-caption drawings matched dev17 pixel for pixel. Seven compiled translation catalogs verified. Native Gramps/GTK/Pango testing remains pending.

## 1.1.0 dev17 — Explicit individual and couple root

- Add two root actions to the details panel, including for the current root. Explicit root mode is local to the selected person and Gramplet instance, retained through family selection and refresh, and reset on navigation to a different person or database. Double-click retains default navigation and the global setting is unchanged.
- In explicit individual mode, project only the chosen member of the selected family; retain the full original record separately. List only the individual's own families in Gramps order. Show exactly the selected family's children, using the original pair and relationship classification, without displaying the partner or the partner's ancestry. Standalone individuals retain an empty child strip.
- Include the explicit mode and internal root key in snapshot identity; preserve the existing renderer and ordinary couple/single-parent paths. Explicit couple mode retains the original eligible parental fallback where no complete own family exists.
- Update both Help guides and all seven translation catalogs.
- Validation: 108 explicit individual-root synthetic snapshot/preprocessing scenarios, 10 local navigation transitions, 72 headless Cairo renders with hit-region verification across visible depths 2–7, and all 1,752 previous selection/retention scenarios. Seven compiled translation catalogs verified. Native Gramps/GTK testing remains pending.

## 1.1.0 dev16 — Eligibility and navigation audit

- Fix an eligibility bypass: refreshing a previously selected root could retain an ineligible parental family via the existing root-retention path. Apply the same exclusion to retained roots, root menu choices for the active child, and explicitly requested snapshots. Preserve the active person's own unions and explicit navigation to other unrelated unions of the displayed partners.
- Read relationship values only for identified parents. Clarify comments separating ancestry eligibility, binary graphical classification and child membership; preserve the selection order and all graphical behavior from dev15.
- Update the parental-order tooltip and no-root message, all seven translation catalogs, and both Help guides. Historical changelog entries are retained.
- Validation: 1,554 synthetic selection and dev14 classification/child-membership regression checks, plus 198 root-selection checks (including reproduction of the dev15 retained-root bypass, all three ordering policies, own unions, individual roots, mixed links, and explicit ineligible snapshot rejection). All Python files parse, seven MO catalogs verified. Native Gramps/GTK testing remains pending.

## 1.1.0 dev15 — Parental family eligibility

- Exclude families from ancestral selection only if every identified parent has a Sponsored or None relationship. Unknown remains eligible. A mixed family with at least one eligible parent remains eligible, with the original recorded pair and classification.
- Preserve the existing ordering policies, first-family tie breaking, and all recorded child memberships, symbols and relationship classification. No rendering, database, or preference changes.
- Update both Help guides and release notes.
- Validation: 1,554 synthetic adapter selection checks across all three ordering policies, relationship pairs, single-parent families and multiple-family permutations. Child memberships, ordering and binary classification match dev14. Python syntax checked. Native Gramps testing remains pending.

## 1.1.0 dev14 — Date range labels

- Preserve both recorded year bounds for birth and death range labels independently of the existing representative years and date certainty flags. Prefer the full range, abbreviate the second year within the same century only if needed, and fit the text rather than ellipsizing an endpoint.
- Keep lifespan geometry, age rules, non-range date formatting, wedding/split symbol conventions and the native Gramps detail panel unchanged. The panel already uses Gramps' date displayer for original dates. Marriage/split ranges are not introduced as new text labels.
- Update both Help texts.
- Validation: 108 standalone Cairo renders across 2–7 levels, both root modes, 3 canvas sizes and 3 width factors; date-label fitting (including same- and cross-century ranges), no ellipsized range endpoints and unchanged representative birth/death years checked. Gramps/Pango interactive validation is pending.

## 1.1.0 dev13 — Lighter Unknown gender fill

- Change the CFT Unknown fill from #E8E8E8 to #EBEBEB. No other functional changes. Preserve native Gramps colors.

## 1.1.0 dev12 — Softer Unknown gender fill

- Change the CFT Unknown fill from #D9D9D9 to #E8E8E8. No other functional changes. Preserve native Gramps colors.

## 1.1.0 dev11 — Unknown gender color

- Change only the CFT Unknown fill from white to light grey (#D9D9D9), including person boxes, child glyphs, rings and the legend. Keep white dashed boxes for insufficient temporal information.
- Preserve the native Gramps palette option, fallback behavior, other CFT colors and all layout logic. Update the README and both Help texts.
- Validate color mapping, native palette overrides and unchanged white dashed boxes with standalone Cairo. Native Gramps visual validation remains pending.

## 1.1.0 dev10 — Date readability and bounded generation spacing

- Increase the preferred date/age row pitch from 0.040 to 0.050 of the reference box height; allow a minimum ink-to-ink separation based on measured text. Retain the existing name placement and date anchors, and improve consecutive metadata spacing for individual roots.
- Cap the empty vertical gap between occupied generation envelopes at half the reference box height (a 1.5-reference-height pitch for full-height envelopes); centre the tree vertically if this leaves unused space. Retain the reference lifespan scale, title/footer margins, horizontal placement and existing ancestry/relationship semantics.
- Validation: 216 standalone Cairo renders across 2–7 levels, complete and individual roots, sparse branches, automatic and manual spans, and three canvas sizes. Generation envelope gaps and hit-region availability checked; reviewed two sparse/two-level examples. Native Gramps/Pango validation remains pending.

## 1.1.0 dev09 — Adaptive generation spacing

- Budget a common reference lifespan-box height at the automatic time scale, allowing more clearance between occupied generation envelopes.
- Distribute space between generations within fixed outer margins. Increasing the manual years per generation box reduces lifespan-box heights and increases inter-generation clearance without expanding the exterior margins. Keep root labels outside short boxes in the budget; reserve space above the top generation for names and ancestry markers.
- Retain the compact GTK footer, existing horizontal layout, user font settings, single-root and non-biological representation rules.
- Validation: 378 headless Cairo renderings covered two to seven visible levels, complete and individual roots, short lifespan, manual spans from 100 to 250 years and varied canvas sizes, font factors, box width and title settings. Generation gaps, outer margins and hit bounds checked. Native Gramps/GTK/Pango testing remains pending.

## 1.1.0 dev08 — Vertical space and documentation

- Reduce GTK footer margins without changing the citation font, link, or fit controls.
- Reclaim surplus space between the tree and the database/date footer by measuring root ink, including labels outside short boxes, then shifting all generations together. Reuse reclaimed vertical space where the title band permits it; retain the footer text size and inter-generation layout.
- Correct the README version headings and the location of Use Gramps gender colors (Display).
- Validation: 108 paired headless Cairo renderings (two to seven visible levels, complete and individual roots, short lifespan, three canvas sizes and two font factors); hit-region identities and horizontal bounds preserved. Native GTK/Pango testing remains pending.

## 1.1.0 dev07 — Single-root label spacing

- Increase the vertical separation between the name and metadata in the individual-root label block, including compact placement and the below-box fallback. Retain the existing box geometry, name-line pitch, date-line pitch, font policy and couple rendering.
- Confirm that both Help files retain the video tutorial URL introduced in dev06.
- Validation: 25 headless Cairo placement checks passed (including one or two name lines, omitted metadata, compact boxes, below-box fallback and child strips); Python syntax checked. Native Gramps/Pango interactive testing remains pending.

## 1.1.0 dev06 — Video tutorial

- Add the YouTube tutorial link to the English and Portuguese Help files. No functional changes.

## 1.1.0 dev05 — Legend alignment

- Align the non-biological child glyph and label with the other child legend rows. Use the same symbol dimensions and font size. No change to the CFT drawing itself.

## 1.1.0 dev04 — Child relationship pattern

- Add clipped diagonal hatching to non-biological child glyphs without changing their gender color, dimensions, status triangles, or existing dashed arrow shafts. For no-news glyphs, hatch the primary triangle.
- Determine the relationship for the actual parental family represented, including children with multiple recorded parental families. Retain the existing merged-couple policy for repeated unions; prefer the selected ancestral family for a connecting child and the representative record for others, then recorded family order.
- Extend the existing legend relationship example and help text; no new translation strings.
- Validation: Cairo rendering and all six parentage, couple, individual-root, order, settings and coexistence regression scripts passed; native Gramps testing remains pending.

## 1.1.0 dev03 — Recorded parental relationships

- Keep all recorded children and their source order. Each parental family is classified as biological only when every identified parent has a Birth relationship; Unknown and mixed relationships are non-biological for CFT.
- Select the first parental family under the global ordering (biological first, non-biological first, or Gramps order). Preserve source order within each class and retain the actual recorded parent pair.
- Cache snapshots by parental order as well as root identity and root mode. Retain all family memberships for offspring and descendant status. Legacy snapshots retain their existing biological input schema.
- Carry the selected relationship classification through preprocessing to the connector shaft; the geometry and arrowhead remain unchanged. Single-root connectors follow the same rule.
- Maintain the existing merged-couple representation, including its child sequences and representative family for repeated unions. No database changes.
- Update the Help text, legend and translation catalogs; screenshots await native Gramps testing.
- Validation: synthetic Gramps record interfaces exercised all three policies across several generations, mixed and Unknown relationships, exact single-parent root membership, parental fallbacks and cache projection. Cairo tests confirmed identical connector control points and arrowheads, with dashes only on the shaft; complete-couple regression images and hit regions match stable for biological-only inputs. The previous single-root geometry, child order, settings and coexistence checks pass. Seven updated translation catalogs were compiled and verified. Native interactive Gramps testing is pending.

## 1.1.0 dev02 — Integrate the published stable release

- The functional changes in the published 1.0.0 stable release were already integrated in dev01. Port the final comment review, consolidated stable release history, revised READMEs and Release MANIFEST into the 1.1 line.
- Preserve the optional individual root, its navigation, cache behavior, exact selected-family sequence, geometry, settings and all seven development translation catalogs. The stable release is unchanged.
- Isolate the working build under the CFTGrampletDev plugin ID and directory, using its own Python module names, preference manager (cft-gramplet-dev), and diagnostic log.
- The Display screenshot in both Help guides is still from the stable release; the new checkbox is described in the text.
- Validation: all executable drawing and genealogical logic matches dev01 after reversing the namespace changes. Complete-couple Cairo renderings and hit regions match the stable version; single-root geometry, family order and settings tests pass. Simulated co-installation confirms distinct plugin registrations and independent preference persistence. Actual dual installation in Gramps remains to be tested.

## 1.1.0 dev01 — Integrate the release-candidate changes

- Retain the single-root option (disabled by default), root selection, navigation, caching, the exact selected single-parent family, and the 1.0.05 individual-root label and connector geometry.
- Adopt RC11's explicit per-family biological child sequence, merged-order behavior for repeated couples and chronological fallback for legacy snapshots. A selected single-parent root uses its exact child-reference sequence, not a merged sequence.
- Apply RC11's 25-character name abbreviation default and adaptive Box width factor (0.5–3.0) with generation multipliers 1.50, 1.35, 1.20, 1.00. The single root uses the parental generation multiplier (1.35) and the expanded ancestry slot widths; its width remains equal to an individual box in the parental generation.
- Port RC11's Settings layout, ancestry legend label, all seven translation changes and Help captures. Retain the individual-root control and Help instructions. The Display capture is from RC11, before the additional single-root checkbox; refresh it once the development build is visually validated.
- Validation: complete-couple renders and hit regions match RC11 pixel for pixel in synthetic populated trees at all six ancestor-generation counts, with width factors 0.5, 0.7, 0.9, 1, 1.5, 2 and 3. Individual-root rendering tested for both sexes, exact single-parent family, standalone root, partial parent, recorded child order, glyph status and top-entry arrow. Settings persistence, Cancel and Restore defaults passed; GTK 3 English dialog minimum height is 582 px with the additional checkbox. All seven MO catalogs compiled and verified. Gramps/Windows interactive testing remains pending.

## 1.0.04 — Individual-root geometry and labels

Use the parental-generation box width for the single root. Reserve a vertical gap between the centred root and parental family by moving only the parental generation towards the grandparents when necessary. Keep name, date and age labels together inside the root box when possible, otherwise below it and its child strip, never above it. Preserve the selected child's normal status glyph in the parental strip; route the arrow from the glyph itself instead of forcing an ancestor triangle. Complete-root rendering and the release notes remain unchanged.

## 1.0.03 — Optional individual root

The Display preference `show_individual_root` defaults to false. When enabled, stored single-parent families are eligible roots alongside complete families; a person without an eligible family uses an internal standalone key, never a new database record. Single-parent roots filter child IDs by the exact selected family. The occupied root half is expanded horizontally to centre the parental family; the root person box is centred and the incoming arrow enters its top. Further ancestors retain the usual binary placement, including partial parental pairs. Cache keys include the root mode. Complete-family drawing and the disabled mode retain their previous behavior. Help text and translations are updated; screenshots remain pending. The 1.0.0 release notes are unchanged.

## 1.0.02 — Root family order

The initial root uses the first eligible family in the active person's stored Gramps order. The root menu merges the stored family lists of the displayed partners without duplicates, preserving both relative orders whenever compatible. Conflicts are resolved in favour of the active partner (father if neither is active); the selected family is retained. Explicit navigation and retained root selection still take precedence over the default. Root eligibility, parental fallback, incomplete-family filtering, merged ancestral pair navigation, marriage geometry and edge ticks are unchanged. The 1.0.0 release notes are unchanged.

## 1.0.01 — Other family indicators

Edge ticks count individual Gramps family records in their stored order, including records without an identified partner or marriage event. The selected root record is used exactly; complete ancestral pairs with repeated family records retain the existing chronological representative used for navigation; partial ancestral pairs use the selected biological parental record. The marriage geometry, existing preference key, root eligibility, combo box and navigation are unchanged in this step. Settings and legend translations and Help text are updated; Help screenshots await replacement. The 1.0.0 release notes are unchanged.

Beta 0.9.0 was based on internal development build 1.0.59. The 1.0.x version numbers in the early historical notes below refer to internal builds, not to previous distributed releases. The current behavior is summarized in the data flow and post-0.9.0 development sections; historical descriptions may no longer apply.

For installation and usage, see [README.md](README.md).

The CFT visualization implements the design introduced in the 2019 paper in *Information Visualization*. See the in-application Help for usage, the paper, the University of Porto project website and the Charles II case study. The Gramplet and its independent window also include a clickable citation to [Borges (2019)](https://doi.org/10.1177/1473871619845095) below the canvas. This citation is not part of the exported image.

## Source organization

| Module | Responsibility |
| --- | --- |
| `CFTGrampletDev.gpr.py` | Gramps add-on registration and version metadata |
| `CFTGrampletDev.py` | GTK interface, Gramps lifecycle, scene selection, navigation and dialogs |
| `cft_dev_gramps_adapter.py` | Read-only conversion of Gramps records to the CFT input schema |
| `cft_dev_preprocessing.py` | In-memory binary ancestry traversal, date estimates and child classification |
| `cft_dev_cairo_renderer.py` | Layout, glyphs, connectors, hit regions, legend and export |
| `cft_dev_viewport.py` | Independent zoom and pan geometry |
| `cft_dev_preferences.py` | Shared persistent preferences and change notifications |
| `cft_dev_person_details.py` | Recorded names, dates, places and marriages for contextual lookup |

## Data flow and conventions

1. The adapter follows the active person’s family handles to read only the required ancestor couples or single known parents, their recorded children, and the family references needed to classify descendants. The scoped snapshot is reused for the same person, root mode, parental family order and generation depth while database records and name formats are unchanged.
2. Prefer the active person’s own complete unions. If none exists and individual-root mode is disabled, use the selected parental family if it is a complete couple, and retain the selected child ID and name as focus metadata. Individual-root mode also permits single-parent and standalone roots. If neither exists, no scene is constructed. For each valid root, preprocessing builds the binary couple slots, including one auxiliary generation. Partial ancestor pairs keep their known parent in the corresponding slot.
3. The renderer draws visible couples or single ancestors once (type-3 collapse), then draws the connectors from the child anchors to the correct descendant boxes. The focus child is highlighted only in the root strip.
4. The GTK controller manages the selected scene. Each viewport has its own zoom and pan; the inverse transform maps clicks to the renderer's hit regions. Person details are read directly from the database using stored handles.
5. Export renders the full scene independently of the viewport. PNG and JPEG use resolved raster dimensions; PDF uses a vector surface. Export is initiated from the Gramplet, not the independent window.

The implementation retains the original CFT field names (`nasc`, `last`, `cas`, `filhos`, `genero`, `status`, etc.) to preserve compatibility with the original algorithm. `_h` and `_m` identify the two partner slots. The root is generation 0 in the UI but generation 1 in the internal binary traversal. For `g` UI ancestor generations, the controller requests `g+2` internal generations and displays `g+1`; the auxiliary generation supplies connector geometry.

Estimated dates are used only for drawing. Their certainty flags are preserved; the contextual details use recorded Gramps values instead. The add-on itself does not write genealogy records; Edit person delegates editing and saving to the native Gramps editor.

## Runtime and maintenance

- Keep the `CFTGrampletDev` directory intact when installing or updating the development build; do not replace the stable `CFTGramplet` directory.
- The target is Gramps 6.0 with its GTK, Cairo, Pango and GdkPixbuf stack. No additional numerical or plotting libraries are required.
- The generation count, visual options, export directory and export options are shared and persisted through the Gramps configuration manager. The first launch of version 1.0.8 uses the new common defaults (two ancestor generations); legacy per-view preferences are not imported.
- Keep layout and rendering independent of GTK widget dimensions where possible. Changes to zoom must not affect exported files.
- When adjusting glyphs, keep the legend and click targets consistent with the intended encoding.

## Maintenance release validation (1.0.5)

Compared with version 1.0.4, this release changes formatting, comments, docstrings and version metadata only. All seven Python files compile. Their abstract syntax trees match the previous release after excluding comments/docstrings and the version string. Headless regression comparisons using synthetic families confirmed identical preprocessing results, Cairo rendering and click regions at 2–7 visible generations, identical legend pixels, viewport transforms, export dimensions and byte-identical PNG output.

Actual GTK/Gramps integration, Pango and JPEG were not exercised in this maintenance environment. No new runtime dependencies have been introduced.

## Experimental layout refinement (1.0.7)

Root and parent couple widths are 150% and 125% of the base width. The original height, chronological scale, font scale and child glyph widths are retained. The wider boxes use two given-name and surname words where available, with the existing abbreviation threshold. Long connectors blend toward local Bézier handles to reduce horizontal overshoot while preserving arrival at the appropriate box edge. This is not an obstacle-avoidance router.

## Shared preferences and live windows (1.0.8)

- The initial view shows the root couple and two ancestor generations.
- All CFT instances in People, Relationships and Charts share the generation count, visual settings and export preferences. Changes are saved in the Gramps user configuration directory.
- Each instance retains its own root-couple selection and one-step Back history; Gramps still controls the active person. Back restores the previous root and sidebar viewport, not the shared generation count.
- Open window creates a live view of its owning Gramplet. Root, generation and visual changes update the drawing, click targets, title and export target; a missing scene disables interaction and export. Each detached canvas retains its own zoom and pan.
- Help covers these behaviors, zoom, pan, Fit to window, person details, navigation, settings, legend and export. The Help button uses the optional MarkdownBased API to open `Help.md` or `Help-pt_PT.md` in Markdown Dash, selecting the initial document according to the Gramps language. The two filenames are distinct to allow manual navigation without automatic locale redirection. If the viewer is missing, inactive or fails to open, the registered `help_url` opens the published `Help.md` on GitHub. Keep the localized files beside the Python modules and screenshots in `media/`. No extra addon is required to run CFT.

### Validation and manual checks

All eight Python files compile. Headless tests with simulated Gramps/GTK interfaces checked the initial defaults, propagation to existing and newly created instances, reload of saved preferences, independent navigation history, live window refresh, current-scene click and export callbacks, independent zoom, invalidation of empty scenes, and window/subscriber cleanup. Actual Gramps 6.0 and GTK integration have not been tested in this environment. No renderer, preprocessing or adapter changes were made.

To update, close Gramps, replace the existing plugin folder with the supplied CFTGramplet directory, and restart Gramps. Check the Help dialog, change ancestor generations and colors in one view and switch to another, and verify settings persist after restarting. Open a detached window, change root (including via a person glyph), use Back, change generation count and verify the detached view and its export follow the active CFT. Also test an active person without a complete root couple.

## Name labels and legend (1.0.9)

Generations 0 and 1 use structured Gramps name components, omit isolated common particles, and prioritize the first given name and last surname. The renderer measures candidate lines with the active font and available width before abbreviating. The name abbreviation threshold determines which words are eligible for the four-letter abbreviation. A single available component may supply both display lines; this does not alter the recorded name. Deeper generations retain their previous label algorithm. The standalone legend illustrates the previous and subsequent marriage edge ticks regardless of whether they are enabled in the main visualization. No genealogy data or layout geometry has been changed.

### Validation (1.0.9)

All eight Python files compile. Headless tests cover label selection and width constraints, Portuguese name particles, absent name components, unchanged deeper-generation label logic, and rendering at all supported depths and two canvas sizes. The legend was rendered and visually inspected. Actual GTK/Pango and Gramps integration remain to be checked.

## Rendering refinements (1.0.10)

- In generations 0 and 1, omit only recognized one- and two-letter name particles; retain longer particles such as `van` and `von` when they fit.
- Blend stronger local Bézier handles into long and nearly horizontal connectors, including links to the root. Ordinary short links retain their previous geometry. The user curvature setting still controls the bend.
- Reduce missing-date marker radius in the tree by 30% relative to 1.0.9, preserving the existing spacing and saved preferences. The explanatory legend retains its marker size.

## Assumed lifespan (1.0.11)

The existing preprocessing parameter `max_age` is now a shared, persistent visual preference (default 95, integer range 65–130). A change rebuilds the scene in every subscribed controller and refreshes any open detached window. The threshold is passed into `compute` without changing its existing comparison or child-status rules. Recorded death dates take precedence; `avg_age` remains an internal 65-year estimate. Restore defaults resets the threshold. Older preference files without this key receive the default.

## Reverse-side connectors (1.0.12)

Reverse arrivals use a rounded detour outside the destination couple's footprint, including the child strip. Clearance scales with the couple's width and height and the curvature setting. Ordinary connectors are unchanged. This is destination-local routing, not global obstacle avoidance.

## Connector arrival refinement (1.0.15)

Replaces the rounded detours introduced in 1.0.12 with the original single cubic Bézier geometry from 1.0.11. Only the final control point is changed when the source is on the opposite side or the original arrival tangent points outward. For reverse arrivals its outward and downward displacement scales with link span, target size and curvature. Crossings with other boxes are allowed; there are no straight detour segments. The 1.0.13 legend and all other features are retained.

## Compact reverse arrivals (1.0.16)

Nearby reverse-side connectors with vertical separation use a compact turn with the controls between the two endpoint heights. The correction fades smoothly with distance and shallowness; long links and normal arrivals keep the 1.0.15 controls. This is still a single cubic, not obstacle routing.


## Visual controls (1.0.17)

The return clearance factor scales only the final lateral Bézier handle of reverse-side links (0.5–2.5; default 1). Title font size is independent of individual labels and export font size. Missing-date dot size is exposed without changing its default. The automatic title follows Settings. No legend is embedded in exports.

## Title layout (1.0.18)

The preview and exports use the same fixed `CFT for X and Y` title, built from full name components. A separate title band is reserved and the tree is uniformly scaled only when its highest visible box would overlap it. Hit regions follow the tree transform. The export-only custom title has been removed.

The footer is enabled by default and independently configurable. It uses the Gramps database name and local render date in ISO format. Only the title reserves an annotation band; the footer uses the lower-right corner without changing the tree scale. The clickable paper reference in the interface is right-aligned. The date of an exported figure is the date of rendering, not a genealogy event date.

## Interaction refinements (1.0.20)

Person-detail labels are non-selectable to avoid initial text-selection highlighting. The navigation button is labeled Set as CFT root; its behavior is unchanged. The shared, persistent `show_interaction_hints` boolean defaults to true and controls only the canvas hover hint, in all sidebar and detached views.

## Citation spacing (1.0.21)

The shared clickable citation label uses 16 px end, 8 px start and 6 px bottom margins in both views. Figure rendering and export are unchanged.

## Horizontal fitting (1.0.22)

The renderer computes canonical connector paths before painting and fits their exact cubic Bézier horizontal extrema and visible box widths within a symmetric 2% safety inset. The existing vertical title fit and the horizontal fit share a uniform scale; connector geometry, root centering and hit regions are preserved. The same fitting applies to interactive views and exports.

## Presumed living children (1.0.23)

The shared `missing_news_age` preference defaults to 30 (range 1–65). For children without a recorded death, partner or descendants, a known birth year yielding an age from zero through the threshold produces status `l` and a corresponding `child_ages` entry. The maximum assumed lifespan remains an upper bound. Children above the threshold, with unknown birth year or explicitly recorded but undated death retain the missing-news triangle. Dated death categories and ancestry/partner/descendant precedence are unchanged. Since 1.0.24, the living glyph uses age divided by 18 (adulthood), capped at full height, as its fraction of the existing child strip (minimum 4% for visibility). This scale is independent of the configured missing-news threshold, which affects classification only. Ages use reference year minus birth year, as elsewhere in the CFT. Changing the threshold rebuilds shared scenes and updates detached windows.

## Native person editing (1.0.25)

The details popover offers Edit person for any represented person, independently of root navigation. It delegates to Gramps EditPerson using the current database and stable person handle. A read-only database disables the action. Record signals rebuild the current scene; the sidebar restores its captured zoom and pan when the same root is still selected. Detached windows keep their own transforms. No Back entry is created by editing. If an edit removes the selected complete root couple, the normal root-selection fallback applies.


## Last evidence of life (1.0.26)

Replaces the separate `missing_news_age` preference from 1.0.23–1.0.25. Old saved values are ignored; `max_age` remains the shared upper bound for assuming a person is living (inclusive, as in the existing lifespan rule). For children without a recorded death, partner or descendants, use current age up to `max_age`; otherwise use the latest eligible life event relative to a known birth year. An undated recorded death cannot trigger a living assumption. Status `l` represents both kinds of age with the same bar scale (full at 18). If no usable evidence exists, retain status `n`. Existing recorded-death and relationship categories keep their priority and geometry. The adapter accepts selected standard life-event types and explicit participant roles, excludes posthumous and unknown/custom event types, and the preprocessing rejects events before birth, after the reference year, or with only an upper bound (BEF). Ages retain the original year-level precision. No database writes.

## Double-click navigation (1.0.27)

The viewport defers single-click details for the GTK double-click interval plus 30 ms. A native double-button press must target the same person as the first click; navigation takes place on release only if no drag occurred. The shared `navigate_person` method enforces complete-couple eligibility and one-step Back. Pending clicks are canceled on scene invalidation, zoom, resize, unmap, destroy and drag. Both sidebar and detached windows use the same interaction controller. No changes to the renderer or genealogical computation.


## Couple time scale and grouped settings (1.0.28)

`auto_couple_span` defaults to true, preserving the existing automatic scale. `couple_time_span` (100–250 years, default 100) is used only in manual mode. The renderer applies a single scale across the tree in preview, detached view and export. These preferences trigger a redraw, not preprocessing. They are independent of the assumed lifespan (`max_age`) and child age scale. The settings dialog has Display, Geometry & dates, and Colors tabs. Restore defaults re-enables automatic mode.

## Export dialog simplification (1.0.29)

Removed the raster memory estimate and large-image confirmation. Valid exports proceed directly to the file chooser. Dimension and format validation, overwrite confirmation and actual export error handling are unchanged.


## Categorical child glyphs and legend (1.0.30)

The former `l` status is merged into `s`. Presumed or last-known life uses a full bar, even in infancy; the age is used only to decide whether sufficient evidence exists, not to scale the glyph. `child_ages` is no longer emitted. Only recorded deaths under 5 (`i`) or at ages 5–17 (`m`) use reduced bars. Adult deaths, missing-news triangles and the precedence of ancestor, descendant and partner symbols are unchanged. Both the tree and legend share categorical bar fractions. The legend adds three color swatches before Children, uses seven status examples in categorical order, and increases vertical spacing.


## Settings refinements (1.0.31)

Clarified the individual label font factor and previous/subsequent marriage option; added explanatory tooltips for these controls and reverse arrow clearance. The default arrowhead factor is 1.5 (existing saved arrowhead choices remain unchanged). The missing-value dot reference factor is now 1.0, with twice the previous base radius; its range is rescaled to 0.25–2.0. The persisted visual schema migrates old dot factors by dividing by two exactly once, preserving the rendered dot size. No changes to tree geometry, child classification or legend layout.


## Reference arrowheads and settings tooltips (1.0.32)

Arrowhead factor 1.0 now corresponds to the previous 1.5. The supported range is 0.3–2.0, maintaining the previous maximum physical size. Visual schema 3 maps legacy 1.0 to the new reference (the old default cannot be distinguished from an explicit selection); other valid factors are divided by 1.5. The schema 2 dot migration remains independent. The legend keeps its original arrowhead size. Every visual setting, including color labels and buttons, has an explanatory tooltip. No genealogy or layout changes.


## Simplified vertical time scale selector (1.0.33)

The Settings checkbox and manual spin button are replaced by one **Years per generation box** selector: Auto or 100–250 years in five-year steps (including a previously saved off-step value if needed). The existing `auto_couple_span` and `couple_time_span` preference keys and renderer remain unchanged. Choosing Auto resets the inactive manual value to 100. Restore defaults selects Auto. Help and the tooltip explain the shared vertical scale and its effect on overlaps.


## Settings margins and title-free layout (1.0.34)

The Settings dialog action area has an additional 8-pixel bottom and end inset. Other dialogs and toolbars are unchanged. When the title is hidden, the existing horizontal fit is retained and the vertical drawing scale can expand by up to 10%, subject to the highest visible box and safety margin. The shared time scale and child-symbol proportions remain consistent; hit regions follow the same transform as the drawn tree. Title-visible geometry is unchanged. The footer already uses the lower-right corner and never reserves a separate band, so toggling it does not alter tree geometry.


## Chronological marriage order (1.0.35)

One normalized date key orders marriage details, root couples and additional marriage marks by recorded start year, month and day. Missing dates come last; ties retain Gramps record order. For partial dates, missing month/day sort before known month/day within the same year/month; qualified dates and ranges use the recorded start. Earlier/later tick positions for undated marriages reflect this convention, not established chronology. The existing merge of repeated unions with the same partner is retained. No changes to visual settings or genealogical records.


## Visual refinement (1.0.36)

Child rectangles use the existing rounded-rectangle primitive (radius 10% of the shorter side). Child triangles use gently softened vertices (8% of their shortest edge). The shared stroke and connector arrowheads use
#555555; text and missing-date dots retain their original colors. Adult
boxes retain their existing rounded corners. The legend uses the same child glyphs as the tree. Layout, hit regions, line widths and all user preferences are unchanged.


## Visual refinement follow-up (1.0.37)

- Reduced the default line width factor from 1.0 to 0.7 for a lighter overall appearance.
- Reduced the maximum height of offspring bars slightly by changing the strip height from 8% to 7.5% of the couple box height.
- Rounded direct-ancestor arrows subtly by using round caps/joins on the connector shaft and a softly rounded arrowhead.


## Marriage and divorce date line visibility (1.0.38)

- Keep the chronological origin identical to 1.0.36, shortening child bars without moving the adult boxes or marriage dates. Move child triangles, hit regions and connector departure anchors together.
- Apply a minimum 0.65 logical canvas unit stroke to known marriage and divorce date lines, including the legend; retain existing certainty and status conditions.
- Fill rounded arrowheads directly, without a zero-width stroke.


## Label positioning refinement (1.0.39)

- Replaced fixed name/date/age offsets with lightweight geometric positioning per individual.
- Kept shared ideal positions relative to the marriage line, then clamped per box only when labels would collide with the box boundaries.
- Removed empty reserved lines inside date/age blocks so ages move up when a death date is absent.


## Connector curvature and missing values (1.0.40)

- Separate short and long connector curvature factors (0–2.5; default 1.0). Long links have a normalized horizontal span of at least 0.18, consistent with the existing long-link bending threshold. Both drawing and horizontal fitting use the same factor. Existing saved settings initialize the new factor from the previous arrow curvature.
- Missing-value dots use STROKE (#555555), retaining their white clearance, size and placement.


## Label margins and curvature reference (1.0.41)

- Use font-scaled clearance from marriage lines and box boundaries; preserve compact, aligned labels when space permits. When a block cannot fit, move only colliding lines and their successors away from the marriage line.
- Apply a 1.4 multiplier to both curvature controls before the shared routing/fitting calculation. Defaults remain 1.0 and saved numeric settings are retained (their curvature increases accordingly).
- No change to chronological geometry, date formatting or child symbols.


## Offspring and missing-value refinement (1.0.42)

- Reduced offspring strip height from 7.5% to 6% of the reference couple height, across all generations. Child height fractions, triangle sizes and adult chronological geometry are unchanged. Child hit regions and connector origins follow the shortened strip.
- Removed the white halo from missing-value dots in the tree and legend; dot color, size and spacing remain unchanged.


## Plot annotation and footer (1.0.43)

- Added persistent multiline annotation and corner selection, independent of the source-tree footer.
- The note is drawn by the shared renderer in the lower corner, fitting its text to available space without changing tree geometry.
- Centered the existing clickable GTK paper citation; exported figures include a centered credit.


## Annotation font size (1.0.44)

The annotation tab exposes a persistent, independently adjustable font size factor (0.5–2.0, default 1.0). Annotation text is rendered at the selected size, with explicit line breaks and automatic wrapping. No fit-to-corner font reduction or height limit is applied to annotations. Very long notes may overlap the tree or exceed the canvas; the user controls the text length and font size. Tree geometry and other labels are unchanged.


## Annotation layout (1.0.45)

- Configurable annotation block width (10–50% of plot, default 30%); independent of the root box width.
- Left-aligned text in both corners, with a reduced gap above the footer.
- Larger multiline Settings editor. Font size remains fixed at the selected factor.


## Annotation anchor (1.0.46)

- Replaced corner selection with independent top-left anchor coordinates (0–100% from the left and top, defaults 1.5% and 75%). Text grows downward at the chosen width and font size. No automatic repositioning or resizing. Old right-corner preferences migrate to the equivalent horizontal anchor. Tree and footer geometry are unchanged.


## Near-vertical arrows (1.0.48)

Based on 1.0.46, including its normal-weight labels. Descending nearly vertical links use outward, higher cubic Bézier handles with mirrored left/right geometry and a horizontal arrival. The rule blends into the original route between horizontal-to-vertical spans of 0.30 and 0.75 and between normalized horizontal spans of 0.075 and 0.12. Long links retain the original control points. Curvature and reverse-return clearance preferences remain effective. No new settings or iterative optimization are required.


## Near-vertical arrow refinement (1.0.49)

Reduce the outward control-handle offsets by 37.5% in the symmetric near-vertical branch. Retain the vertical control positions, blending thresholds, horizontal arrival tangent, and original geometry outside that branch.


## Near-vertical arrow arrival (1.0.50)

Increase outward offsets by 20% relative to 1.0.49 and lower the departure control from 28% to 36% of the vertical span. Raise the arrival control by at most 14% of the vertical span (and at most 45% of its horizontal offset) for a gently oblique arrival. Preserve the existing blending, mirroring, curvature preferences and all other branches.


## Marriage/divorce line emphasis (1.0.51)

- Increased the minimum stroke width of the lines marking marriage and divorce, both in the tree and in the legend, to improve legibility.
- Left the outline thickness of boxes and connectors unchanged.


## Title font default (1.0.52)

- Increased the default title font factor from 1.0 to 1.3. Existing saved preferences remain valid. The title fitting and all other font defaults are unchanged.


## Marriage and divorce strokes, compact name blocks (1.0.53)

- Use the same nominal and minimum stroke width for marriage/divorce date lines, rings, and divorce slash in the plot and legend. Other strokes are unchanged.
- Place names as a single block, retaining the original positions when possible. Compact line spacing only when needed; if even compact spacing cannot fit above the marriage level, move the complete name above the box. Font size and date/age positioning are unchanged.


## Name block fit refinement (1.0.54)

- Prefer keeping both name lines inside the person box: try the original placement, smaller margins, then two levels of compact leading before moving the entire block outside. Font size and all other geometry remain unchanged. The tightest fit uses an estimated Sans ink envelope, with no additional text measurement.


## Line width default restored (1.0.55)

- Restored the default line width factor from 0.7 to 1.0 after user validation in Gramps showed the overall drawing had become too light.
- Kept the enhanced minimum thickness for marriage and divorce lines.


## Shared database snapshot (1.0.56)

The adapter originally retained one in-memory snapshot for the active database. The scoped snapshot introduced in step 9 instead retains one active person and generation depth, shared across CFT controllers. Preprocessing treats these mappings as read-only. Person, family, event and place add/update/delete/rebuild signals invalidate the snapshot before scheduling a refresh. Record-triggered refreshes are coalesced on the GTK idle loop so several controllers can reuse the next snapshot. A different database, database closure or destruction of the last controller releases cached data. The name format configuration is checked on each access because the snapshot contains displayed names. No processed scenes or renderer geometry are cached in this release.

## Long-arrow curvature refinement (1.0.57)

- Reworked the shallow long-link bend in `bezier_controls()`.
- Replaced small hard caps with span-aware soft limits so the *Long arrow curvature* slider keeps having visible effect at higher settings.
- The change specifically targets long shallow links in the outer generations, while preserving the previous behavior of ordinary short connectors.

## Screen-only article citation (1.0.58)

- Restored the clickable citation below the on-screen canvas only; removed the article credit from PNG, JPEG and PDF exports.
- Title, source-tree name and generation date retain their existing independent visibility settings.

## Annotation canvas fitting (1.0.59)

- Wrap notes to the actual remaining canvas width, with a 1.5% safety margin.
- Adjust the drawing anchor only when necessary; keep saved preferences and font size unchanged.
- Move the note above the footer and mark exceptionally long notes with an ellipsis if they cannot fit at the selected size.
- Use the same rule for preview and all export formats, without modifying tree geometry.

## Native Gramps navigation history

- Removed the CFT Back button and its one-step history. Root navigation still selects the active person through Gramps; use native Gramps navigation to return to a previous person. The old CFT-specific restoration of the previous couple and sidebar zoom/pan is no longer provided.
- Kept viewport restoration after record edits, the independent window and the remaining controls. Earlier development notes describe historical behavior.

## Structured name labels (step 10)

All displayed generations now use Gramps' given-name and surname components rather than splitting a formatted display name. The adapter carries the full surname string for the title and the individual surname, prefix and connector fields for labels. Narrow boxes retain the first given-name word and last surname word; wider boxes retain the existing fit-aware two-line policy. Hyphenated structured surnames are kept together before abbreviation, significant prefixes may appear in wider boxes, and connectors are not used as standalone label words. Legacy free-text surnames still require word selection. Full names in the title and person details, the configurable abbreviation threshold and box geometry are unchanged.

Given-name labels also keep particles such as `van`, `von` and `de` together with the following significant word when they are recorded in the given-name field. A compound optional name is included only when the complete unit (or its abbreviation) fits. Otherwise it is omitted rather than leaving an isolated particle.

### Native paper sizes

The export dialog uses the Gramps report paper catalog (`gramps.gen.plug.report._paper.paper_sizes`), converting centimeters to millimeters and using localized paper names when available. The custom-size sentinel is excluded. Only native paper sizes are listed in Gramps; a minimal fallback is used for standalone renderer tests. Saved A6/A7 profiles are migrated to custom physical dimensions if those sizes are absent from the native catalog. DPI checks, screen (16:9) and custom export modes were unchanged at this step.

### Landscape exports and automatic file names

Paper exports always use landscape orientation; the old orientation setting is ignored. Custom width must exceed height; saved portrait custom dimensions are swapped on migration. Automatic file names append the paper identifier or width × height and units, updating when the profile changes while preserving manual names. File extensions follow the selected file type.

### Native PNG resolution metadata

PNG export uses the native GDK conversion of the Cairo image surface to a pixbuf, then GdkPixbuf PNG encoding with `x-dpi` and `y-dpi`. The manual PNG chunk writer is removed. Raster dimensions, rendering, resolution validation and atomic file replacement remain unchanged. JPEG still uses the PNG export as an intermediate; vector PDF is unaffected.

### Native generation date display

The figure footer formats the generation date using the Gramps date displayer and its configured date format, both in the canvas and in exports. Standalone rendering without Gramps retains ISO formatting. Genealogical year labels and estimation are unchanged.

### Native Gramps message dialogs

Export validation warnings and export/person-detail/person-edit errors use `WarningDialog` and `ErrorDialog` from `gramps.gui.dialog`. Existing translated messages and retry behavior are preserved. Warning details are escaped because the native warning dialog interprets secondary text as markup; error details remain plain text. No success dialog is added, and the custom export settings dialog is unchanged.

## Native Gramps gender colors

The Geometry & dates tab has one persistent `use_gramps_colors` checkbox, off by default. The former custom color preferences are ignored. The renderer uses the original CFT palette or reads `colors.male-alive`, `colors.female-alive` and `colors.unknown-alive` from the active Gramps color scheme. The same fills apply regardless of vital status, including the legend and exports. The white background and other styling remain unchanged. Global palette changes repaint open CFT canvases when native colors are enabled. Restore defaults returns to the paper palette.


## Post-beta 0.9.0 development (V007–V023)

- **V007:** permit one known biological parent in ancestor slots, preserving empty partner positions and connector anchors. Root couples must remain complete.
- **V008–V011:** fall back to the complete biological parental couple for a selected person without a complete union. Enlarge the selected child glyph and outline by 50%, place the name below the full child strip, and add a localized caption. Do not change the remaining family representation.
- **V012–V014:** unify physical raster export resolution (200–1200 DPI, default 300, subject to side limits); display pixel dimensions, megapixels and a large-image memory warning. Preserve vector PDF and custom dimensions. Suggest filenames from the database, short names, visible generation count and page format. Use the focus person alone in the title and filename when the root is parental.
- **V015–V016:** explain why no CFT can be constructed; attempted navigation from a displayed CFT warns and preserves the current scene and active person if the destination has no valid root.
- **V017–V018:** shorten undated lifespan boxes to two-thirds of their original height and reposition, rather than enlarge, them when necessary to meet the union level.
- **V019:** developer diagnostics disabled by default. Start Gramps with `CFT_PERFORMANCE=1` to enable timings and logging; add `CFT_PROFILE_SNAPSHOT=1` for snapshot profiling. The log path is `C:/temp/cft_performance.log` on Windows and the system temporary directory on other platforms. Do not enable these variables for normal use.
- **V020–V021:** request native decoration and maximize support for the independent window, without modifying native Gramps Undock. Save As is available only in the Gramplet. Actual macOS decoration behavior remains to be verified.
- **V022–V023:** review translated strings, remove obsolete messages and unused controller methods, update documentation, localize PNG allocation/encoding errors, and make custom PDF unit conversion consistent with the vector page-size convention (96 px/in) instead of the hidden raster DPI setting. The layout and preprocessing algorithms are unchanged in V023.

### Regression tests

From the plugin source directory, run `python -m unittest discover -s tests -v`. The tests use standard-library unittest and synthetic genealogical data. Cairo rendering tests require Pycairo (included with Gramps; skipped if unavailable). No private genealogy or extra runtime dependency is needed. Tests are intended for the source repository and need not be included in installation packages.

Before publishing, manually test GTK/Gramps: switch databases, select a complete union and a parental fallback, navigate to an invalid root and verify the current scene remains intact, change shared settings, open and maximize the independent window, review local Help in both languages, and export PNG/JPEG/PDF in paper, screen and custom modes. Verify the PDF custom unit conversion and filenames. Check macOS window behavior with a macOS user. The headless tests do not establish native GTK integration or platform compatibility.

### V026

- For exactly two ancestor generations (three visible levels), balance the gaps by shifting the middle generation downward by at most one quarter of a generation box height when the actual lower gap is larger. The root and upper generation remain fixed; other depths and the lifespan scale are unchanged.
- Local Help now renders bundled screenshots in both languages, limits their width to 780 pixels without upscaling, and defaults to a resizable 900 × 750 window. Missing images fall back to their alternative text.

### V027

- Replace the V026 three-level gap redistribution with compact spacing. Use the actual visible person-box envelopes and conservative child-strip bounds. Reduce each positive free gap to at most 25% of the reference box height; do not reduce smaller gaps or worsen existing overlaps. Centre the compacted tree within the original vertical extent by shifting all slots upward by half the total reduction. Shift the auxiliary generation with the upper visible generation. The original spacing remains for incomplete levels and all other depths. Horizontal coordinates, box dimensions, temporal scale, and Help are unchanged. The quarter-height target is an aesthetic heuristic; validate it visually in Gramps.

### V028 — Font family

- Add a persistent family-only selector in Display, with Gramps default (empty stored family) and installed PangoCairo families. Restore defaults resets the family. Existing settings remain valid; no migration is required.
- Resolve the GTK interface font setting to an installed family, including generic aliases where Pango can identify a concrete family. If unavailable, use an explicit cross-platform fallback order, with Sans last. Missing custom families retain their saved name and fall back at rendering time.
- Resolve once per plot paint; use the same family for width measurement and drawing, the title, legend, annotations and exports. Existing size factors, geometry and preprocessing are unchanged. Standalone Cairo uses its own font backend.
- Update both Help texts and all seven translation catalogs. The Display screenshot predates the new selector and needs a fresh capture from Gramps.
- Validate the selector and actual default on Windows, Linux and macOS, especially the reported legacy Helvetica installation. Native GTK/Pango is not available in the headless test environment.


### V029 — Native font chooser and ancestry indicators

- Replace the long font dropdown with a Gramps-default checkbox and a native GTK family-only font chooser. Preserve the existing stored family and size factors.
- Draw a small black upward triangle above each individual in the uppermost displayed generation with a known biological parent. Use existing snapshot parent IDs; include the marker in the upper fitting extent. The legend and Help explain the marker.
- No changes to database reads, preprocessing, or generation spacing.


### V030 — Compact font-family picker and subtler ancestry marker

- Replaced the native GTK font chooser dialog with a compact searchable list of installed font families shown in the normal interface font. This avoids oversized decorative previews and keeps the setting focused on family selection only. The stored preference and renderer behavior are unchanged.
- Reduced the size of the top-generation ancestry indicator and changed it from black to dark grey, including the legend example and fitting extent.


### V032 — Ancestry marker refinement and font picker translations

- Reduced the ancestry marker height by about 19%, from .008 to .0065 of the normalized plot height, with a matching reduction for narrow boxes. Changed the fill to medium grey (#808080). The fitting extent includes the full marker and its gap. The legend uses the same drawing function.
- Added the three missing font picker strings (_Cancel, Select, Search) to the translation template and all seven PO/MO catalogs. Corrected the Portuguese Help description of the ancestry marker. Screenshots remain pending.

### V033 — Toolbar order and Display screenshot

- Order the main toolbar buttons as Settings, Save As, Legend, Help.
- Replace the Display screenshot. The main window screenshot and legend still need updating.

### V034 — Help update

- Updated the main Gramplet and Display screenshots and clarified font selection and the top-generation ancestry indicator in the English and Portuguese Help. No functional code changes.

### V035 — Help window size

- Increase the default Help window size from 900 × 750 to 1100 × 850. The Help content, screenshot scaling and other dialogs are unchanged.

### V036 — What's new

- Update the user-facing release notes for beta 0.9.1. No functional code changes.

### V037 — Legend refinement

- Double the ancestry marker size in the legend only, and reduce the child glyph dimensions by 15%. Remove the redundant dotted-endpoint note. Place the previous and subsequent marriage ticks symmetrically and closer to the current marriage line, with aligned callouts. Main CFT rendering is unchanged.

### V038 — Legend proportions and child alignment

- Widen the legend ancestry triangle to equilateral proportions in canvas coordinates, preserving its height and colour. Centre the child strip under the couple with the same contiguous pitch as in the CFT. The main tree rendering is unchanged.

### V039 — Release notes and Help screenshot

- Review the user-facing release notes against the post-0.9.0 development history. Replace the shared legend screenshot with the latest Gramps capture. No functional code changes.

### V040 — Database change refresh

- Request a deferred refresh at the end of `db_changed()` after resetting database-scoped state, closing independent windows and connecting record signals. Reuse the existing idle scheduling and coalescing mechanism. The refresh no longer depends solely on an active-person change. Headless checks cover the refresh request and idle scheduling; validate actual tree switching in Gramps.

### V041 — Optional Markdown Help viewer

- Keep the existing Help button and the canonical `Help.md` document. Use MarkdownUtils to resolve the optional Markdown Dash opener, with the registered GitHub URL as a browser fallback. Rename the Portuguese document to `Help_pt_PT.md` to match MarkdownBased localization. Remove the superseded local GTK Markdown parser. No changes to tree rendering or export.

### V042 — Help presentation

- Simplify the navigation of both Help documents, add a visible user-guide heading and a direct link to the published GitHub Help, and hide the local reader status footer. Add a modest content-area border using the returned GTK dialog. Keep MarkdownBased optional and unmodified. The reader controls image scaling (maximum 560 px in the supplied build). Local language resolution remains controlled by MarkdownBased. No changes to tree rendering or export.

### V043 — Help language links

- Restore the `Help-pt_PT.md` filename to avoid Markdown Dash interpreting explicit navigation as a locale lookup. Select the initial Help document using the Gramps language preferences. Link the Portuguese guide to its corresponding GitHub document. No changes to MarkdownBased or tree rendering.

### V044 — Translation catalog synchronization

- Verify all 183 active gettext messages in the seven existing interface catalogs. Synchronize source references and version metadata, remove the retired dotted-endpoint message, and rebuild and validate all seven binary catalogs. Existing translations, Help documents and functional code are unchanged.

### V045 — Release notes

- Consolidate the user-facing release notes for beta 0.9.1 against the post-0.9.0 development history. Note pending macOS confirmation. No functional code changes.

### V046 — Export dialog width and zero return clearance

- Increase the export filename entry from 44 to 54 characters to widen the Save As options dialog without changing its height explicitly.
- Allow an arrow return clearance factor of 0 in the interface and preference validation. Keep the default (1.0), maximum (2.5) and step (0.1). When both the applicable arrow curvature and return clearance are zero, bypass the automatic arrival correction so the connector is straight, even if it overlaps a box. Positive clearance retains the previous geometry.

### V047 — Compact generation time scale selector

- Arrange the Auto and manual 100–250 year choices in a four-column GTK combo box popup instead of a tall single-column menu. Preserve all options, saved off-step values, defaults and preference handling. Windows visual validation is still required.


### V048 — Scoped event caching and bounded title fitting

- Memoize raw event reads and event existence checks within each scoped snapshot, including calls by the native Gramps vital-event helpers. Do not retain raw event records across snapshots; preserve missing-record and exception behavior. Diagnostics count actual database calls and cache hits separately.
- Bound preview title font fitting to 128 attempts and stop at a nominal minimum size of 0.01 (or the initial size if already smaller). Use the existing width-constrained text rendering only if the complete title cannot fit. Normal title fitting is unchanged.
- Retain the current layout and redraw architecture: the measured duplicate layout check is small relative to database access. No change to release version (0.9.1), preferences or translations. This is a local development build; native Gramps/GTK validation remains pending.

### V049 — Reuse deeper snapshots and cache person existence checks

- Retain the deepest normalized snapshot for the current database, active person and name format. For shallower requests, project the people and family mappings using their first required traversal depth (including the existing extra connector generation). Keep the original root choices and recompute the scenes at the requested depth; do not feed extra people into preprocessing. Diagnostic warnings are filtered by owner depth; their order may differ from a fresh read. Requests deeper than the retained scope still read a new snapshot. The existing database-change, record-change and name-format invalidation rules are unchanged. Raw Gramps records are not retained across snapshots.
- Memoize `has_person_handle()` within each snapshot, including false results, without caching exceptions. Diagnostics expose actual database calls and reader lookups/cache hits; the controller's initial active-person check is outside the scoped cache.
- No changes to layout, drawing, interface, translations or release version (0.9.1).
- Headless regression checks: both synthetic six-marriage GEDCOM datasets (1,562 and 9,409 individuals) using a simulated Gramps database interface; fresh V048 and projected V049 snapshots and preprocessing results agree at all tested depths. Also check partial biological links, stale references, repeated unions, parental fallback, cache invalidation, negative lookups and exceptions. Native Gramps/GTK validation remains pending.

### V050 — Coalesce rebuilds and trace freezes

- Wait for a 120 ms pause in person, generation and record changes before preparing the final selection. Gramps still controls updates of inactive panels. Release pending work and scene references on database close.
- With CFT_PERFORMANCE=1, append rebuild, snapshot, preprocessing, layout and paint boundaries immediately to the performance log. Include the instance, database identity, revision and last request source. Detailed tracing adds synchronous file I/O and is intended for diagnosis.

### V051 — Construct only the selected root union

- Discover eligible root choices and their chronological order from family records and partner names. Build the selected union only, deferring the other unions' ancestor traversal and preprocessing until selected. Preserve the existing root eligibility, parental fallback, marriage ordering, biological relationships and visible generation count.
- Cache constructed scenes within the current controller refresh and retain the deepest normalized snapshot for each visited union of the active person. Reuse shallower projections per union; clear scene state when refresh is requested, and invalidate normalized snapshots on the existing database/record changes or a different active person/name format. Raw records are not retained. Visiting every union may retain duplicate shared ancestry across union snapshots; this is a trade-off for avoiding upfront reads and retaining fast navigation.
- Preserve V050 debounce and phase tracing. Add root-discovery phase; on-demand rebuilds are traced with source=marriage. Do not count on-demand construction time as preview scheduling delay. No change to rendering, preferences, translations or public release version (0.9.1).
- Headless regression checks using both synthetic GEDCOMs with simulated Gramps record APIs: 48 scene computations matched V050 (six unions, four depths, two datasets). At six visible ancestor generations, normalized people decreased from 1,562 to 442 in the first union snapshot in both datasets. Verified cached return navigation, selection preservation across depth changes, shallower projection, deeper read, name format and database invalidation, parental fallback, repeated unions, partial biological links and deferred refresh/reset with mocked widgets. Native Gramps/GTK and real-world database validation still required.

### V052 — Root couple's union list and bottom-origin annotation Y

- Discover complete unions of both partners in the displayed root couple, deduplicated by family handle and sorted by marriage date with stable family-ID/handle tie-breaks. Initial selection remains the active person's first eligible chronological union (or their biological parental couple). Retain the current family when either displayed partner becomes the active person, and when refreshing the same active person. Selecting a different union updates the list to that new couple's unions without changing the Gramps active person. No recursive discovery of unions of all other partners.
- Allow an explicit complete family selected from the current menu to be used as the snapshot root even if it does not contain the active person. Preserve the existing parental focus for the original parental family; do not carry the focus to unrelated unions. Keep lazy scene construction and per-union snapshots from V051. Cache the lightweight menu per visited scene; clear it with scene refresh, database reset and disposal.
- Define the annotation's preferred top-left anchor Y as a percentage measured from the bottom. Set the equivalent default to 25% (formerly 75% from the top). Migrate persisted visual schema 3 and earlier with Y = 100 - old Y, clamped to the supported range, exactly once. Automatic fit, X coordinate and note contents are unchanged.
- Update the Y label in all seven PO/MO languages and template, and explain the new menu and coordinate direction in English and Portuguese help. The annotation screenshot still shows the old label; replace it after native UI validation. No public version bump (0.9.1 beta).
- Headless regression checks: 72 scene comparisons against V050 across three distinct synthetic datasets (six unions, four depths), mocked controller navigation and cache reuse, additional unions on both sides, stable ordering for tied dates, duplicate family references, missing partners, selecting another partner's union, retained selection on depth changes and switching the active person between the displayed partners, deletion of a selected family, and database/refresh lifecycle. Verify schema migration idempotence and identical annotation layout before/after migration at five positions and two text lengths. Native Gramps/GTK testing remains pending.


### V053 — Local label placement using measured text

- Prepare each rendered name/date/age line once using the existing Pango layout (or Cairo toy-font extents for standalone rendering). Use its actual ink bounds for placement and draw that same prepared layout. Keep the configured font sizes, horizontal alignment, ellipsizing, and name selection. Prepared layouts exist only during the current paint; no persistent device-dependent font/layout cache.
- Prefer the original label pitch and a position inside the person's box; compact the spacing using measured glyph heights only when needed. Keep name lines together. Respect the marriage and divorce lines/rings, birth/death box boundaries, and the ancestry marker above the box. If the date/age block does not fit, place the lines in order, skipping intersecting local obstacles. Reserve the actual horizontal envelope and full vertical strip of the couple's child glyphs (including possible triangles and enlarged focus glyph). This fixes the reported age/child-strip overlap without a global collision search. Labels may still collide with unrelated couples or connectors, or be clipped in extremely cramped layouts; no global layout changes.
- Off-screen regression with native Cairo and Pango through a thin CFFI binding: reproduced the Margaret age/child overlap using a synthetic couple with the dates from the screenshot and verified the corrected placement; 350 randomized local geometry checks for child strips and marriage/divorce lines passed. Seven alternating render timings per version at 1600 × 989 on the six-generation, six-marriage synthetic GEDCOM (one selected union): median 82.73 ms (V052) versus 89.51 ms (V053), with 1,026 Pango layouts and 1,018 draws in both versions. Three-generation medians 14.02 and 14.52 ms. Cairo toy-font fallback also rendered successfully. Measurements are specific to this environment and not a native Gramps/GTK benchmark.
- No database, snapshot, UI, preference, translation or public version changes (0.9.1 beta). Native Gramps visual validation remains necessary, particularly on the real reported example, different fonts and zoom levels.

### V054–V055 — Cooperative reading and progress indication

- The V055 source uses generators to divide ancestor discovery and person normalization into steps. The controller advances these through GLib idle callbacks, with a target time budget of 12 ms per callback (not a hard limit on the duration of a single step). Database access remains on the GTK main thread. Preprocessing and painting are still synchronous.
- Display an indeterminate progress bar during discovery and a fractional progress bar during person normalization, in the Gramplet and detached windows. Cancel pending jobs on preview invalidation or disposal; do not retain partially read snapshots. Preserve lazy per-union scene construction, snapshot projection and the existing 120 ms refresh debounce.
- Preserve phase diagnostics, recording cancellation as a separate outcome. Phase elapsed times can now include time spent yielding to the main loop, so they are not directly comparable to earlier synchronous timings.
- These notes describe the verified changes from V053 to V055. An intermediate V054 archive was not available, so individual changes cannot be assigned reliably to V054 or V055. Native interactive performance and cancellation still need validation.

### V056 — Consistent union stroke widths

- Based on V055; preserve its controller and phased, cancellable reading unchanged. Remove the absolute 0.82 minimum stroke width from marriage and divorce lines, ring outlines and divorce diagonal strokes. These now use the same canvas, user line-factor and generation scaling as couple box outlines, retaining the nominal 0.90 to 0.85 weight ratio. Apply the same rule to the legend and use the actual stroke width in local label clearance. The change also affects smaller canvases or low line-factor settings where the old minimum applied with fewer generations. No public version or translation changes.
- Off-screen Cairo checks verify the width ratio across all six generation settings, different canvas sizes, line factors and zoom transforms, including dashed lines and rings. Native Gramps visual validation remains necessary.


### V057 — Couple-aware label placement

- Prefer corresponding birth, death and age rows at the same ordinate for both partners, with a bounded adjustment of at most one nominal row pitch per alignment decision. Align equal-length name blocks when the existing positions permit it. Retain the original preferred positions and font sizes; permit metadata to straddle the lower box boundary between lines. Keep the existing individual fallback when alignment would cause an obstacle intersection or a larger displacement.
- Test each metadata line separately using its already-prepared text ink bounds. Project local ring obstacles using the actual circle chord at the text's horizontal interval, and reserve individual child glyph envelopes according to their drawn height and status. When a ring interferes, a small shared outward displacement of both date anchors may avoid it. When a child would force the age far down, try up to two alternative horizontal anchors within the person's width. Keep date alignment within each person.
- No additional text layouts, global collision search, database access, geometry cache or persistent font objects. Work remains local to each couple, with a fixed number of label rows and linear inspection of its child glyphs. The algorithm is heuristic: alignment is preferred, not guaranteed, and neighbouring couples and connector crossings remain outside its scope.
- Off-screen checks using native Cairo/Pango through a CFFI adapter: 270 screenshot-inspired couple renders across five depths, three font sizes and two canvas widths, plus 240 randomized couples, passed 2,907 metadata clearance checks and name clearance checks. A separate geometric test exercises the horizontal age fallback. These are synthetic reconstructions, not the original Gramps database. In a dense synthetic tree with mixed lifespan and union patterns, medians of 15 alternating paints at 1600 × 989 (two warm-up pairs excluded) were 28.06 versus 26.17 ms for three ancestor generations and 160.94 versus 163.82 ms for six, with identical Pango layout counts (137 and 1,093 respectively). Timings are environment-specific and do not establish a general speedup. Native visual and interactive verification remains necessary.
- Based on V056 with updated documentation. Preserve its phased reading, progress bar, caches and stroke widths. No public version or translation changes (0.9.1 beta).


### V058 — Final age alignment refinement

- Preserve V057 name, birth and death placement. When both death dates already align, allow up to 1.25 nominal row pitches of downward adjustment for aligning the ages, rather than one pitch. Retain all local obstacle checks and existing fallback. No new layout, font measurement or geometry traversal.
- Off-screen native Cairo/Pango tests with a synthetic Louis–Alice example reproduced and corrected the nine previously misaligned configurations among 36 tested. Across 360 comparisons with V057, only age positions changed; layout counts were identical. Repeat 540 synthetic couple geometry tests (3,087 metadata clearance checks) and the horizontal age fallback test successfully. Native Gramps visual verification remains pending; no new performance benchmark or public release version change.


### V060 — Increase date label left margin

- Based on V058, discarding the V059 experiment. After the existing couple label placement, move birth and death labels right by 3% of the total couple width (6% of one person's box width). Preserve every vertical position, the dates' common left anchor, and the positions of names and ages. Reduce the shift if needed to fit the available box width; keep the V058 position if the shifted dates would intersect local obstacles. Reuse prepared text bounds; no additional text layouts or position search. No change to public release version (0.9.1 beta).


### Beta 0.9.2 release preparation (2026-12-07)

- Release based on V060. Update the registration, README, release notes and translation version metadata. Replace the annotation settings and main CFT screenshots with current Gramps captures. No functional code or translated interface text changes. Retain the historical build notes above.


### V061 — Experimental upper return for descending long arrows

- Based on the supplied 0.9.2 beta archive. For reverse-side connectors with horizontal span at least 0.18, positive curvature and source above the destination, place the final vertical handle above rather than below the marriage level. Keep the first handle at or above that level, ensuring the curve does not enter the region below the destination marriage line. Preserve endpoints, horizontal handles, clearance scaling, the single cubic, all other connector classes and the straight-line case with both controls zero.
- This is a geometric heuristic, not label collision detection. Name and unrelated-box overlaps remain possible. No public version, preferences or translation changes.
- Headless regression: 6,048 synthetic route/curvature/clearance combinations, with 800 affected routes staying at or above the destination marriage line and 5,248 other routes matching the original controls exactly. Cairo arrow rendering smoke test and Python compilation passed. Actual Gramps data and interactive settings were not tested. Missing arrowheads and the reported settings update inconsistency are separate pending issues.


### 0.9.2_dev02 (experimental)

- Based on dev01; preserve arrow geometry. Restore defaults leaves the interaction hints checkbox unchanged, including edits made before pressing Restore defaults.
- Map Gramps OTHER independently of UNKNOWN; use sea green (#9fdac8) in the CFT palette and colors.other-alive in the Gramps palette, including child glyphs, spouse boxes, rings and the legend. Fallback to the CFT color when the native setting is unavailable.
- Prefer the primary Call Name (including compound names) in chart names, root title and suggested export filename; keep full Gramps display names in the underlying records and person details. Preserve existing behavior without Call Name. Update seven translations and help text; static help screenshots are unchanged.


### 0.9.2_dev03 (experimental)

- Lighten the default CFT Other fill to #c5e9de (opaque, preserving the existing compositing). Rename the legend label Unknown sex to Unknown, including all seven translations. Preserve the Gramps palette and arrow geometry.


### 0.9.2_dev05 (experimental)

- Based on dev03, discarding dev04. Classify long links by horizontal span strictly greater than four individual destination box widths (two full couple widths). Use the same class in fitting, drawing and upper-return selection. Keep the existing internal Bézier blending heuristics.
- Split the return-handle clearance into independent horizontal and vertical factors, both 0–2.5, default 1.0. Preserve the existing horizontal preference key and default new vertical preference to 1.0. Apply scaling after local blending so each component responds independently. A straight link is obtained when curvature and both clearances are zero.
- Update the settings UI, seven catalogs, and help text. Static screenshots remain unchanged.
- This is not a label collision avoidance algorithm. The reported missing arrowheads and inconsistent update behavior remain separate issues.

### 0.9.2_dev06 (experimental)

- Use soft yellow (#f8edc2) for Other and restore white (#ffffff) for Unknown in the CFT palette. Preserve native Gramps color mappings, arrow geometry and settings. Update help text; static screenshots remain unchanged.


### 0.9.2_dev07 (experimental)

- Classify each tree edge once using the existing four individual destination box widths threshold; pass the class through routing, curvature, return geometry, fitting and drawing. The long curvature blend now uses destination box widths and applies only to long edges.
- Scale local offsets for short links by destination size rather than a fixed canvas distance; short curvature zero gives a straight link. Both return clearance controls now affect only long reverse-side links. Preserve the upper-return rule for descending long reverse-side links and the existing preference keys and defaults.
- Update help and tooltips in seven catalogs. No changes to genealogical data, color palette or arrowhead rendering. Visual validation in Gramps remains pending.


### 0.9.2_dev08 (experimental)

- Set both long return clearance defaults to 1.5; retain explicitly saved settings. Lighten Other to #fcf3d6 in the CFT palette only.
- Blend a more compact cubic into short reverse-side links with significant lateral travel, using destination-scaled handles and a smooth transition from the existing near-vertical shape. Keep ordinary short links, classification and long-link geometry unchanged at equal settings.
- Update help default values; static screenshots are unchanged. Visual validation in Gramps remains pending.


### 0.9.2_dev09 (experimental)

- Refactor connector geometry into four explicit classes: long, same displayed generation, normal direct arrival and normal reverse-side arrival. Long retains precedence at the existing threshold of four individual destination box widths. Classify using canonical visible generation slots, not the original duplicated slots. Use the same class in fitting, preview and export.
- Preserve the dev08 long route and cubic geometry. Replace the former layered short-link heuristics with three local cubic constructions, scaled by the destination couple width and endpoint separation. All share the short curvature setting; zero produces a straight line. No new UI controls or changes to genealogical data, colors or arrowhead rendering.
- Rebase both long return clearance factors: 1.0 now means the former 1.5. Defaults are 1.0; stored factors migrate once through visual schema 5 by division by 1.5 to preserve prior geometry. The upper limit remains 2.5 in the new scale. Update both help files; translated UI strings and static screenshots remain unchanged.
- Headless validation: 9,216 long-link regression comparisons against dev08 with equivalent factors, 1,856 local geometry and parameter-isolation cases, Cairo drawing smoke test and Python compilation. These are synthetic cases, not visual validation on the reported Gramps dataset. The missing arrowheads and settings-update issue remain separate pending tasks.


### 0.9.2_dev11 (experimental)

- Normal connectors: replace local box-based handle heuristics with a shared chord-relative cubic. Nominal handle projections at 1/2 and 2/3 of the chord; perpendicular offsets 12% and 26% of chord length, respectively, scaled by short curvature. Select the same side of the chord, and prioritize the correct arrival side for reverse entries at reference curvature and above.
- Preserve same-level and long-link constructions, classification, colors, settings and exports. Headless checks do not establish visual quality in Gramps.


### 0.9.2_dev13 (experimental)

- Based on dev12. Soften only short same-level routes after the existing same-side correction: reduce the perpendicular distance to the endpoint chord by 10% for the departure handle and 20% for the arrival handle. Preserve horizontal handles except for steep chords, where the normal displacement is limited to preserve an existing outward arrival arm. Preserve zero curvature, normal and long routes, classification, settings, and palette.
- Synthetic regression: 6,000 route cases; unchanged controls for all other classes, preserved same-side geometry and existing outward arrival arms for adjusted links. Visual validation in Gramps remains pending.


### 0.9.2_dev16 (experimental)

- Classify displayed binary-template edges as normal regardless of horizontal span. For zero-based displayed slots, the left and right parental sources of target k are 2*k+1 and 2*k+2. Only displaced edges use the four individual box widths threshold and same-generation test. No changes to the Bézier constructions, settings, or arrowheads. Update both help files and seven translated long-curvature tooltips.

### 0.9.2_dev17 (experimental)

- Direct normal connectors bend below their endpoint chord even when the target is above the source. Keep both handles on the same side, with the established 1/3 and 2/3 projections and 12%/26% offsets. For steep rising direct connectors, cap both offsets together when necessary to preserve the outward arrival handle. Exactly vertical and return connectors retain the existing outward bend. No root-specific exception.
- Headless validation: 924 normal connector cases, including zero curvature and mirrored geometries; 150 cases changed, all other top-level functions unchanged. Visual validation in Gramps remains pending.


### 0.9.2_dev19 (experimental)

- Add a signed manual vertical offset for direct long connectors only. Move P1 vertically by the offset times the destination generation box height, after automatic label routing. Keep P2 and endpoints unchanged. Default 0.0, range -1.0 to 1.0. Manual adjustments can introduce text overlaps. Preserve legend zoom and all other geometry.


### 0.9.2_dev20 (experimental)

- Replace dev19 P1 offset with independent X and Y offsets of P2 for direct long connectors. X is mirrored and measured in destination couple widths, Y in generation box heights. Both default to zero; discard the experimental dev19 preference rather than reinterpret it. Apply after label routing. Limit the X handle to the correct arrival side and avoid extending beyond the source unless the original handle did so. The manual offsets may change the arrival angle and introduce text overlaps. Preserve all other geometry and legend zoom.

### 0.9.3 beta release preparation

- Complete the code and comment review, including preference validation, the degenerate arrowhead case and reuse of base connector control points. Preserve the established connector classification and geometry.
- Finalize both illustrated Help guides, all seven interface translations, both READMEs and the release history.
- Set registration to 0.9.3 (BETA). Preserve the existing MANIFEST.beta and packaging configuration. Final Gramps integration and Addon Manager installation checks remain part of the deployment process.


### 0.9.3_dev01 (experimental)

- Compact the main controls into one row (ancestor generations, Open, Settings, Save, Legend, Help), with full labels available as tooltips for abbreviated controls. Keep the marriage selector on a separate full-width second row.
- Hide both rows automatically when the panel is in the native Gramps detached window, restoring them on redock. Leave the preview zoom controls, status, progress bar and citation footer available. The CFT Open window functionality is unchanged.
- Update compact interface strings in all seven translation catalogs. Keep the numeric registration at 0.9.3 (BETA) for local testing. No changes to scene construction, rendering or export. Interactive Gramps validation remains pending.

### 0.9.3_dev02 (experimental)

- Restore the original full control labels and their existing translations. Keep the generation selector at its natural width and let the five action buttons expand across the remaining width. Retain the full-width marriage selector on the second row.
- Preserve dev01 Dock/Undock visibility handling, all button actions and the renderer. Interactive validation in Gramps remains pending.


### 0.9.3_dev04 (experimental)

- Preserve the dev03 single-row layout. Replace only the Save and Help theme icons with a floppy disk and circled question mark drawn in the GTK theme foreground colour, so their meaning is consistent across platforms. Preserve tooltips, accessibility names and button actions. Interactive validation in Gramps remains pending.

### 0.9.3_dev05 (experimental)

- In native Gramps Undock windows, integrate the clickable citation with the host's Help and Close action row. Replace the zoom toolbar there with one Fit to window pictogram, using an existing GTK header bar if available and otherwise the action row. Preserve native window decorations, scroll zoom, drag pan and the original docked, Open window and Legend controls. Restore the original preview controls on redock or when host integration is unavailable. No new translatable strings. Interactive Gramps validation remains pending.


### 0.9.3_dev07 (experimental)

- Preserve the displayed complete family during double-click and Set as CFT root navigation. Hit regions retain the family handle; child symbols retain person-only navigation. The current root retains its exact handle, while merged repeated unions of the same pair use the existing chronological selection rule. Partial pairs retain the existing eligibility rules. No geometry, preprocessing, ordering, registration or packaging changes. Interactive Gramps validation remains pending.


### 0.9.3_dev08 (experimental)

- Add independent X and Y offsets for long return arrows, applied to P2 after return clearances and included in horizontal fitting. Preserve direct offset behavior and all connector classification; zero offsets preserve dev07 geometry. Update both Help texts, release notes and seven translation catalogs. Interactive validation and refreshed Geometry & dates screenshots remain pending.


### 1.0.0 Stable — release source archive (2026-12-15)

- Based on dev08, with the family-context navigation and independent long-return offsets validated by the author in Gramps. Refresh the Geometry & dates screenshot, using the new English capture in both Help guides, and clarify four code comments/docstrings. No executable changes outside registration metadata. Update the version/status and documentation; retain MANIFEST.beta as supplied. Distribution packaging and final Addon Manager checks remain to be performed.


### 1.0.0 RC01 (2026-12-16)

- Ported family-order logic from 1.0.05 (future 1.1) only: root menu merges both stored family sequences, with active-partner priority on conflicts; edge ticks count previous/subsequent family records rather than marriage events.
- The adapter now passes a pair-specific ordered sequence of biological child IDs per family (families[].child_order_by_parents). The dependency-free preprocessor also accepts families[].child_order for an explicit family sequence supplied by other adapters, and preserves chronological fallback for children not covered by an explicit order.
- Preserve existing child membership, deduplication, and complete-root eligibility. Repeated family records for one pair are still merged: their compatible child sequences are merged consistently in the recorded family order, prioritizing the first parent's list if conflicting, independently of the displayed row. This ensures repeated couple slots carry the same child IDs in the same order and avoids incorrect connector origins.
- The existing chronological representative for repeated family records is retained for navigation and edge ticks, not used to sort the family menu or children. Marriage and divorce dates remain available to the temporal geometry.
- No single-root mode or related changes from the 1.1 development line. Family tick UI/legend strings and their seven translations were ported. Help text and both legend illustrations updated using the standalone Cairo renderer. Display Settings screenshots require regeneration in Gramps.
- Automated checks passed for missing dates, reversed date order, merged and partial families, family ticks, legacy fallback, root eligibility, adapter order, and standalone Cairo drawing/hit regions. Candidate for local testing, not yet validated interactively in Gramps.


### 1.0.0 RC02 (2026-12-16)

- RC01 family/child ordering unchanged. Clarify family ordering in Help.
- Default name_length is now 25 (previously 7), with the original 4–30 range and algorithms. Saved user values remain unchanged; Restore defaults loads 25.
- Box width factor 1.0–3.0 is stored in visual preferences, default 1.0. The layout clamps its effective common expansion to the tightest visible binary slot. The reference box_width stays unchanged for font size, child width and ring radius; width_at applies the effective factor for adult boxes, hit regions and connector destinations. No vertical scale or default geometry change.
- Current registration remains 1.0.0 (BETA). Settings screenshots remain pending regeneration in Gramps.
- Standalone validation passed for all six supported ancestor generation counts: identical RC01 pixels and hit geometry with original settings, correct width caps, destination arrow positions, and raster/vector exports. Interactive Gramps validation is still required.


### 1.0.0 RC03 (2026-12-16)

- Adjust relative generation width multipliers to 1.50, 1.35, 1.20 and 1.00 for generations 0, 1, 2 and later respectively.
- Use the same multipliers for box widths and the maximum effective common width factor.
- All RC02 name settings, source order, vertical geometry, reference glyph/font sizes, and UI controls are unchanged. The registration remains 1.0.0 (BETA), pending Gramps validation.
- Standalone checks passed across all six ancestor-generation counts, with width factors 1, 1.5, 2 and 3. Verified box width bounds, unchanged reference sizes and vertical positions, Cairo rendering/hit regions, and arrow destination edges.


### 1.0.0 RC04 (2026-12-16)

- Replace the common box width factor cap with an adaptive, per-generation limit in width_at(). Preserve each generation's slot clearance; the requested factor remains stored and the original width at factor 1.0 is unchanged.
- Generation multipliers, vertical geometry, reference label/child-symbol sizes, source ordering and name abbreviation are unchanged.
- Update the existing width-control tooltip and both Help languages to describe the adaptive behavior. Registration remains 1.0.0 (BETA), pending Gramps validation.
- Standalone checks passed across all six ancestor-generation counts, with width factors 1, 1.5, 2 and 3. RC03 and RC04 render identically at factor 1.0; independently capped widths, non-worsening cross-generation horizontal clearance, Cairo hit regions and arrow destinations verified.
- Where vertical box envelopes of different visible generations intersect, reduce the added width proportionally to preserve horizontal separation where the baseline permits it. The original geometry is never reduced or otherwise changed. Canonical duplicate couples are considered only once.


### 1.0.0 RC05 (2026-12-16)

- Settings dialog layout only: move the Gramps colors control to Display, arrange Geometry & dates with general parameters (including lifespan scale) on the left and arrow parameters on the right. Wrap longer geometry labels to avoid excessive dialog width.
- Preserve all controls, keys, values, tips, persistence and Restore defaults behavior. The annotation editor's sizing is unchanged for the initial compact-layout test.
- No changes to preprocessing, renderer, or translations. Refresh Settings screenshots after visual validation. Registration remains 1.0.0 (BETA).
- Mocked GTK settings checks passed: all control values round-trip, both columns have unique grid cells, colors appear in Display, Cancel does not save, and Restore defaults preserves interaction hints. Actual GTK window sizing requires testing in Gramps.


### 1.0.0 RC06 (2026-12-16)

- Set annotation editor minimum content height to 150 px and disable vertical expansion (top-aligned); scrolling and saved content unchanged.
- Clarify the triangle legend label as "Further ancestry recorded", with translations in all seven languages. The triangle's behavior is unchanged.
- Settings and legend screenshots to be updated after the user's visual capture. No change to layout or preprocessing of the CFT itself. Registration remains 1.0.0 (BETA).


### 1.0.0 RC07 (2026-12-16)

- Restore the annotation editor's original vertical expansion and alignment. The only sizing change relative to RC05 is the minimum content height (220 to 150 px). The actual minimum dialog size still depends on the minimum requisition of the other notebook pages.
- Preserve the updated legend and translations from RC06. No rendering, data or other settings changes.


### 1.0.0 RC08 (2026-12-16)

- Remove Geometry & dates label wrapping, which caused GTK to overestimate the dialog minimum height. Preserve the two-column layout.
- Compact numeric inputs on Display and Annotation; place Display checkboxes in two columns. Preserve annotation editor expansion and 150 px minimum content height. No additional scrolling containers.
- Real GTK 3 tests of the English dialog with Sans 11: minimum height decreased from 697 to 499 px; the annotation editor measured 179 px initially, 380 px after expansion and 179 px after shrinking the dialog. Inspected all three pages. Windows/Gramps visual validation remains pending.
- Settings persistence, Cancel and Restore defaults checks passed. No changes to the rendering engine, preprocessing, data adapter, default values or translation strings.


### 1.0.0 RC09 (2026-12-16)

- Restore the Display tab layout from RC07 (original full-width numeric controls, font selector and single-column checkboxes). Preserve the RC08 Geometry & dates and Annotation layouts.
- No other functional changes.


### 1.0.0 RC10 (2026-12-16)

- Replace main Gramplet, Display, Geometry & dates and Annotation illustrations with the user-supplied Gramps captures. Use the same English captures for both Help languages. Remove obsolete notes about the old settings captures. No code, configuration or translation changes.


### 1.0.0 RC11 (2026-12-16)

- Allow Box width factor values of 0.5–3.0 in both UI and preference validation. Keep default 1.0, step 0.1, the existing independent expansion limits, vertical geometry and reference glyph sizes. Update the tooltip, its seven translations and both Help texts.
- Verified layout, rendered images and arrow destinations across one to six ancestor generations and factors 0.5, 0.7, 0.9, 1, 1.5, 2 and 3. Values of 1 and above render identically to RC10; setting persistence, Cancel and Restore defaults checks passed.


### 1.0.0 Stable — final source archive (2026-12-16)

- Finalize RC11 as version 1.0.0, with registration status STABLE and the default EVERYONE audience.
- Rename WHATS_NEW.md to CHANGELOG.md and consolidate the final release features into one public release entry; retain intermediate development history here. Update README installation and upgrade instructions.
- Preserve the RC11 application code, translations, Help, media and MANIFEST.beta packaging configuration unchanged. The optional single root remains in the separate 1.1 development line.
- Source archive prepared for publication; distribution builds and Addon Manager listing checks remain separate.


### 1.0.0 RC13–RC14 and published Stable (2026-12-16)

- RC13 clarified the code comments and docstrings without functional changes. RC14 added the Release MANIFEST, preserving the existing MANIFEST.beta.
- Release packages and all 24 listings for Gramps 5.2, 6.0 and 6.1 were verified. The published 1.0.0 stable installation and retained preferences were tested by the author in Gramps 6.0.8.
