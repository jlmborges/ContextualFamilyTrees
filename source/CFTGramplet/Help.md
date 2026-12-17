# Contextual Family Tree (CFT)
<!-- controls=False edit=False status=False browse=False folder=False undocked=True -->

## User guide

**English** · [Português (Portugal)](Help-pt_PT.md) · [Help on GitHub](https://github.com/jlmborges/ContextualFamilyTrees/blob/main/source/CFTGramplet/Help.md)

![CFT Gramplet](media/screenshot.png)

## Video tutorial

[CFT Gramplet – Video tutorial](https://www.youtube.com/watch?v=nnMIPf5L510)

## About the visualization

The Contextual Family Tree (CFT) is a family tree visualization design introduced in a research paper published in *Information Visualization* (Borges, 2019). It provides additional information about the family context of each ancestor.

Unlike conventional ancestor charts, the CFT supports the visual analysis of:

- Individual longevity and lifespan comparison between partners
- Family size and recorded child order
- Infant and childhood mortality
- Marriage, divorce and multiple families
- Pedigree collapse
- Missing genealogical information

The visualization can also help identify inconsistencies in genealogical data.

## Getting started

- The CFT is organized around couples, although individual ancestors can also be represented. A marriage record is not required.
- When the selected person has no recorded partner, their biological parents are used as the root couple, and the selected person is highlighted among their children. If neither couple is available, an explanatory message is displayed.
- Only biological parent–child relationships (Birth in Gramps) are represented. Adoptive, step and unknown relationships are excluded.
- Select a person in the People, Relationships or Charts view. The drop-down list contains the unions of both members of the displayed root couple. Choose another union to display its CFT.
- Select the number of ancestor generations to display. The CFT can display the root couple plus up to six ancestor generations, although four or fewer ancestor generations are recommended for legibility.
- A progress bar is displayed while preparing a new CFT. The reading process is interrupted when a new selection replaces the current request.
- Use **Open window** to explore the CFT in a larger, independent window.

## Exploring the tree

- Use the mouse wheel to zoom. Drag the tree to pan and use **Fit to window** to restore the full view. In the independent window, the Fit to window icon is next to the citation in the footer.
- Single-click an individual or a child symbol to view their details. The details panel provides the following options:
  - **Edit person:** opens the Gramps person editor in a separate window. The CFT is automatically updated after changes are saved in the editor.
  - **Set as CFT root:** displays the selected person's CFT.
- Double-click an individual to display their CFT, retaining the displayed family when the individual is shown in a complete couple. If this is not possible, a warning is displayed without changing the current CFT.
- Use the Gramps navigation history to return to a previously selected person.

## Settings

The **Settings** dialog allows you to customize the appearance of the CFT, including names, font sizes, lines, arrows, colors and the information displayed.

Hover over each setting for a brief explanation.

![Settings: Display tab](media/SettingsDisplay.png)

![Settings: Geometry & dates tab](media/SettingsGeometry.png)

Some settings are particularly useful:

- **Font family:** uses the Gramps interface font by default. Uncheck **Gramps default** and click the font name to search for and select another installed font. The selected font is used in the CFT, legend and exports.
- **Use Gramps gender colors** (Display) applies the active Gramps palette to person boxes, child symbols and rings. The CFT palette uses pale yellow for **Other** and white for **Unknown**. Both appear separately in the legend. A dashed white box has a separate meaning: insufficient dates to draw the lifespan.
- **Restore defaults** resets the visual settings, including the annotation text. **Show interaction hints** keeps its current checkbox state. Select **OK** to save the settings across views or **Cancel** to discard the changes.
- **Call Name** in the primary Gramps name takes the place of the given names in person labels and the tree title. A compound Call Name is kept together and may be abbreviated to fit a box. If the field is empty, the CFT uses the recorded given names. The same preference applies to the highlighted child when the parental couple forms the root.
- **Abbreviate words longer than (characters)** (4–30, default 25): limits the length at which words are abbreviated to four characters and a dot. In generations 0 and 1, complete words may be retained when they fit. Text that does not fit is truncated with an ellipsis.
- **Box width factor** (0.5–3.0, default 1.0): narrows or widens individual boxes without changing their height, font size or child symbols. Expansion is limited independently for each generation by its available horizontal space and reduced where enlarged boxes would otherwise overlap boxes in adjacent or other generations.
- **Short arrow curvature / Long arrow curvature** (0–2.5, default 1.0). A link from a parent couple in its usual left or right position always uses short curvature. A displaced link uses long curvature only when its horizontal span exceeds four individual box widths at the destination. Other links, including shorter links within one displayed generation, use short curvature.
- **Direct long arrow offset X / Direct long arrow offset Y** (−1 to +1, default 0). These move the second control point of a **direct long arrow**, after its automatic route has been chosen. Positive X moves the point away from the destination box on the arrival side. One X unit is the width of the destination couple. Positive Y raises the point, and one Y unit is the generation box height. Negative values move it in the opposite direction. These adjustments change the final bend and can bring it across a label. Set both offsets to zero to recover the automatic route.
- **Arrow return horizontal clearance / Arrow return vertical clearance** (0–2.5, default 1.0). On a **long arrow that curves back** to enter the destination box, these factors scale the horizontal and vertical reach of the final bend independently. A value of 1 keeps the reference reach. With both factors at zero, the arrowhead follows the direction of the curve as it reaches the box.
- **Long return arrow offset X / Long return arrow offset Y** (−1 to +1, default 0). Independently move the second control point of long return arrows after applying the return clearances. Positive X extends the arrival handle outwards (one unit is the destination couple width); positive Y raises it (one unit is the generation box height). Negative values move it in the opposite direction. The direct offsets do not affect return arrows. Zero restores the automatic position. Manual adjustments can introduce label crossings.
- **Years per generation box:** controls the time scale of the visualization. Increasing this value reduces the height of lifespan boxes.
- **Maximum assumed lifespan (years):** defines the age beyond which a person without a recorded death is presumed deceased. The default is 95 years.
- **Annotation:** allows you to add custom text to the visualization and control its position, width and font size. Anchor Y increases from bottom to top. The annotation is a global setting and is not associated with a specific family tree or individual.

![Settings: Annotation tab](media/SettingsAnnotation.png)

Settings are shared across the People, Relationships and Charts views and saved between sessions.

## Understanding the visualization

Open **Legend** to interpret the symbols. Use the wheel or the +/− buttons to zoom. Once enlarged, drag to move around the legend. **Fit to window** returns to the complete legend at 100%. The tree keeps its own zoom and position.

![CFT Legend](media/Legend.png)

- Box heights represent individual lifespans.
- Dashed boxes indicate missing lifespan information.
- Dots indicate missing birth or death dates.
- Rings represent marriages, and crossed rings represent divorces. The lines below the rings indicate the corresponding dates, when known.
- Marks on the sides of individual boxes indicate other families, including those without an identified partner. They follow the family order defined in Gramps, independently of marriage dates.
- Child symbols follow the recorded child order in Gramps, independently of birth dates.
- Child symbols provide information about offspring, partners and descendants, as well as infant and childhood mortality.
- Reduced-height bars indicate recorded deaths in infancy (under 5 years) or during childhood (5–17 years).
- A small grey triangle pointing upwards, above an individual in the top generation, indicates that at least one biological parent is recorded in the database but is beyond the displayed generations.
- An arrow starts at a child symbol and points to that same person in a couple. When a couple appears in several branches, it is drawn once and the arrows lead to that displayed position.

Estimated dates and lifespan assumptions are used for visualization purposes only and do not modify Gramps records.

## Exporting the visualization

Use **Save As…** in the gramplet to export the complete CFT as PNG, JPG or vector PDF, independently of the current zoom level.

Three export layouts are available:

- **Paper (print):** standard paper sizes for printing.
- **Screen (16:9):** widescreen format.
- **Custom:** user-defined dimensions.

For raster images with physical dimensions, the resolution can be set between 200 and 1200 DPI, with 300 DPI as the default. The resulting dimensions and megapixels are displayed before saving.

Vector PDF exports are resolution-independent.

The suggested file name includes the family tree name, abbreviated names of the selected individuals, number of generations and export format.

The export includes the tree and its visible title, footer and annotation. The legend opens in a separate window.

## Further reading and examples

**Contextual Family Tree Visualization Design**

[University of Porto – CFT website](https://pages.up.pt/~up211706/cft/contextual-family-tree.html)

**Charles II of Spain – Case Study**

[Revealing Information – Blog post](https://revealinginformation.blogspot.com/2023/11/charles-ii-of-spain-analysis-of-his.html)

**Scientific reference**

Borges, J. (2019). A contextual family tree visualization design. *Information Visualization*, 18(4), 439–454.

[Read the scientific paper (DOI)](https://doi.org/10.1177/1473871619845095)

*Help text by José Luís Cabral de Moura Borges, moved from the Help dialog into Markdown by Claude AI (Anthropic).*
