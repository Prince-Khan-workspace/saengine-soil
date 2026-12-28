# SAEngine: Structural Analysis Engine
# Copyright (C) 2026 SAEngine contributors
# SPDX-License-Identifier: AGPL-3.0-only
"""Soil's JSON-RPC methods (registered by :mod:`saengine.rpc.host`):

- ``soil/location`` ``{soilText, bimText?, settingsText?, projectRoot?}`` -> the site, boreholes and building
  outline in WGS 84 with the nearest the default pack (BNBC) town (``saengine.gis.site``)
- ``soil/plotCheck`` ``{soilText, floorPlanText, objectsText?}`` -> the plot and its buildable
  envelope in project mm and the floor plan's members outside them (``saengine.geo.plot``)
- ``soil/gisExport`` ``{projectRoot, format: geojson|gpkg, outPath}`` -> ``{path, counts,
  problems}``; ``soil/gisImport`` ``{path, soilText?}`` -> ``{soilText, added, updated, ...}``
- ``soil/qgisProgram`` ``{}`` -> an installed QGIS launcher's path or null;
  ``soil/qgisCommand`` ``{program, filePath}`` -> the arguments that open the file in it
- ``soil/report`` ``{soilText, settingsText?, projectRoot?}`` -> everything computed from the soil report
- ``soil/siteResponse`` ``{soilText, settingsText?, projectRoot?, borehole?, curveSet?,
  bedrockVs?, bedrockUnitWeight?, motionSource?, maxIterations?, syntheticCount?}`` ->
  equivalent-linear 1D site response spectra, amplification and profiles
- ``soil/allowableBearing`` ``{soilText, settingsText?, x, y, foundingLevel, b, l,
  projectRoot?}`` -> qa [kPa]
  of a footing (lengths in mm)
- ``soil/import`` ``{path, soilText?}`` -> the soil report with a CSV or Excel file's boreholes
- ``soil/template`` ``{path}`` -> writes the borehole import template
- ``soil/settlement`` ``{soilText, borehole, b, l, df, q}`` -> a footing's settlement
- ``soil/sources`` ``{soilText?, settingsText?, projectRoot?}`` -> where the site class and qa come from
- ``soil/analysis``, ``soil/bearingCheck``, ``soil/settlementCheck``, ``soil/characteristicBearing``,
  ``soil/earthPressure``, ``soil/plotPlanning``, ``soil/sourcesCheck`` ``{projectRoot, ...}`` -> the
  data panels of the Soil ribbon, read from the project's files. Missing or wrong inputs answer
  with ``problems`` or ``notes``, not with an error
- ``office/terrainImport`` ``{projectRoot, path, units?, crs?, datum?, platform?}``,
  ``office/terrainRecompute`` ``{projectRoot, platform?}`` and ``office/terrainMesh``
  ``{projectRoot}`` (:mod:`saengine.gis.terrain`; worker)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from saengine.jsonable import finite


def _first_line(error: BaseException) -> str:
    text = str(error).strip()
    return text.splitlines()[0] if text else type(error).__name__


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return None


def soil_report(soil_text: str, settings_text: str | None = None) -> dict[str, Any]:
    """Everything computed from the soil report (see ``saengine.soil.soil_report``), with the
    site class of the settings resolved as the analysis uses it."""
    from saengine.library.settings import resolve_settings_text
    from saengine.soil import soil_report as compute

    return compute(soil_text, resolve_settings_text(settings_text, soil_text))


def soil_site_response(
    soil_text: str,
    settings_text: str | None = None,
    project_root: str | None = None,
    borehole: str | None = None,
    curve_set: str | None = None,
    bedrock_vs: float | None = None,
    bedrock_unit_weight: float | None = None,
    motion_source: str = "auto",
    max_iterations: int | None = None,
    synthetic_count: int | None = None,
) -> dict[str, Any]:
    """Equivalent-linear 1D site response (see ``saengine.soil.site_response.run_site_response``)."""
    from saengine.library.settings import resolve_settings_text
    from saengine.soil.site_response import run_site_response

    return run_site_response(
        soil_text,
        resolve_settings_text(settings_text, soil_text),
        project_root=project_root,
        borehole=borehole,
        curve_set=curve_set,
        bedrock_vs=bedrock_vs,
        bedrock_unit_weight=bedrock_unit_weight,
        motion_source=motion_source,
        max_iterations=max_iterations,
        synthetic_count=synthetic_count,
    )


def allowable_bearing(
    soil_text: str,
    settings_text: str | None,
    x_mm: float,
    y_mm: float,
    founding_level_mm: float,
    b_mm: float,
    l_mm: float,
) -> dict[str, Any]:
    """Net allowable bearing pressure of a footing (see ``saengine.soil.allowable_bearing``)."""
    from saengine.soil import allowable_bearing as compute

    return compute(soil_text, settings_text, x_mm, y_mm, founding_level_mm, b_mm, l_mm)


def import_soil(path: str, soil_text: str | None = None) -> dict[str, Any]:
    """The soil report with the boreholes of a CSV or Excel file merged in:
    ``{"text", "notes"}`` or ``{"problems"}``."""
    from saengine.soil import import_soil as read

    return read(path, soil_text)


def export_soil(path: str, soil_text: str) -> dict[str, Any]:
    """Writes the soil report's boreholes as AGS4 (.ags) or DIGGS (.xml): ``{"path",
    "notes"}`` or ``{"problems"}`` (alpha 9 L8)."""
    from saengine.soil import export_soil as write

    return write(path, soil_text)


def soil_template(path: str) -> dict[str, Any]:
    """Writes the borehole import template (.csv or .xlsx): ``{"path"}`` or ``{"problems"}``."""
    from saengine.soil import soil_template as write

    return write(path)


def soil_settlement(
    soil_text: str, borehole: str, b_mm: float, l_mm: float, df_mm: float, q_kpa: float
) -> dict[str, Any]:
    """Settlement of a footing at a borehole under a net pressure."""
    from saengine.soil import footing_settlement

    return footing_settlement(soil_text, borehole, b_mm, l_mm, df_mm, q_kpa)


def soil_sources(soil_text: str | None, settings_text: str | None = None) -> dict[str, Any]:
    """Where the site class and the allowable bearing pressure come from, for Project Settings.

    Returns ``{"site", "soil", "bearing"}``: ``site`` the info of ``resolve_site_class`` (the
    class the analysis uses and its source), ``soil`` the soil report's own class
    (``soil_site_class``), ``bearing`` ``{"source": "override" | "soilReport" | "none",
    "override", "boreholes", "note"}``.
    """
    from pydantic import ValidationError

    from saengine.library.settings import (
        ProjectSettings,
        default_project_settings,
        resolve_site_class,
        soil_site_class,
    )

    try:
        settings = (
            ProjectSettings.model_validate_json(settings_text)
            if settings_text
            else default_project_settings()
        )
    except ValidationError:
        settings = default_project_settings()
    _, site = resolve_site_class(settings, soil_text)
    soil = site["soil"] if site["soil"] is not None else soil_site_class(soil_text, settings)
    boreholes = soil.get("boreholes", 0)
    override = settings.foundation.allowableBearing
    if override:
        source = "override"
        note = f"qa = {override:g} kPa, the override, for every footing."
    elif boreholes:
        source = "soilReport"
        note = (
            "qa per footing from 1 Soil Report: the lowest of the boreholes within 10 m (else "
            "the nearest), at the footing's founding level, B and L."
        )
    else:
        source = "none"
        note = "No qa: the footings are designed without the bearing check."
    return {
        "site": site,
        "soil": soil,
        "bearing": {
            "source": source,
            "override": override,
            "boreholes": boreholes,
            "note": note,
            "levels": _ground_levels(soil_text, settings.foundation.groundLevel)
            if source == "soilReport"
            else None,
        },
    }


def _ground_levels(soil_text: str | None, finished: float) -> str | None:
    """A note when Project Settings → Foundation's ground level differs (by more than 100 mm)
    from the ground of a borehole: qa is net of the overburden below the borehole's ground."""
    from saengine.ground.report import parse

    report = parse(soil_text or "")
    if isinstance(report, list):
        return None
    differ = [
        f"{bh.id} {report.ground_level(bh) / 1e3:+.2f} m"
        for bh in report.boreholes
        if abs(report.ground_level(bh) - finished) > 100
    ]
    if not differ:
        return None
    return (
        f"The finished ground ({finished / 1e3:+.2f} m) differs from the ground of "
        + ", ".join(differ)
        + ": qa is net of the overburden below each borehole's ground, so fill above it is "
        "taken as a load and a cut is flagged in the footing's notes."
    )


