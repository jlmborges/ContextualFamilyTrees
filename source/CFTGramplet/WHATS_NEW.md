# What's new in 0.9.3 beta

Changes since 0.9.2 beta.

## Visualization

- Refined arrow classification and curvature. Connections that follow the normal binary tree template remain normal regardless of the number of displayed generations or their horizontal span.
- Improved geometry for normal arrows, same-generation connections and long arrows, including more natural return curves and reduced overlap with text where possible.
- Independent horizontal and vertical return clearance controls for long arrows with a return.
- New X and Y offset controls for direct long arrows, allowing users to adjust their arrival curves after automatic label avoidance. Both offsets default to zero.
- Dedicated color for Other sex (soft yellow in the CFT palette), distinct from Unknown (white). The corresponding native Gramps colors are used when the Gramps palette is selected. The legend distinguishes all four categories.
- The primary name's Call Name is used in person labels when defined; otherwise the existing name-selection logic is retained.

## Interface and customization

- The legend supports independent zoom, pan and Fit to window, without affecting the tree or exported figures.
- Restore defaults preserves the Show interaction hints setting.

## Maintenance and documentation

- Fixed missing arrowheads in a degenerate case involving long return arrows with both clearance factors set to zero.
- Improved validation of stored visual and export preferences.
- Reuse the base arrow control points for horizontal fitting and drawing, avoiding redundant calculations.
- Reviewed the implementation and code comments, removing unused code while preserving the validated visualization and existing functionality.
- Revised the illustrated Help and interface translations in Danish, German, Spanish, Finnish, French, Brazilian Portuguese and European Portuguese.
- Updated the repository and Gramplet READMEs for version 0.9.3 beta and Addon Manager installation.

---

# What's new in 0.9.2 beta

Changes since 0.9.1 beta.

## Visualization and navigation

- The root menu includes the complete unions of both members of the displayed root couple, without duplicates.
- Improved positioning and alignment of names, birth and death dates, and ages, reducing overlap with local graphical elements where possible.

## Responsiveness and robustness

- Reuse of previously read data when reducing the number of generations and revisiting root unions.
- Prepare only the selected CFT, rather than all the marriages at once.
- Coalesce rapid selection changes to avoid unnecessary reconstruction.
- Read genealogical data in cooperative steps, with a progress bar during preparation. Pending preparation is automatically cancelled when superseded by a new request.
- Improved cleanup when changing family trees and closing the Gramplet.
- More detailed optional diagnostics for investigating performance and freezes.

---

# What's new in 0.9.1 beta

Changes since the first distributed beta (0.9.0).

## Family tree visualization

- Individual ancestors can now be displayed when only one biological parent is known.
- When the selected person has no complete recorded union, the CFT of their biological parents is displayed if both are known. The selected person is highlighted among their children, and their name is used in the title and suggested export filename.
- Small grey triangles above individuals in the top generation indicate known biological parents beyond the displayed generations.
- More compact vertical spacing in trees with two ancestor generations (three levels including the root).
- More compact boxes for individuals with insufficient lifespan data.
- Refined legend with clearer symbols and improved proportions.

## Interface and customization

- New searchable font-family selector. Use the Gramps interface font (default) or choose another installed font. The selected font is used throughout the visualization, legend and exports.
- Explanatory messages when a CFT cannot be drawn. Unsuccessful navigation leaves the current tree and active person unchanged.
- Improved independent window controls, including a request for native maximize support.
- Refresh is requested when switching family trees, even if the active person does not change.
- Reordered toolbar: Settings, Save As, Legend and Help.
- Arrow return clearance can be set to zero; with the corresponding curvature also set to zero, connectors are straight.
- More compact selection menu for years per generation box.

## Export

- Raster resolution from 200 to 1200 DPI for paper, screen and custom physical dimensions (300 DPI by default), subject to image size limits.
- Pixel dimensions, megapixels and a warning for large raster images before saving.
- Improved suggested filenames, including the family tree name, abbreviated person names, generation count and page format or dimensions.
- Slightly wider export options dialog.
- More consistent handling of custom page dimensions for vector PDF exports.
- Save As is available in the main Gramplet, rather than in the independent window.

## Help and translations

- Updated illustrated user guide in English and European Portuguese.
- Help opens the local guide with images when the optional MarkdownBased add-on and its Markdown Dash reader are available. Otherwise, it opens the published Help on GitHub in the browser. No additional add-on is required to use the CFT Gramplet.
- The local guide provides links to switch languages and to open the corresponding guide on GitHub.
- Updated and synchronized interface translation catalogs for Danish, German, Spanish, Finnish, French, Brazilian Portuguese and European Portuguese.

## Maintenance

- Added optional performance diagnostics for developers, disabled by default.
- Improved internal error handling and removed obsolete code and messages.

The native maximize and database-switch refresh changes still await confirmation on macOS.
