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

### Individual and family roots

Version 1.1.0 introduces a conceptual distinction between an **individual root** and a **family root**, consistent with the Gramps data model.

With an individual root, the representation is centred on the individual and their ancestry, regardless of the families they have formed. Children are not displayed, as they are associated with families rather than directly with individuals. The marks on the sides of the individual's box indicate all the families they have formed.

With a family root, the representation includes the members of the selected family, their children and the ancestry of both partners. A family may consist of a couple or a single recorded parent. In the latter case, the parent is centred, with the full available width devoted to their ancestry.

This distinction preserves the original concept of the CFT, based on the representation of ancestors in their family context, while introducing a genuinely individual representation without ambiguity or the need for additional graphical symbols.

The **Enable single-person roots** setting activates these alternative representations, while the original CFT behaviour remains the default.

### Biological and non-biological relationships

Version 1.1.0 extends the CFT to include non-biological relationships, accommodating different family contexts, such as adoption, foster care and stepfamilies.

Biological and non-biological relationships are visually distinguished through dashed arrows connecting generations and diagonal hatching in child symbols. A parental relationship is classified as biological only when the child's relationship with all identified parents is biological. If any of these relationships is non-biological or unknown, the non-biological symbols are used. A common graphical convention for different relationship types preserves the simplicity and legibility of the design.

When an individual belongs to more than one parental family, one family must be selected to represent their ancestry. Three selection criteria are available: priority to biological families, priority to non-biological families, or the family order recorded in Gramps. In each case, the first eligible family according to the selected criterion is used.

Relationships of type *Sponsored* and *None* are excluded from parental selection. However, a family remains eligible if at least one identified parent has another relationship type. Relationships of type *Unknown* are eligible, as the nature of the parental relationship may simply be undocumented.

This approach accommodates different family structures while preserving the fundamental CFT principle of representing a single parental family for each individual. It avoids increasing the structural and visual complexity of the tree and maintains the coherence of the original design.

## Getting started

A Contextual Family Tree (CFT) represents a root couple and their ancestors in the context of their respective families. Each family is represented by the couple and their children, providing information about the lifespans of both partners, their relationship, the size of the family and the position of each ancestor among their siblings.

- Select a person in the People, Relationships or Charts view. The CFT displays the first eligible family of the selected person, following the order recorded in Gramps.
- The drop-down list contains the families of both members of the root couple. Choose another family to display its CFT.
- Select the number of ancestor generations to display. The CFT can display the root couple plus up to six ancestor generations, although four or fewer ancestor generations are recommended for legibility.
- A progress bar is displayed while preparing a new CFT. The reading process is interrupted when a new selection replaces the current request.
- Use **Open window** to explore the CFT in a larger, independent window.

## Exploring the tree

- Use the mouse wheel to zoom. Drag the tree to pan, or use the arrow keys while the enlarged diagram has keyboard focus (click the diagram or zoom with the wheel to focus it). Use **Fit to window** to restore the full view. In the independent window, the Fit to window icon is next to the citation in the footer.
- Single-click an individual or a child symbol to view their details. While the details panel is open, a thicker outline highlights all occurrences of the selected individual in the CFT, including child symbols. The panel displays personal information, the parents represented in the CFT and the recorded relationship with each parent. It also lists all families formed by the individual, in Gramps order, including the partner, relationship type and marriage date and place, when available. The details panel provides the following options:
  - **Edit person:** opens the Gramps person editor in a separate window. The CFT is automatically updated after changes are saved in the editor.
  - **Set as CFT root:** displays the selected person’s CFT.

![Person details with single-person roots enabled](media/PersonDetails.png)

- Press Esc or start dragging the tree to close the details panel.
- Double-click an individual to display their CFT, retaining the displayed family when eligible. If this is not possible, a warning is displayed without changing the current CFT.
- Use the Gramps navigation history to return to a previously selected person.