def soil_location(
    soil_text: str | None, bim_text: str | None = None, settings_text: str | None = None
) -> dict[str, Any]:
    """Where the site, the boreholes and the building are (``saengine.gis.site.soil_location``)."""
    from saengine.gis.site import soil_location as locate

    return locate(soil_text, bim_text, settings_text)


def plot_check(
    soil_text: str | None, floor_plan_text: str | None, objects_text: str | None = None
) -> dict[str, Any]:
    """The plot and its buildable envelope in project mm, and the floor plan's members outside
    them (``saengine.geo.plot.encroachments``): ``{plot, envelope, warnings, problems}``."""
    from saengine.geo.plot import encroachments
    from saengine.ground.report import parse

    report = parse(soil_text or "")
    if isinstance(report, list):
        return {"plot": None, "envelope": None, "warnings": [], "problems": report}
    return encroachments(report.site, floor_plan_text, objects_text)


def gis_export(project_root: str, format: str, out_path: str) -> dict[str, Any]:
    """The site, boreholes and building outline as GeoJSON or GeoPackage (WGS 84)."""
    from saengine.gis.site import gis_export as export

    return export(project_root, format, out_path)


def gis_import(path: str, soil_text: str | None = None) -> dict[str, Any]:
    """The soil report with a GeoJSON or GeoPackage file's boreholes and boundary merged in."""
    from saengine.gis.site import gis_import as read

    try:
        return read(path, soil_text)
    except (OSError, ValueError) as error:
        return {"problems": [str(error) or type(error).__name__]}


