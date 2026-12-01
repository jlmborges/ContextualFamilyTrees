# Contextual Family Tree (CFT)

[README.md](README.md) ● [Help.md](Help.md) ● [Português (Portugal)](Help-pt_PT.md) ● [DEVELOPMENT.md](DEVELOPMENT.md)

![CFT Gramplet](media/screenshot.png)

## About the visualization
The Contextual Family Tree (CFT) is a family tree visualization design introduced in a research paper published in the journal *Information Visualization* (Borges, 2019), which provides enhanced information about the family context of each ancestor.

Unlike conventional ancestor charts, the CFT supports the visual analysis of:
- Individual longevity and lifespan comparison between spouses
- Family size and birth order
- Infant and childhood mortality
- Marriage, divorce and multiple marriages
- Individuals appearing more than once in the family tree (pedigree collapse)
- Missing genealogical information

The visualization can also assist genealogists in identifying potential inconsistencies in their data.

## Getting started
- The CFT is organized around couples. The root couple and all ancestor couples must have both partners identified in the family tree. Families with only one known parent are not represented. A marriage record is not required.
- Only biological parent–child relationships (Birth in Gramps) are represented. A child is shown under a couple only if both partners are recorded as biological parents. Adoptive, step and unknown relationships are excluded. The descendant symbol indicates known biological offspring, even if only one biological parent is recorded. If several distinct complete biological parental couples are recorded, the main biological family is preferred for ancestor traversal; otherwise the first complete biological family is used.
- In People, Relationships or Charts, select a person in Gramps and choose a complete root couple from the drop-down list. Couples and marriage details are ordered by recorded marriage date; undated entries appear last, in Gramps record order.
- Set Ancestor generations using the number control: generation 0 is the root couple, and 2 ancestor generations are shown by default (3 levels including the root). Up to 6 ancestor generations are available; up to 4 (5 including the root) are recommended for legibility. Lines become thinner at greater depths.
- Open window opens a larger, live view of the same CFT. It follows the selected root, generation count and visual settings of the owning Gramplet. Each canvas has its own zoom and pan. Closing the window does not change the sidebar.

## Exploring the tree
- Scroll over the tree to zoom around the pointer, or use +/− to zoom. Drag with the left mouse button to pan when zoomed in. Fit to window restores the full view (100%). The canvas hover hint can be disabled using Show interaction hints in Settings.
- Single-click an individual or a child symbol to see their details (after the double-click interval). Double-click to navigate directly to their CFT if a complete root couple exists. If not, the root stays unchanged. This works in both the sidebar and the independent window.
- Edit person opens the native Gramps editor for the selected person without changing the CFT root. Saving refreshes the CFT, including any open detached view. If the root remains available, the sidebar zoom and pan are retained.
- Set as CFT root selects the corresponding person and displays their CFT if they have a complete root couple. Use the native Gramps navigation history to return to a previous person.

## Settings and legend
- Settings is organized into Display, Geometry & dates, and Annotation tabs. It controls individual label size (independently of the title), name abbreviation, line width, separate short and long arrow curvature, return clearance and arrowhead size (reference factor 1.0), ring opacity, missing date dot size (reference factor 1.0), colors, title, dates, ages and previous and subsequent marriage marks. Annotation accepts optional multiline text, including exports, with an independent font size factor (1.0 by default). Anchor X and Y locate the top-left of the text block as percentages from the left and top of the plot (defaults 1.5% and 75%). The left-aligned block grows downward, with a configurable width (10–50% of plot width, 30% by default). Long lines wrap automatically without reducing the chosen font size. The block is fitted to the plot boundaries and above the footer without changing its font size. If the note is too long to fit, an ellipsis marks omitted text. Choose the position and text length to avoid overlap with the tree. Leave it empty to hide it. Hover over any setting for an explanation. Long arrows span at least 18% of the normalized tree width horizontally, independently of zoom. Return clearance changes only reverse-side arrow arrivals. Restore defaults resets the visual settings, including the original CFT palette.