By default, the CFT displays a family at the root. When the selected individual has no recorded partner, their eligible parental couple is displayed at the root, with the selected individual highlighted among their children.

![Elizabeth Smith highlighted among her siblings](media/RootWithoutPartner.png)

*This option is available only for individuals without a recorded partner. Elizabeth Smith is highlighted among her siblings. With her parents as the root couple, the tree shows one more generation of her ancestors than the individual root view at the same generation setting.*

In **Settings → Display**, select **Enable single-person roots**. The details panel then replaces **Set as CFT root** with the following options:

- **Set as family root:** select a family from the drop-down list to display its children. This option is available when the individual has formed at least one family, including a single-parent family.
- **Set as individual root:** display the individual and their ancestry. The family menu is disabled.

The following examples illustrate both representations for the same individual.

![Family root](media/FamilyRoot.png)

*James Smith and Mary Johnson as a family root.*

![Individual root](media/IndividualRoot.png)

*James Smith as an individual root.*

These choices apply to the selected individual without changing the global settings. They are retained when changing the number of generations and reset when navigating to another individual.

## Understanding the visualization

Open **Legend** to interpret the symbols. Use the wheel or the +/− buttons to zoom. Once enlarged, drag or use the arrow keys while the legend has keyboard focus to move around it. **Fit to window** returns to the complete legend at 100%. The tree keeps its own zoom and position.

![CFT Legend](media/Legend.png)

- Box heights represent individual lifespans.
- Dashed boxes indicate missing lifespan information.
- Dots indicate missing birth or death dates.
- A recorded birth or death date range is displayed using both years (e.g. 1800–1810, or 1800–10 if space is limited and both years are in the same century). The full recorded date remains available in the person information panel.
- Rings represent marriages, and crossed rings represent divorces. The lines below the rings indicate the corresponding dates, when known.
- Marks on the sides of individual boxes indicate other families, including those without an identified partner. They follow Gramps family order, independently of marriage dates. At a pure individual root, the marks indicate all own families, with no selected family.
- Child symbols follow the recorded child order in Gramps, independently of birth dates.
- Child symbols provide information about offspring, partners and descendants, as well as infant and childhood mortality.
- Reduced-height bars indicate recorded deaths in infancy (under 5 years) or during childhood (5–17 years).
- Diagonal hatching in a child symbol indicates a non-biological relationship with at least one of the identified parents.
- A small grey triangle pointing upwards, above an individual in the top generation, indicates that at least one parent is recorded in the database but is beyond the displayed generations.
- An arrow starts at a child symbol and points to that same person in a couple or individual box. When a couple appears in several branches, it is drawn once and the arrows lead to that displayed position.
- Solid arrows indicate biological relationships with all identified parents. Dashed arrows indicate that at least one of these relationships is recorded in Gramps as something other than Birth, including Unknown.

Estimated dates and lifespan assumptions are used for visualization purposes only and do not modify Gramps records.

## Settings

The **Settings** dialog allows you to customize the appearance of the CFT, including names, font sizes, lines, arrows, colors and the information displayed.

Hover over each setting for a brief explanation.

### Display

![Settings: Display tab](media/SettingsDisplay.png)

- **Font family:** uses the Gramps interface font by default. Uncheck **Gramps default** and click the font name to search for and select another installed font. The selected font is used in the CFT, legend and exports.
- **Abbreviate words longer than (characters)** (4–30, default 25): limits the length at which words are abbreviated to four characters and a dot. In generations 0 and 1, complete words may be retained when they fit. Text that does not fit is truncated with an ellipsis.
- **Parental family order:** determines which parental family is selected when an individual belongs to more than one parental family. Three options are available:
  - **Biological parents first** (default)
  - **Non-biological parents first**
  - **Gramps parental family order**

  The first eligible family according to the selected criterion is used. Within each category, the family order recorded in Gramps is preserved. Families in which all identified parents have a Sponsored or None relationship with the child are excluded from parental selection. This setting applies to all generations.