def qgis_program() -> str | None:
    """The launcher of an installed QGIS, or None (QGIS is not bundled)."""
    from saengine.gis.site import qgis_program as find

    return find()


def qgis_command(program: str, file_path: str) -> list[str] | dict[str, Any]:
    """The program and arguments that open ``file_path`` in QGIS (a .bat launcher through
    cmd.exe, its last argument to pass verbatim), or ``{problems}`` for a path cmd.exe would
    interpret."""
    from saengine.gis.site import qgis_command as command

    try:
        return command(program, file_path)
    except ValueError as error:
        return {"problems": [str(error)]}


def soil_analysis(project_root: str) -> dict[str, Any]:
    """Full soil report analysis (boreholes, SPT, lab, bearing, liquefaction, chemistry, investigation)."""
    from saengine.ground.report import soil_report

    root = Path(project_root)
    soil_text = _read_text(root / "01 Soil Report/soil-report.json")
    if not soil_text:
        return {
            "boreholes": [],
            "investigation": {
                "checks": [],
                "notes": ["01 Soil Report/soil-report.json not found."],
            },
            "chemistry": {"samples": [], "concrete": None},
            "stratigraphy": {"units": [], "boreholes": [], "fences": [], "notes": []},
            "siteClass": {"class": None, "boreholes": 0, "label": "None", "note": ""},
            "notes": ["01 Soil Report/soil-report.json not found."],
            "warnings": [],
            "problems": [],
        }
    settings_text = _read_text(root / "02 Project Settings/project-settings.json")
    try:
        res = soil_report(soil_text, settings_text)
        return finite(res)
    except Exception as error:  # noqa: BLE001
        return {"boreholes": [], "notes": [], "problems": [_first_line(error)]}


