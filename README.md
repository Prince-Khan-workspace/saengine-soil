# SAEngine Soil

The engineer enters or imports the boreholes of a site investigation here, with their strata, SPT records, samples and laboratory tests, and places them on a site map. The program works out layer parameters, site class, bearing pressure, settlement and liquefaction screening from them. Other programs use these values, for example for the seismic site class and the foundation design.

> **Status: first export, 0.1.0.** This repository holds the code of SAEngine Soil: its Python modules, its screens, its tests and its program definition; the history of its files comes from [saengine](https://github.com/Prince-Khan-workspace/saengine), at commit `733c772b9aa6`. Exported files are edited there and arrive here with the next export; this repository's own files are described in [AGENTS.md](AGENTS.md).

## Tabs

| Tab | What is on it |
| --- | --- |
| **Boreholes** | Borehole list and log sheet (details, strata, SPT and samples), the log and strata views, CSV, Excel, AGS4 and DIGGS import and export, and the site map with the plot, the planning check, terrain and GeoJSON or GeoPackage exchange. The wireframe has no separate map tab. |
| **Tests** | Grain size, consolidation, triaxial and direct shear entry with their curves, the field and laboratory test calculators, CPT and profile tools, and the soil chemistry checks. |
| **Bearing** | The bearing pressure table, settlement, pile and subgrade parameters, earth pressure calculators, the geotechnical design notes and the soil report tools. |
| **Seismic** | Site class from the SPT profile, liquefaction screening, spectra tools and the 1D site response analysis. |

## What the code already does

These exist in the single app today and move here.

- Imports borehole logs from CSV and Excel tables and writes a template to fill in; AGS4 and DIGGS XML files are read and written by the neighbouring ags.py and diggs.py. ([importer.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/soil/importer.py))
- Reduces laboratory results (grain size, consolidation, triaxial, direct shear, unconfined compression) to the values the calculations use. ([lab.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/soil/lab.py))
- Works out the site class of a borehole from its SPT profile with the classification table of the active code pack. ([site_class.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/soil/site_class.py))
- Computes the net allowable bearing pressure of a spread footing at a borehole as the lower of a shear failure limit and a settlement limit. ([bearing.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/soil/bearing.py))
- Screens the SPT profile for liquefaction with a published SPT procedure or the one given by the code pack. ([liquefaction.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/soil/liquefaction.py))
- Runs an equivalent-linear 1D site response analysis of a borehole's soil column in the frequency domain. ([site_response.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/soil/site_response.py))
- Groups the layers of the boreholes into strata across the site and draws fence sections through them. ([stratigraphy.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/soil/stratigraphy.py))
- Shows the site, boreholes and plot on a map with online tiles, and draws a plain coordinate grid when tiles are not available. ([soilMapView.ts](https://github.com/Prince-Khan-workspace/saengine/blob/beta/workbench/src/vs/workbench/contrib/saengineSoil/browser/soilMapView.ts))
- Builds a terrain surface from survey data (GeoTIFF, XYZ text or DXF) and works out the cut and fill of the building platform. ([terrain.py](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/gis/terrain.py))

## Project files

**Edits or publishes**

- 01 Soil Report/soil-report.json (boreholes, tests, site and plot)
- 01 Soil Report/terrain.json (survey surface and platform cut and fill)
- 01 Soil Report/exports/ (compiled report, design note, KML and data files); GeoJSON and GeoPackage files go to 11 Exports by default
- To be added: a published soil result with a schema, holding site class, layer parameters, bearing pressures and location, for the programs that today call the soil code directly

**Reads, never edits**

| What | From |
| --- | --- |
| Code pack choice, seismic values, construction type and the list of ground motion records in 02 Project Settings/project-settings.json | [SAEngine Codes](https://github.com/Prince-Khan-workspace/saengine-codes) |
| Building outline, height and floor areas in 06 BIM/bim.json, for the site map and the planning check | [SAEngine 3D BIM](https://github.com/Prince-Khan-workspace/saengine-bim) |
| Grid and members in 05 Floor Plan/floor-plan.json, to fit the grid to the plot and find members outside it | [SAEngine Floor Plan](https://github.com/Prince-Khan-workspace/saengine-floorplan) |
| Code pack tables, units and the soil report data model | [SAEngine Core](https://github.com/Prince-Khan-workspace/saengine-core) |

## The work, in order

1. Move report.clauses and the four FEM modules listed above into the shared core, which clears all ten wrong-way imports of this program.
2. Split the soil package: profile, site class, bearing, settlement, pile parameters, special soils, chemistry and similar modules that Substructure, Plumbing or the project settings call go to [SAEngine Core](https://github.com/Prince-Khan-workspace/saengine-core). Import, laboratory, liquefaction, site response, investigation and reporting stay here.
3. Move gis.crs, gis.towns, gis.hazard_lookup and the plot geometry into the core, because the settings model, Codes and Substructure also use them. Give FEM and BOQ, which import gis.terrain, the terrain through the core or a published result.
4. Define the published soil result and its format version, and change its readers to use it instead of importing soil.report. Replace the map's Apply to Project Settings action with a published location suggestion that Codes reads and applies.
5. Move the helpers that 26 files in six other contributions import from this one (SVG drawing, number and unit fields, map settings, plot and location requests) into [SAEngine Shell](https://github.com/Prince-Khan-workspace/saengine-shell). The MEP editors hold 19 of those files.
6. Take the terrain import and cut and fill form out of the shared Office Tools editor, then move the contribution with its file history.
7. Build a Soil installer from released versions of [SAEngine Core](https://github.com/Prince-Khan-workspace/saengine-core) and [SAEngine Shell](https://github.com/Prince-Khan-workspace/saengine-shell), and record its size, memory use and start time, since Soil is one of the two pilot programs.

## Done when

- [ ] The program installs, opens a project and edits the soil report on a computer with no other SAEngine program installed.
- [ ] The import check reports no import from soil code into another program, and the soil and GIS tests pass in this repository.
- [ ] The Sample Frame project gives the same site class, bearing table and settlements as the single app.
- [ ] With Codes open on the same project, a changed borehole updates the site class shown there without restarting either program.

## What has to be untangled first

10 imports in this program's code reach into another program today.

| With | Imports | Repair |
| --- | ---: | --- |
| [SAEngine Drawings](https://github.com/Prince-Khan-workspace/saengine-drawings) (report.clauses) | 6 | Six soil feature modules import the clause reference helper. Move report/clauses.py into [SAEngine Core](https://github.com/Prince-Khan-workspace/saengine-core), next to codes/citations.py, and replace its fallback import of report.build with a plain read of the project settings. |
| [SAEngine FEM](https://github.com/Prince-Khan-workspace/saengine-fem) (fem.spectra, fem.spectral_hazard, fem.records, fem.spectral_matching) | 4 | Move the code spectrum functions, the acceleration record reader and the spectral matching into the structural calculations of [SAEngine Core](https://github.com/Prince-Khan-workspace/saengine-core), so Soil and FEM both import them from there. |

<details>
<summary>Code that moves in</summary>

| Path in the single app | What |
| --- | --- |
| [`python/src/saengine/soil`](https://github.com/Prince-Khan-workspace/saengine/tree/beta/python/src/saengine/soil) | Borehole import and export, laboratory reduction, investigation checks, liquefaction, site response and the computed report. The calculations that Substructure, Plumbing and Codes also call go to [SAEngine Core](https://github.com/Prince-Khan-workspace/saengine-core) first. |
| [`python/src/saengine/gis`](https://github.com/Prince-Khan-workspace/saengine/tree/beta/python/src/saengine/gis) | Site map data, plot, planning check, terrain and GIS file exchange. Coordinate systems, towns, hazard lookup and the parts of the plot and terrain code that other programs call go to [SAEngine Core](https://github.com/Prince-Khan-workspace/saengine-core) first. |
| [`python/src/saengine/features/soil.py`](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/features/soil.py) | Ribbon functions for field records and borehole checks |
| `python/src/saengine/features/soil_*.py` | Ribbon functions for tests, bearing, earth pressure, seismic, site, profile, report and design |
| [`python/src/saengine/features/studies_site.py`](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/features/studies_site.py) | Ribbon functions for terrain surfaces, contours, and cut and fill. They write the terrain file of this program; the import check counts the file under FEM today. |
| [`python/src/saengine/features/_soil_feature_catalog.py`](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/src/saengine/features/_soil_feature_catalog.py) | Titles and help of the soil ribbon buttons |
| [`workbench/src/vs/workbench/contrib/saengineSoil`](https://github.com/Prince-Khan-workspace/saengine/tree/beta/workbench/src/vs/workbench/contrib/saengineSoil) | Soil report editor, log sheet, strata view, map view and data panels. The helpers that other editors import from it go to [SAEngine Shell](https://github.com/Prince-Khan-workspace/saengine-shell) first. |
| [`workbench/src/vs/workbench/contrib/saengineOffice`](https://github.com/Prince-Khan-workspace/saengine/tree/beta/workbench/src/vs/workbench/contrib/saengineOffice) | Only the terrain import and the cut and fill form of the Site and Environment tab |
| `python/tests/test_soil*.py` | Tests of the soil calculations, import, laboratory, stratigraphy and site response |
| `python/tests/test_gis_*.py` | Tests of the map, plot, planning and GIS exchange code |
| [`python/tests/features_known_answers/test_soil.py`](https://github.com/Prince-Khan-workspace/saengine/blob/beta/python/tests/features_known_answers/test_soil.py) | Known-answer tests of the soil tools |
| [`docs/manual/01-soil-report.md`](https://github.com/Prince-Khan-workspace/saengine/blob/beta/docs/manual/01-soil-report.md) | User manual chapter |

</details>

## Not here

- Footing, mat, pile and retaining wall design: in [SAEngine Substructure](https://github.com/Prince-Khan-workspace/saengine-substructure)
- Choice of code pack, seismic and wind settings: in [SAEngine Codes](https://github.com/Prince-Khan-workspace/saengine-codes)
- Soil springs in the analysis model: in [SAEngine FEM](https://github.com/Prince-Khan-workspace/saengine-fem)
- Earthwork quantities in the bill: in [SAEngine BOQ](https://github.com/Prince-Khan-workspace/saengine-boq)

## The suite

| | |
| --- | --- |
| Shared | [Core](https://github.com/Prince-Khan-workspace/saengine-core) · [Shell](https://github.com/Prince-Khan-workspace/saengine-shell) |
| Hub | [Hub](https://github.com/Prince-Khan-workspace/saengine-hub) |
| Setup | **Soil** · [Codes](https://github.com/Prince-Khan-workspace/saengine-codes) · [Libraries](https://github.com/Prince-Khan-workspace/saengine-libraries) |
| Modeling | [Floor Plan](https://github.com/Prince-Khan-workspace/saengine-floorplan) · [3D BIM](https://github.com/Prince-Khan-workspace/saengine-bim) |
| MEP | [Plumbing](https://github.com/Prince-Khan-workspace/saengine-plumbing) · [HVAC](https://github.com/Prince-Khan-workspace/saengine-hvac) · [Electrical](https://github.com/Prince-Khan-workspace/saengine-electrical) · [Fire](https://github.com/Prince-Khan-workspace/saengine-fire) · [Coordination](https://github.com/Prince-Khan-workspace/saengine-coordination) |
| Analysis | [FEM](https://github.com/Prince-Khan-workspace/saengine-fem) · [Substructure](https://github.com/Prince-Khan-workspace/saengine-substructure) |
| Deliverables | [BOQ](https://github.com/Prince-Khan-workspace/saengine-boq) · [Drawings](https://github.com/Prince-Khan-workspace/saengine-drawings) |

The programs install and run separately. They work on the same project folder.

## Licence

AGPL-3.0. See [LICENSE](LICENSE).
