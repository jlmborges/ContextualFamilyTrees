# Contextual Family Trees (CFT)

**Gramps gramplet · Version 1.1.0 · Stable**

Contextual Family Trees (CFT) is a genealogical visualization design that reveals the family context of ancestors, including their lifespans, marriages and children, rather than showing only ancestral relationships.

The CFT Gramplet brings this design into [Gramps](https://gramps-project.org/) as an interactive visualization. It reads the active family tree without modifying genealogical records and requires no additional Python packages beyond the libraries supplied by Gramps.

## Features

- Explore ancestors, their families, lifespans, marriages and children.
- Visualize childhood mortality, missing dates and pedigree collapse.
- Select a family or an individual as the root and adjust the number of ancestor generations.
- Navigate interactively, zoom and pan, and inspect individual details.
- Customize the visualization and export the tree as PNG, JPEG or vector PDF.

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

See the [release history](source/CFTGramplet/CHANGELOG.md) for further details.

## Installation

Install the CFT Gramplet through the Gramps Addon Manager by adding the CFT repository as an external project. Installation packages are provided for Gramps 5.2, 6.0 and 6.1. Select Stable (or All) in the Status filter to find version 1.1.0.

[Step-by-step installation instructions](source/CFTGramplet/README.md#requirements-and-installation)

## Repository structure

| Directory | Contents |
| --- | --- |
| `source/CFTGramplet/` | Source code, documentation and translations |
| `gramps52/` | Distribution files for Gramps 5.2 |
| `gramps60/` | Distribution files for Gramps 6.0 |
| `gramps61/` | Distribution files for Gramps 6.1 |

The source code and packaged add-ons are updated together for each release. The Gramplet has been tested with Gramps 6.0.8; compatibility with Gramps 5.2 and 6.1 has not yet been confirmed.

## Documentation

- [Gramplet overview](source/CFTGramplet/README.md)
- [User guide (English)](source/CFTGramplet/Help.md)
- [User guide (Portuguese)](source/CFTGramplet/Help-pt_PT.md)
- [Changelog](source/CFTGramplet/CHANGELOG.md)
- [Development notes](source/CFTGramplet/DEVELOPMENT.md)

## Research reference

Borges, J. (2019). A contextual family tree visualization design. *Information Visualization*, 18(4), 439–454. [https://doi.org/10.1177/1473871619845095](https://doi.org/10.1177/1473871619845095)

- [CFT project website](https://pages.up.pt/~up211706/cft/contextual-family-tree.html)
- [Charles II of Spain case study](https://revealinginformation.blogspot.com/2023/11/charles-ii-of-spain-analysis-of-his.html)

## Author and acknowledgments

José Luís Cabral de Moura Borges — University of Porto.

Thanks to Brian McCullough for his contributions to Gramps integration, packaging, internationalization and documentation.

## License

The CFT Gramplet is distributed under the GNU General Public License, version 2 or (at your option) any later version (`GPL-2.0-or-later`). See [LICENSE](LICENSE).