def soil_bearing_check(
    project_root: str,
    *,
    x: float = 0.0,
    y: float = 0.0,
    founding_level: float = -1500.0,
    b: float = 2000.0,
    l: float = 2000.0,
) -> dict[str, Any]:
    """Net allowable bearing pressure of a spread footing from the project's soil report."""
    from saengine.ground.report import allowable_bearing

    root = Path(project_root)
    soil_text = _read_text(root / "01 Soil Report/soil-report.json") or "{}"
    settings_text = _read_text(root / "02 Project Settings/project-settings.json")
    try:
        res = allowable_bearing(
            soil_text,
            settings_text,
            float(x),
            float(y),
            float(founding_level),
            float(b),
            float(l),
        )
        return finite(res)
    except Exception as error:  # noqa: BLE001
        return {"qa_kpa": None, "notes": [], "problems": [_first_line(error)]}


def soil_settlement_check(
    project_root: str,
    *,
    borehole: str | None = None,
    b: float = 2000.0,
    l: float = 2000.0,
    df: float = 1500.0,
    q: float = 150.0,
    foundation: str = "isolated",
) -> dict[str, Any]:
    """Immediate + consolidation settlement check for a footing at a borehole."""
    from saengine.ground.report import footing_settlement, parse_boreholes

    root = Path(project_root)
    soil_text = _read_text(root / "01 Soil Report/soil-report.json") or "{}"
    try:
        parsed, _probs, _skipped = parse_boreholes(soil_text)
        bh_ids = [bh.id for bh in parsed.boreholes] if parsed else []
        target = borehole if borehole and borehole in bh_ids else (bh_ids[0] if bh_ids else None)
        if not target:
            return {
                "borehole": None,
                "availableBoreholes": [],
                "notes": ["Add at least one borehole to 01 Soil Report to compute settlement."],
                "problems": [],
            }
        res = footing_settlement(
            soil_text,
            target,
            float(b),
            float(l),
            float(df),
            float(q),
            foundation if foundation in ("isolated", "raft") else "isolated",
        )
        return finite(
            {
                **res,
                "borehole": target,
                "availableBoreholes": bh_ids,
                "problems": list(res.get("problems") or []),
            }
        )
    except Exception as error:  # noqa: BLE001
        return {"borehole": borehole, "availableBoreholes": [], "problems": [_first_line(error)]}


def soil_characteristic_bearing(
    project_root: str,
    *,
    borehole: str | None = None,
    fak: float = 150.0,
    b: float = 2.0,
    l: float = 2.0,
    df: float = 1.5,
    q: float = 150.0,
) -> dict[str, Any]:
    """Width/depth-corrected characteristic bearing value and layerwise settlement (code pack dependent)."""
    from saengine.codes.report_clauses import in_force
    from saengine.ground import characteristic_bearing as cb
    from saengine.ground.profile import Profile
    from saengine.ground.report import parse_boreholes

    root = Path(project_root)
    soil_text = _read_text(root / "01 Soil Report/soil-report.json") or "{}"
    notes: list[str] = []
    problems: list[str] = []
    try:
        with in_force(root) as pack_problems:
            problems.extend(pack_problems)
            corr = cb.corrected(float(fak), float(b), float(df))
            fa_kpa: float | None = None
            corr_note = (
                "The active code pack has no width/depth characteristic bearing correction rule."
            )
            if corr is not None:
                fa_kpa, corr_note = corr
            notes.append(corr_note)

            parsed, parse_probs, _skipped = parse_boreholes(soil_text)
            problems.extend(parse_probs)
            bh_ids = [bh.id for bh in parsed.boreholes] if parsed else []
            target = (
                borehole if borehole and borehole in bh_ids else (bh_ids[0] if bh_ids else None)
            )

            layerwise: dict[str, Any] | None = None
            if cb.settlement_rule() is None:
                notes.append("The active code pack has no layerwise settlement rule.")
            elif parsed is not None and target is not None:
                bh = next((h for h in parsed.boreholes if h.id == target), None)
                if bh is not None:
                    profile = Profile(parsed, bh)
                    layerwise = cb.layerwise_settlement(
                        profile, float(b), float(l), float(df), float(q)
                    )
                    notes.extend(layerwise.get("notes") or [])
            return finite(
                {
                    "borehole": target,
                    "availableBoreholes": bh_ids,
                    "fakKpa": float(fak),
                    "faKpa": round(fa_kpa, 2) if fa_kpa is not None else None,
                    "correctionNote": corr_note,
                    "layerwise": layerwise,
                    "notes": notes,
                    "problems": problems,
                }
            )
    except Exception as error:  # noqa: BLE001
        return {"faKpa": None, "layerwise": None, "notes": notes, "problems": [_first_line(error)]}


