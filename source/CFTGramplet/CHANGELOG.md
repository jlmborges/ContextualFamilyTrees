# Changelog

## 1.1.0 - Stable

### Families and ancestry

- Select **Enable single-person roots** under **Settings → Display** to choose between **Set as family root** and **Set as individual root** in the details panel. The option is off by default.
- Display any individual at the centre of the root, using the full width for their ancestry. The family menu is disabled and no children are shown in this mode.
- Display a single-parent family with its children in the order recorded for that family. Use the family menu to switch families.
- Include families without a recorded partner in the side markers. At an individual root, the markers represent all families formed by that person.
- Stop retaining a previously selected family after an edit removes the active person from that family.

### Parent–child relationships

- Show all recorded children. Use diagonal hatching and dashed arrows when at least one identified parent's relationship is anything other than Birth, including Unknown.
- Select the first eligible parental family in Gramps order, optionally giving priority to biological relationships (the default) or non-biological relationships. Apply the choice across all generations.
- Exclude a family from ancestry selection if every identified parent's relationship is Sponsored or None. Keep the child visible when that family is displayed.

### Display and navigation

- Show both limits of birth and death year ranges, abbreviating the second year when space is limited and both years fall in the same century.
- List the recorded relationship to each displayed parent and all families formed by the selected person, including partners, family relationship types and marriage details when available.
- Highlight all occurrences of the selected person, including child symbols, while the details panel is open. Press Esc or drag the diagram to close the panel.
- Pan an enlarged tree or legend with the arrow keys when it has keyboard focus.
- Reset only numeric visual settings with **Restore defaults**. Preserve checkboxes, font family, parental family order, annotation text and the time-scale mode.
- Update the English and Portuguese guides with illustrated examples of family and individual roots.

---

## 1.0.0 (2026-12-16) - First stable release

- Improved arrow routing and additional arrow customization options.
- Family and child order is preserved as recorded in Gramps.
- Improved name presentation, including support for Call Name.
- Adjustable box widths and less aggressive name abbreviation.
- Distinct colors for Other and Unknown sex.
- Independent zoom and pan in the legend.
- Revised button layout in the independent and undocked windows.
- More compact and reorganized visual settings.
- Updated Help and interface translations.
- Various stability and usability improvements.

---

## 0.9.2 beta

Changes since 0.9.1 beta.

### Visualization and navigation

- The root menu includes the complete unions of both members of the displayed root couple, without duplicates.
- Improved positioning and alignment of names, birth and death dates, and ages, reducing overlap with local graphical elements where possible.

### Responsiveness and robustness

- Reuse of previously read data when reducing the number of generations and revisiting root unions.
- Prepare only the selected CFT, rather than all the marriages at once.
- Coalesce rapid selection changes to avoid unnecessary reconstruction.
- Read genealogical data in cooperative steps, with a progress bar during preparation. Pending preparation is automatically cancelled when superseded by a new request.
- Improved cleanup when changing family trees and closing the Gramplet.
- More detailed optional diagnostics for investigating performance and freezes.

---

## 0.9.1 beta

Changes since the first distributed beta (0.9.0).

### Family tree visualization

- Individual ancestors can now be displayed when only one biological parent is known.
- When the selected person has no complete recorded union, the CFT of their biological parents is displayed if both are known. The selected person is highlighted among their children, and their name is used in the title and suggested export filename.
- Small grey triangles above individuals in the top generation indicate known biological parents beyond the displayed generations.
- More compact vertical spacing in trees with two ancestor generations (three levels including the root).
- More compact boxes for individuals with insufficient lifespan data.
- Refined legend with clearer symbols and improved proportions.

### Interface and customization

- New searchable font-family selector. Use the Gramps interface font (default) or choose another installed font. The selected font is used throughout the visualization, legend and exports.
- Explanatory messages when a CFT cannot be drawn. Unsuccessful navigation leaves the current tree and active person unchanged.
- Improved independent window controls, including a request for native maximize support.
- Refresh is requested when switching family trees, even if the active person does not change.
- Reordered toolbar: Settings, Save As, Legend and Help.
- Arrow return clearance can be set to zero; with the corresponding curvature also set to zero, connectors are straight.
- More compact selection menu for years per generation box.

### Export

- Raster resolution from 200 to 1200 DPI for paper, screen and custom physical dimensions (300 DPI by default), subject to image size limits.
- Pixel dimensions, megapixels and a warning for large raster images before saving.
- Improved suggested filenames, including the family tree name, abbreviated person names, generation count and page format or dimensions.
- Slightly wider export options dialog.
- More consistent handling of custom page dimensions for vector PDF exports.
- Save As is available in the main Gramplet, rather than in the independent window.

### Help and translations

- Updated illustrated user guide in English and European Portuguese.
- Help opens the local guide with images when the optional MarkdownBased add-on and its Markdown Dash reader are available. Otherwise, it opens the published Help on GitHub in the browser. No additional add-on is required to use the CFT Gramplet.
- The local guide provides links to switch languages and to open the corresponding guide on GitHub.
- Updated and synchronized interface translation catalogs for Danish, German, Spanish, Finnish, French, Brazilian Portuguese and European Portuguese.

### Maintenance

- Added optional performance diagnostics for developers, disabled by default.
- Improved internal error handling and removed obsolete code and messages.

The native maximize and database-switch refresh changes still await confirmation on macOS.