![Settings: Display tab](media/SettingsDisplay.png)

- **Use Gramps gender colors** (Geometry & dates): unchecked by default, using the original colors from the CFT paper. When checked, the male, female and unknown sex fills come from the active Gramps color scheme (alive colors for all lifespan states). The same palette is used for the tree, legend and exports. The background remains white.

![Settings: Annotation tab](media/SettingsAnnotation.png)

- Years per generation box: Auto by default (at least 100 years). Select a numerical value to set a manual scale. Increasing the time span reduces lifespan box heights proportionally across the entire CFT, which can help prevent overlap in unusual couples. This does not change the assumed lifespan, estimated dates or children’s status symbols.
- Maximum assumed lifespan (years): 95 by default. When no death event is recorded and the known or estimated age exceeds this threshold, the person is drawn as deceased with an estimated, dotted lifespan endpoint. It never changes genealogical records.
- Children without a recorded death, partner or descendants are presumed alive up to the maximum assumed lifespan. Beyond that age, or if death is recorded without a date, the latest dated personal life event (e.g. confirmation, residence or occupation) determines the minimum known age. Without birth year or sufficient evidence, the missing-news triangle is used. A full bar represents a child presumed alive, last known alive or deceased in adulthood, regardless of age when last known alive. Reduced bars are reserved for recorded deaths in infancy (under 5 years) or as a minor (5–17 years). Partner, descendant and direct-ancestor symbols retain their priority. Posthumous events are excluded.
- The generation count, visual settings and export preferences are shared across People, Relationships and Charts and saved between sessions. Root selection and zoom/pan are not shared between these views.
- Use Legend to understand the graphical elements. Rings indicate a recorded marriage; crossed rings indicate a recorded divorce. A solid horizontal line indicates a known marriage date; a dashed horizontal line indicates a known divorce date. A tick on the outer edge of a person box above the wedding level indicates a previous marriage; a tick below indicates a subsequent marriage. Each tick represents one additional marriage. The same date ordering is used for these marks; for undated marriages, relative placement is a convention, not proof of chronology.

![CFT Legend](media/Legend.png)

## Exporting the visualization
- Save As exports the complete current CFT, regardless of zoom and pan, as PNG, vector PDF or JPG. It is also available in the independent window.
- Exports always use landscape orientation. The suggested file name includes the paper size (e.g. `_A3`) or the dimensions (e.g. `_1920x1080px` or `_420x297mm`). It updates when the format changes unless you edit the name yourself. Custom width must exceed height.
- Choose Paper for printing (Gramps paper sizes, physical dimensions and DPI), Screen for 16:9 presets or custom pixel dimensions, or Custom. Export font size is independent of the on-screen preview; title size and colors are shared with Settings. The title is the same automatic title as in the preview; use Show title in Settings to include or hide it; hiding the title gives the tree more vertical space. Show tree name and generation date independently includes a lower-right footer with the source family tree and the date the figure is generated (YYYY-MM-DD). The export uses the actual export date. The article citation is centered below the preview only and is not included in exported figures.

## Further reading and examples
### Contextual Family Tree Visualization Design
A description of the visualization design and examples based on real and hypothetical genealogical data.

[University of Porto – CFT website](https://pages.up.pt/~up211706/cft/contextual-family-tree.html)

### Charles II of Spain – Case Study
A practical example illustrating how a Contextual Family Tree can be used to explore and interpret complex family relationships.

[Revealing Information – Blog post](https://revealinginformation.blogspot.com/2023/11/charles-ii-of-spain-analysis-of-his.html)

### Scientific reference
Borges, J. (2019). A contextual family tree visualization design. *Information Visualization*, 18(4), 439–454.

[Read the scientific paper (DOI)](https://doi.org/10.1177/1473871619845095)

*Help text by José Luís Cabral de Moura Borges, moved from the Help dialog into Markdown by Claude AI (Anthropic).*