def soil_earth_pressure(
    project_root: str,
    *,
    borehole: str | None = None,
    depth_m: float = 6.0,
    surcharge_kpa: float = 10.0,
    water_table_m: float | None = None,
    phi_deg: float = 30.0,
    gamma: float = 18.0,
    kh: float = 0.0,
    beta_deg: float = 0.0,
    delta_deg: float = 0.0,
) -> dict[str, Any]:
    """Lateral earth pressure coefficients (Rankine, Jaky, Coulomb, Mononobe-Okabe) and depth profile."""
    from saengine.ground import earth_pressure as soil_ep
    from saengine.ground import lateral_pressure as sub_ep
    from saengine.ground.profile import Profile
    from saengine.ground.report import parse_boreholes

    root = Path(project_root)
    soil_text = _read_text(root / "01 Soil Report/soil-report.json") or "{}"
    notes: list[str] = []
    problems: list[str] = []
    try:
        phi = max(1.0, min(55.0, float(phi_deg)))
        beta = max(0.0, min(phi - 0.1, float(beta_deg)))
        delta = max(0.0, min(phi, float(delta_deg)))
        kh_val = max(0.0, float(kh))
        depth = max(0.5, float(depth_m))
        q = max(0.0, float(surcharge_kpa))

        ka_rank = soil_ep.rankine_active(phi)
        kp_rank = soil_ep.rankine_passive(phi)
        k0 = sub_ep.k0_jaky(phi)
        ka_slope = sub_ep.ka_rankine(phi, beta)
        kp_slope = sub_ep.kp_rankine(phi, beta)
        ka_coul = sub_ep.ka_coulomb(phi, delta, beta)
        kp_coul = sub_ep.kp_coulomb(phi, delta)
        kae_mo = sub_ep.kae_mononobe_okabe(phi, kh_val, 0.0, delta, beta) if kh_val > 0 else ka_coul

        parsed, parse_probs, _skipped = parse_boreholes(soil_text)
        problems.extend(parse_probs)
        profiles: list[Profile] = []
        bh_ids: list[str] = []
        if parsed and parsed.boreholes:
            bh_ids = [b.id for b in parsed.boreholes]
            chosen = (
                [b for b in parsed.boreholes if b.id == borehole] if borehole else parsed.boreholes
            )
            if not chosen:
                chosen = parsed.boreholes
            profiles = [Profile(parsed, b) for b in chosen]

        wt = float(water_table_m) if water_table_m is not None and water_table_m >= 0 else None
        if profiles:
            soil_col = sub_ep.soil_column(
                profiles,
                float(profiles[0].borehole.x),
                float(profiles[0].borehole.y),
                water_table=wt,
                surcharge=q,
            )
            bh_used = profiles[0].id
        else:
            soil_col = sub_ep.soil_column(
                [],
                0.0,
                0.0,
                water_table=wt,
                surcharge=q,
                override={"phi": phi, "gamma": float(gamma), "c": 0.0},
            )
            bh_used = "Entered parameters"
            notes.append("No boreholes in 01 Soil Report: using entered φ' and γ parameters.")

        steps = 8
        profile_rows: list[dict[str, Any]] = []
        for i in range(steps + 1):
            z = round(depth * i / steps, 2)
            pa = soil_col.pressure(z, "active", water=True)
            p0 = soil_col.pressure(z, "atRest", water=True)
            pp = soil_col.pressure(z, "passive", water=True)
            profile_rows.append(
                {
                    "z": z,
                    # total vertical stress and pore pressure from the column itself
                    # (pressure() returns K, soil, surcharge, water and total only)
                    "sigmaV": round(soil_col.sigma_v(z), 2),
                    "u": round(soil_col.u(z), 2),
                    "active": round(pa.get("total", 0.0), 2),
                    "atRest": round(p0.get("total", 0.0), 2),
                    "passive": round(pp.get("total", 0.0), 2),
                }
            )

        seis_inc = (
            sub_ep.seismic_increment(soil_col, depth, kh_val, yielding=True, beta=beta, delta=delta)
            if kh_val > 0
            else None
        )
        return finite(
            {
                "borehole": bh_used,
                "availableBoreholes": bh_ids,
                "source": soil_col.source,
                "coefficients": {
                    "k0Jaky": round(k0, 4),
                    "kaRankine": round(ka_rank, 4),
                    "kpRankine": round(kp_rank, 4),
                    "kaRankineSloped": round(ka_slope, 4),
                    "kpRankineSloped": round(kp_slope, 4),
                    "kaCoulomb": round(ka_coul, 4),
                    "kpCoulomb": round(kp_coul, 4),
                    "kaeMononobeOkabe": round(kae_mo, 4),
                },
                "profile": profile_rows,
                "seismic": seis_inc,
                "notes": notes,
                "problems": problems,
            }
        )
    except Exception as error:  # noqa: BLE001
        return {"coefficients": {}, "profile": [], "notes": notes, "problems": [_first_line(error)]}


