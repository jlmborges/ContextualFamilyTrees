# Contextual Family Trees (CFT) Gramplet

[Project overview](https://github.com/jlmborges/ContextualFamilyTrees) ● [Help (English)](Help.md) ● [Help (Portuguese)](Help-pt_PT.md) ● [Changelog](CHANGELOG.md) ● [Development notes](DEVELOPMENT.md)

**Version 1.1.0 Stable**

Contextual Family Trees (CFT) is a visualization design that reveals the family context of ancestors, including their lifespans, marriages and children, rather than showing only ancestral relationships.
![CFT Gramplet](media/screenshot.png)

The Gramplet brings the CFT design into Gramps as an interactive visualization.
It reads the active family tree without modifying genealogical records.

## Features

- Compare lifespans, family size, recorded child order and childhood mortality.
- Explore marriage, divorce, multiple families, missing data and pedigree collapse.
- Select a family root or enable an individual root, adjust the number of ancestor generations and navigate to other people. Show a single known parent in ancestor generations. With the individual-root option disabled, a selected person without a complete union uses the selected complete parental couple, if available, with the selected child highlighted.
- Zoom, pan or open a larger, synchronized independent window. Explore the legend with its own zoom and pan controls.
- Single-click people or child symbols for details; double-click to navigate to their CFT when a valid root exists.
- Customize the visualization and export the complete tree as PNG, JPEG or vector PDF.

## What's new in 1.1.0

- **Individual and family roots:** An alternative representation of any individual, with or without a recorded partner, centred and using the full available width to display their ancestry. The individual representation excludes children. Selecting a family root displays the children of the selected family, including single-parent families.
- **Non-biological relationships:** Represented by dashed arrows and diagonally hatched child symbols. The relationship type with each parent is preserved in the internal data model.
- **Parental family selection:** Priority to biological relationships, non-biological relationships or the order recorded in Gramps, selecting the first eligible family. *Sponsored* and *None* relationships are excluded from parental selection.
- **Other families:** Side markers now account for all recorded families, including those without an identified partner.
- **Person details panel:** Displays all families formed by the individual, their relationship types and available marriage information. Identifies the relationship with each parent represented in the CFT. More compact presentation and improved panel positioning.
- **Selected individual highlighting:** A thicker outline highlights all occurrences of the selected individual, including child symbols.
- **Navigation:** Arrow-key panning when zoomed in and the ability to start dragging the diagram while the details panel is open.
- **Date ranges:** Both limits of birth and death date ranges (*BET*) are displayed.
- **Unknown sex:** Light grey is used for individuals of unknown sex, reserving white for boxes with insufficient temporal information.
- **Vertical spacing:** Adaptive distribution of space between generations, with an upper limit on their separation.
- **Text readability:** Improved spacing between names, dates and ages.
- **User interface:** More efficient use of vertical space, including a more compact footer.
- **Restore defaults:** Only numeric parameters are reset, preserving all other settings.
- **Updated legend, documentation and translations.**

See [Changelog](CHANGELOG.md) for the full release history and [Help](Help.md) for details of the new controls.

## Requirements and installation

Installation packages are provided for Gramps 5.2, 6.0 and 6.1. The Gramplet has been tested with Gramps 6.0.8; compatibility with Gramps 5.2 and 6.1 has not yet been confirmed.

No additional Python packages are required beyond the libraries supplied by Gramps. An internet connection is needed to install or update through the Addon Manager. No manual download or extraction is necessary.

### Step 1 — Add the CFT repository to Gramps

1. Open Gramps. If necessary, check your version in **Help → About**.
2. Open **Edit → Addon Manager**.
3. Select the **Projects** tab.
4. Click the **+** button to open the **New Project** dialog.
5. Enter `Contextual Family Trees` as the project name.
6. Enter the URL for your version of Gramps:

   | Gramps version | Project URL |
   | --- | --- |
   | 5.2 | `https://raw.githubusercontent.com/jlmborges/ContextualFamilyTrees/main/gramps52` |
   | 6.0 | `https://raw.githubusercontent.com/jlmborges/ContextualFamilyTrees/main/gramps60` |
   | 6.1 | `https://raw.githubusercontent.com/jlmborges/ContextualFamilyTrees/main/gramps61` |

7. Confirm and ensure that the CFT project is checked. Leave the existing Gramps project enabled.

Use the exact URL for your Gramps version. Do not use the GitHub repository's main web page or append `/plugins` or `/listings`.

### Step 2 — Install the CFT Gramplet

1. In the Addon Manager, select **Addons** and click **Refresh**.
2. Set the **Status** filter to **Stable** (or **All**).
3. Set the installation status filter to **All addons** and the **Project** filter to **All projects** or **Contextual Family Trees**. If necessary, set the **Audience** filter to **All**.
4. Search for `Contextual Family Trees`.
5. Click **Install** and verify that the addon is marked as installed.
6. Close the Addon Manager, quit Gramps completely and restart it.

### Step 3 — Open the CFT Gramplet

1. Open a family tree and go to the **People** view.
2. Select a person with a recorded partner or two known parents.
3. If the Gramplet sidebar is hidden, enable **View → Sidebar**.
4. Click the small downward arrow (∨) on the Gramplet bar and select **Add a gramplet → Contextual Family Trees**.
5. Select the new Gramplet tab. Use **Open window** for a larger visualization if desired.

The Gramplet can also be added to the sidebar in **Relationships** and **Charts**. It is not a separate chart view in the Charts category.

### Updating the Gramplet

1. Open **Edit → Addon Manager** and select **Addons**.
2. Click **Refresh** and ensure that the CFT project is enabled.
3. Set the **Status** filter to **Stable** (or **All**) and the installation status filter to **Updates**.
4. Find **Contextual Family Trees** and install the available update.
5. Quit and restart Gramps.

The repository does not need to be added again when updating within the same Gramps version. If you move to another Gramps version, use its corresponding project URL.

### Troubleshooting

- If the addon is not listed, check the project URL, ensure that the project is enabled, refresh the list and check the Status, Project, Audience and installation status filters.
- If the addon is installed but unavailable in the Gramplet menu, restart Gramps and check the sidebar in the People view. Do not look for a separate CFT chart view.
- If no CFT can be drawn, select a person with a known partner or a complete parental couple. The Gramplet explains when a valid root is unavailable.
- If the problem persists, report your Gramps version, operating system and the problem in the [CFT discussion on the Gramps forum](https://gramps.discourse.group/t/introducing-the-contextual-family-tree-cft-gramplet-beta-0-9-0/10288).

For more information, see the official Gramps documentation: [Addon Manager (5.2)](https://gramps-project.org/wiki/index.php/Gramps_5.2_Wiki_Manual_-_Navigation), [Addon Manager (6.0)](https://gramps-project.org/wiki/index.php/Gramps_6.0_Wiki_Manual_-_Navigation) and [Using Gramplets (6.0)](https://gramps-project.org/wiki/index.php/Gramps_6.0_Wiki_Manual_-_Gramplets).

### Alternative: manual installation on Gramps 6.0

If you already have the source ZIP archive, you can also install it manually:

1. Close Gramps.
2. Extract the CFTGramplet folder into your Gramps user plugins directory. Check that CFTGramplet.gpr.py is directly inside CFTGramplet.
3. Restart Gramps.
4. In People, Relationships or Charts, use the Gramplet sidebar's add menu to add **Contextual Family Trees**.

## Getting started

Select a person and choose a root couple from the drop-down list, which contains the complete unions of both members of the displayed root couple. When no complete own union exists, the selected eligible complete parental couple is used if available; the selected child is highlighted with a 50% larger symbol, a 50% thicker outline, their name and the caption “(root without partner)”. By default, a complete pair is required at the root. Enable **Enable single-person roots** in Settings → Display to include single-parent families and individual roots. By default, the first eligible own family is selected, or an individual root if none exists. Both single-person layouts centre the root and its parental family; only a family root displays its children. If no valid root exists, the Gramplet explains why it cannot draw a CFT. The root menu follows the family order stored in Gramps: both partners’ family lists are merged without duplicates, preserving their relative orders whenever compatible. If the orders conflict, the active partner’s order takes precedence (the father’s if neither partner is active). The initial root is the first eligible family of the active person, unless an existing or explicitly selected eligible root is retained. A parental family excluded by the relationship filter cannot be retained or selected from the menu for the active child. Children follow their recorded family order, independently of birth dates. By default, the visualization displays the root (generation 0) and two ancestor generations. The generation control allows zero to six ancestor generations; for legibility, up to four ancestor generations (five levels including the root) are recommended.

A progress bar is displayed while preparing a new tree. Data reading is performed in short steps so that the interface can process events. Only the selected root union is prepared; previously visited unions can be reused while the current data and settings remain valid.

Use **Open window** for a larger view that follows the Gramplet's current tree. Scroll to zoom, drag to pan when zoomed in, and use the **Fit to window** icon next to the footer citation to restore the complete view. Click a person or child symbol for further details (after a short double-click interval). The details panel lists all own families in Gramps order, with the relationship type, partner and recorded marriage details when available. Double-click to navigate directly to that person's CFT when an eligible root exists. With the optional individual-root mode enabled, a person without a recorded partner can also be the root; otherwise the original complete-couple eligibility applies. When navigating from a complete couple, the displayed family is retained. Both actions work in the sidebar and independent window. **Edit person** opens the native Gramps editor without changing the root, and saving refreshes the CFT. With **Enable single-person roots** disabled, the panel offers the original **Set as CFT root** action. When enabled, **Set as individual root** displays only the selected person and their ancestry, with no selected family or children; the family menu is disabled. **Set as family root** is available for people with at least one own family, including a single-parent family, and displays the selected family with its children. These choices are local to the selected person and do not change global settings; disabling individual roots returns to couple-based navigation. Use the native Gramps navigation history to return to a previous person. **Show interaction hints** in Settings toggles the canvas hover hint. **Restore defaults** leaves this preference unchanged.

**Settings** groups options into Display, Geometry & dates, and Annotation. The **Use Gramps gender colors** checkbox in Display selects the native Gramps palette instead of the original CFT colors (the default). Both palettes distinguish Male, Female, Other and Unknown; Other is soft yellow and Unknown is light grey in the CFT palette. The primary name’s Call Name, when defined, takes precedence over the given names in person labels. Individual label size and title size are independent. The arrowhead size factor and the missing-date dot size factor both default to 1.0 (their visual reference sizes). The arrowhead reference is the former factor 1.5. Hover over any setting to see its explanation. Normal connections within the binary tree template always use **Short arrow curvature**, independently of horizontal span. Connections outside the template can use **Long arrow curvature** when their horizontal span exceeds four individual destination box widths. The two **Arrow return** clearance controls apply only to long arrows with a return. **Direct long arrow offset X / Y** and **Long return arrow offset X / Y** independently adjust the second control point of direct and return long arrows; zero restores the automatic route. See [Help](Help.md) for the ranges and interpretation of these controls. Edge ticks indicate other families on family roots and ancestors, or all own families on a pure individual root, including those without an identified partner. The **Years per generation box** setting controls the common vertical time scale for the lifespan boxes. **Auto** (at least 100 years) is the default; select a manual value from 100 to 250 years to reduce box heights and increase the space between generations, rather than enlarging the outer margins. This is independent of the maximum assumed lifespan (95 years by default) used to represent people with unknown death dates. Children without recorded death, partner or descendants are presumed alive up to that same threshold. For older children, or those with an undated recorded death, dated life events such as confirmation or residence establish the minimum known age. Without sufficient evidence, the missing-news triangle is used. A full bar indicates presumed or last-known life, or death in adulthood, regardless of age at the last evidence of life. Reduced bars are reserved for recorded deaths under 5 or at ages 5–17. Relationship symbols retain their priority.
These estimates do not change the genealogical records.

**Legend** explains the visual encoding and supports independent zoom (mouse wheel or +/−), pan and **Fit to window**. These controls do not affect the tree or exports.

**Save As**, available in the Gramplet rather than the independent window, exports the full tree. Choose native Gramps paper sizes, a 16 × 9 inch screen canvas or custom dimensions. Physical raster exports support 200–1200 DPI (default 300), subject to the raster side limit; exact custom pixel sizes are also supported. The dialog displays pixel dimensions and megapixels and warns about memory at 64 MP or above. Vector PDF is independent of DPI; custom pixel dimensions use a 96 px/in page-size convention. The editable suggested filename combines the database name, first given name and last surname of each root partner (or of the selected person without a partner), visible generation count, and paper format or dimensions; accents and cedillas are removed. The automatic title uses the full names of the root partners or the selected person without a partner, in natural order. The optional lower-right footer identifies the source tree and figure generation date; both title and footer follow Settings. The date uses the Gramps date format. Hiding the title allows the tree to use more vertical space, without changing its horizontal fit. The footer uses otherwise unused space and does not reserve a separate band. **Help** opens the bundled Markdown documentation in Markdown Dash if MarkdownBased and its Markdown Dash reader are available; otherwise it opens the published Help on GitHub in the browser. MarkdownBased is optional. The local guide includes a direct link to the published Help on GitHub.
![CFT Legend](media/Legend.png)

Visual and export settings and the generation count are shared across the supported Gramps views and retained between sessions. Root selection and viewport state remain independent between Gramplet instances.

## Annotation

The Annotation tab accepts optional multiline text at a configurable top-left anchor (X from left, Y from bottom, both 0–100%, defaults 1.5% and 25%). Its independent font size factor ranges from 0.5 to 2.0 (default 1.0), with automatic line wrapping and no automatic font reduction. Explicit line breaks are preserved. The block is left-aligned and grows downward; its width is configurable from 10% to 50% of the plot (default 30%). The multiline editor retains its larger size. The block wraps to the available width and its anchor is adjusted when needed to stay within the canvas and above the footer. If the note is too long to fit at the chosen size, an ellipsis marks omitted text. Choose the anchor and text length to avoid overlap with the tree. It is saved with the shared visual preferences and included in exports. The clickable paper citation is centered below the preview only and is not included in exported plots. The optional tree name and generation date remain on the right.

## Reference and examples

Borges, J. (2019). A contextual family tree visualization design.
*Information Visualization*, 18(4), 439–454.
[https://doi.org/10.1177/1473871619845095](https://doi.org/10.1177/1473871619845095)

- [CFT project website](https://pages.up.pt/~up211706/cft/contextual-family-tree.html)
- [Charles II of Spain case study](https://revealinginformation.blogspot.com/2023/11/charles-ii-of-spain-analysis-of-his.html)

## Feedback and development

Feedback on usability, visualization correctness, stability and installation is welcome via the [Gramps forum discussion](https://gramps.discourse.group/t/introducing-the-contextual-family-tree-cft-gramplet-beta-0-9-0/10288) or [GitHub Issues](https://github.com/jlmborges/ContextualFamilyTrees/issues).
For source organization, implementation notes and validation, see [DEVELOPMENT.md](DEVELOPMENT.md).