- **Enable single-person roots:** allows individuals and single-parent families to be displayed at the root, as described in *Exploring the tree*. This option is disabled by default.
- **Use Gramps gender colors** (Display) applies the active Gramps palette to person boxes, child symbols and rings.

**Call Name** in the primary Gramps name takes the place of the given names in person labels and the tree title. A compound Call Name is kept together and may be abbreviated to fit a box. If the field is empty, the CFT uses the recorded given names. The same preference applies to the highlighted child when the parental couple forms the root.

### Geometry & dates

![Settings: Geometry & dates tab](media/SettingsGeometry.png)

- **Box width factor** (0.5–3.0, default 1.0): narrows or widens individual boxes without changing their height, font size or child symbols. Expansion is limited independently for each generation by its available horizontal space and reduced where enlarged boxes would otherwise overlap boxes in adjacent or other generations.
- **Short arrow curvature / Long arrow curvature** (0–2.5, default 1.0). A link from a parent couple in its usual left or right position always uses short curvature. A displaced link uses long curvature only when its horizontal span exceeds four individual box widths at the destination. Other links, including shorter links within one displayed generation, use short curvature.
- **Direct long arrow offset X / Direct long arrow offset Y** (−1 to +1, default 0). These move the second control point of a **direct long arrow**, after its automatic route has been chosen. Positive X moves the point away from the destination box on the arrival side. One X unit is the width of the destination couple. Positive Y raises the point, and one Y unit is the generation box height. Negative values move it in the opposite direction. These adjustments change the final bend and can bring it across a label. Set both offsets to zero to recover the automatic route.
- **Arrow return horizontal clearance / Arrow return vertical clearance** (0–2.5, default 1.0). On a **long arrow that curves back** to enter the destination box, these factors scale the horizontal and vertical reach of the final bend independently. A value of 1 keeps the reference reach. With both factors at zero, the arrowhead follows the direction of the curve as it reaches the box.
- **Long return arrow offset X / Long return arrow offset Y** (−1 to +1, default 0). Independently move the second control point of long return arrows after applying the return clearances. Positive X extends the arrival handle outwards (one unit is the destination couple width); positive Y raises it (one unit is the generation box height). Negative values move it in the opposite direction. The direct offsets do not affect return arrows. Zero restores the automatic position. Manual adjustments can introduce label crossings.
- **Years per generation box:** controls the time scale of the visualization. Increasing this value reduces the height of lifespan boxes and distributes the released space between generations while retaining the outer margins.
- **Maximum assumed lifespan (years):** defines the age beyond which a person without a recorded death is presumed deceased. The default is 95 years.

### Annotation

![Settings: Annotation tab](media/SettingsAnnotation.png)

**Annotation:** allows you to add custom text to the visualization and control its position, width and font size. Anchor Y increases from bottom to top. The annotation is a global setting and is not associated with a specific family tree or individual.

### Saving and restoring settings

**Restore defaults** resets only numeric visual settings. All checkboxes, font family, parental family order, annotation text and the Auto/manual time-scale mode are preserved; a manual time scale returns to its default numeric value.

Select **OK** to save the settings across views or **Cancel** to discard the changes.

Settings are shared across the People, Relationships and Charts views and saved between sessions.

## Exporting the visualization

Use **Save As…** in the gramplet to export the complete CFT as PNG, JPG or vector PDF, independently of the current zoom level.

Three export layouts are available:

- **Paper (print):** standard paper sizes for printing.
- **Screen (16:9):** widescreen format.
- **Custom:** user-defined dimensions.

For raster images with physical dimensions, the resolution can be set between 200 and 1200 DPI, with 300 DPI as the default. The resulting dimensions and megapixels are displayed before saving.

When dimensions are specified in pixels, the image is exported at the exact dimensions entered, independently of the DPI setting.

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