def soil_plot_planning(project_root: str) -> dict[str, Any]:
    """Combined site location, plot/setback encroachment check, and FAR/MGC planning compliance."""
    from saengine.geo import planning, plot
    from saengine.gis import site
    from saengine.ground.report import parse

    root = Path(project_root)
    soil_text = _read_text(root / "01 Soil Report/soil-report.json")
    bim_text = _read_text(root / "06 BIM/bim.json")
    settings_text = _read_text(root / "02 Project Settings/project-settings.json")
    fp_text = _read_text(root / "05 Floor Plan/floor-plan.json")
    obj_text = _read_text(root / "04 Objects/objects.json")

    notes: list[str] = []
    problems: list[str] = []
    try:
        loc = site.soil_location(soil_text, bim_text, settings_text)
        report = parse(soil_text or "{}")
        plot_res: dict[str, Any] | None = None
        plan_res: dict[str, Any] | None = None
        if isinstance(report, list):
            problems.extend(report)
        else:
            plot_res = plot.encroachments(report.site, fp_text, obj_text)
            plan_res = planning.check(report.site, bim_text, settings_text)
            if plot_res and plot_res.get("notes"):
                notes.extend(plot_res["notes"])
            if plan_res and plan_res.get("notes"):
                notes.extend(plan_res["notes"])
        return finite(
            {
                "location": loc,
                "plot": plot_res,
                "planning": plan_res,
                "notes": notes,
                "problems": problems,
            }
        )
    except Exception as error:  # noqa: BLE001
        return {
            "location": None,
            "plot": None,
            "planning": None,
            "notes": notes,
            "problems": [_first_line(error)],
        }


def soil_sources_check(project_root: str) -> dict[str, Any]:
    """Where active site class and allowable bearing pressure come from (soil report vs overrides)."""
    root = Path(project_root)
    soil_text = _read_text(root / "01 Soil Report/soil-report.json")
    settings_text = _read_text(root / "02 Project Settings/project-settings.json")
    try:
        return finite(soil_sources(soil_text, settings_text))
    except Exception as error:  # noqa: BLE001
        return {"problems": [_first_line(error)]}


def terrain_import(args: dict[str, Any]) -> dict[str, Any]:
    """The project's terrain from a survey file (``projectRoot``, ``path``, ``units``, ``crs``,
    ``datum``, ``platform``)."""
    from saengine.gis.terrain import import_survey

    return import_survey(
        args["projectRoot"],
        args["path"],
        args.get("units") or "m",
        args.get("crs"),
        args.get("datum"),
        args.get("platform"),
    )


def terrain_recompute(args: dict[str, Any]) -> dict[str, Any]:
    """The terrain worked out again from its survey points (``projectRoot``, ``platform``)."""
    from saengine.gis.terrain import recompute

    return recompute(args["projectRoot"], args.get("platform"))


def terrain_mesh(args: dict[str, Any]) -> dict[str, Any]:
    """The terrain's surface for the 3D view (``projectRoot``)."""
    from saengine.gis.terrain import mesh

    return mesh(args["projectRoot"])


def _import_soil() -> None:
    """The soil results' modules, imported on the server's thread before a worker runs them."""
    import saengine.ground.report
    import saengine.ground.stratigraphy  # noqa: F401


def register(server: Any) -> None:
    """Adds Soil's methods to the server."""
    # Here and not above: rpc.handlers takes the functions above from this file, and a program
    # that only calls those (the command line, Run All) must not load the server.
    from saengine.rpc.host import _in_worker, _plain

    # The soil results take seconds for a few boreholes (the bearing table's settlement
    # bisections): in a worker, so the map's location (soil/location) and the other quick
    # requests do not wait behind them (walkthrough 3, SO-4). The modules are imported on the
    # server's thread first, as for the substructure.
    @_in_worker
    def _soil_report_worker(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return soil_report(args["soilText"], args.get("settingsText"))

    @server.feature("soil/report")
    async def _soil_report(params: Any) -> dict[str, Any]:
        _import_soil()
        return await _soil_report_worker(params)

    @_in_worker
    def _soil_site_response_worker(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return soil_site_response(
            args["soilText"],
            args.get("settingsText"),
            project_root=args.get("projectRoot"),
            borehole=args.get("borehole"),
            curve_set=args.get("curveSet"),
            bedrock_vs=args.get("bedrockVs"),
            bedrock_unit_weight=args.get("bedrockUnitWeight"),
            motion_source=args.get("motionSource") or "auto",
            max_iterations=args.get("maxIterations"),
            synthetic_count=args.get("syntheticCount"),
        )

    @server.feature("soil/siteResponse")
    async def _soil_site_response(params: Any) -> dict[str, Any]:
        _import_soil()
        return await _soil_site_response_worker(params)

    @_in_worker
    def _soil_allowable_bearing_worker(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return allowable_bearing(
            args["soilText"],
            args.get("settingsText"),
            args["x"],
            args["y"],
            args["foundingLevel"],
            args["b"],
            args["l"],
        )

    @server.feature("soil/allowableBearing")
    async def _soil_allowable_bearing(params: Any) -> dict[str, Any]:
        _import_soil()
        return await _soil_allowable_bearing_worker(params)

    @server.feature("soil/import")
    def _soil_import(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return import_soil(args["path"], args.get("soilText"))

    @server.feature("soil/template")
    def _soil_template(params: Any) -> dict[str, Any]:
        return soil_template(_plain(params)["path"])

    @server.feature("soil/export")  # Alpha 9 L8: AGS4 or DIGGS
    def _soil_export(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return export_soil(args["path"], args["soilText"])

    @server.feature("soil/settlement")
    def _soil_settlement(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return soil_settlement(
            args["soilText"], args["borehole"], args["b"], args["l"], args["df"], args["q"]
        )

    @server.feature("soil/sources")
    def _soil_sources(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return soil_sources(args.get("soilText"), args.get("settingsText"))

    @server.feature("soil/location")
    @_in_worker
    def _soil_location(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return soil_location(args.get("soilText"), args.get("bimText"), args.get("settingsText"))

    @server.feature("soil/plotCheck")
    @_in_worker
    def _soil_plot_check(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return plot_check(args.get("soilText"), args.get("floorPlanText"), args.get("objectsText"))

    @server.feature("soil/gisExport")
    @_in_worker
    def _soil_gis_export(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return gis_export(args["projectRoot"], args["format"], args["outPath"])

    @server.feature("soil/gisImport")
    @_in_worker
    def _soil_gis_import(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return gis_import(args["path"], args.get("soilText"))

    @server.feature("soil/qgisProgram")
    @_in_worker
    def _soil_qgis_program(params: Any) -> str | None:
        return qgis_program()

    @server.feature("soil/qgisCommand")
    def _soil_qgis_command(params: Any) -> list[str] | dict[str, Any]:
        args = _plain(params)
        return qgis_command(args["program"], args["filePath"])

    @server.feature("soil/analysis")
    async def _soil_analysis(params: Any) -> dict[str, Any]:
        _import_soil()
        return await _in_worker(lambda p: soil_analysis(_plain(p)["projectRoot"]))(params)

    @server.feature("soil/bearingCheck")
    async def _soil_bearing_check(params: Any) -> dict[str, Any]:
        _import_soil()

        def run(p: Any) -> dict[str, Any]:
            args = _plain(p)
            return soil_bearing_check(
                args["projectRoot"],
                x=float(args.get("x") or 0.0),
                y=float(args.get("y") or 0.0),
                founding_level=float(
                    args.get("foundingLevel") if args.get("foundingLevel") is not None else -1500.0
                ),
                b=float(args.get("b") or 2000.0),
                l=float(args.get("l") or 2000.0),
            )

        return await _in_worker(run)(params)

    @server.feature("soil/settlementCheck")
    async def _soil_settlement_check(params: Any) -> dict[str, Any]:
        _import_soil()

        def run(p: Any) -> dict[str, Any]:
            args = _plain(p)
            return soil_settlement_check(
                args["projectRoot"],
                borehole=args.get("borehole"),
                b=float(args.get("b") or 2000.0),
                l=float(args.get("l") or 2000.0),
                df=float(args.get("df") if args.get("df") is not None else 1500.0),
                q=float(args.get("q") or 150.0),
                foundation=str(args.get("foundation") or "isolated"),
            )

        return await _in_worker(run)(params)

    @server.feature("soil/characteristicBearing")
    async def _soil_characteristic_bearing(params: Any) -> dict[str, Any]:
        _import_soil()

        def run(p: Any) -> dict[str, Any]:
            args = _plain(p)
            return soil_characteristic_bearing(
                args["projectRoot"],
                borehole=args.get("borehole"),
                fak=float(args.get("fak") or 150.0),
                b=float(args.get("b") or 2.0),
                l=float(args.get("l") or 2.0),
                df=float(args.get("df") if args.get("df") is not None else 1.5),
                q=float(args.get("q") or 150.0),
            )

        return await _in_worker(run)(params)

    @server.feature("soil/earthPressure")
    def _soil_earth_pressure(params: Any) -> dict[str, Any]:
        args = _plain(params)
        return soil_earth_pressure(
            args["projectRoot"],
            borehole=args.get("borehole"),
            depth_m=float(args.get("depthM") or 6.0),
            surcharge_kpa=float(
                args.get("surchargeKpa") if args.get("surchargeKpa") is not None else 10.0
            ),
            water_table_m=args.get("waterTableM"),
            phi_deg=float(args.get("phiDeg") or 30.0),
            gamma=float(args.get("gamma") or 18.0),
            kh=float(args.get("kh") or 0.0),
            beta_deg=float(args.get("betaDeg") or 0.0),
            delta_deg=float(args.get("deltaDeg") or 0.0),
        )

    @server.feature("soil/plotPlanning")
    @_in_worker
    def _soil_plot_planning(params: Any) -> dict[str, Any]:
        return soil_plot_planning(_plain(params)["projectRoot"])

    @server.feature("soil/sourcesCheck")
    def _soil_sources_check(params: Any) -> dict[str, Any]:
        return soil_sources_check(_plain(params)["projectRoot"])

    @server.feature("office/terrainImport")
    @_in_worker
    def _terrain_import(params: Any) -> dict[str, Any]:
        return terrain_import(_plain(params))

    @server.feature("office/terrainRecompute")
    @_in_worker
    def _terrain_recompute(params: Any) -> dict[str, Any]:
        return terrain_recompute(_plain(params))

    @server.feature("office/terrainMesh")
    @_in_worker
    def _terrain_mesh(params: Any) -> dict[str, Any]:
        return terrain_mesh(_plain(params))
