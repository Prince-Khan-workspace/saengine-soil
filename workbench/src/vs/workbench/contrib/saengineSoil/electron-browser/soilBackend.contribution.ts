/*---------------------------------------------------------------------------------------------
 *  Copyright (c) SAEngine contributors. All rights reserved.
 *  Licensed under the AGPL-3.0-only license. See LICENSE in the repository root for license information.
 *--------------------------------------------------------------------------------------------*/

import { isAbsolute } from '../../../../base/common/path.js';
import { URI } from '../../../../base/common/uri.js';
import { localize } from '../../../../nls.js';
import { CommandsRegistry } from '../../../../platform/commands/common/commands.js';
import { IConfigurationService } from '../../../../platform/configuration/common/configuration.js';
import { Extensions as ConfigurationExtensions, ConfigurationScope, IConfigurationRegistry } from '../../../../platform/configuration/common/configurationRegistry.js';
import { IFileService } from '../../../../platform/files/common/files.js';
import { Registry } from '../../../../platform/registry/common/platform.js';
import { IFemSolverService, ISoilBearingRequest } from '../../../../platform/saengine/common/femSolver.js';
import { ISaengineProjectService } from '../../../services/saengineProject/common/saengineProject.js';
import { resolvePython } from '../../saengineProject/electron-browser/pythonRuntime.js';
import { MAP_TILE_ATTRIBUTION_SETTING, MAP_TILE_URL_SETTING, QGIS_PROGRAM_SETTING, SOIL_OPEN_IN_QGIS_COMMAND } from '../browser/soilDocument.js';
import { OSM_TILE_URL } from '../browser/soilMap.js';

/*
 * What the Soil Report asks the engine, and the settings of its site map.
 */

Registry.as<IConfigurationRegistry>(ConfigurationExtensions.Configuration).registerConfiguration({
	id: 'saengine',
	title: localize('saengine.configurationTitle', "SAEngine"),
	type: 'object',
	properties: {
		// The map's tiles are fetched from this address: only from this machine's settings, so a
		// received project cannot send the site's position to a server of its choosing.
		[MAP_TILE_URL_SETTING]: {
			type: 'string',
			default: OSM_TILE_URL,
			scope: ConfigurationScope.MACHINE,
			restricted: true,
			markdownDescription: localize('saengine.map.tileUrl', "Address of the map tiles of 1 Soil Report's site map, with `{z}`, `{x}` and `{y}` (for example `https://tile.openstreetmap.org/{z}/{x}/{y}.png`, the default). OpenStreetMap's tiles are © OpenStreetMap contributors (ODbL) and are for light use under its [tile usage policy](https://operations.osmfoundation.org/policies/tiles/): SAEngine shows the attribution, identifies itself and lets the tiles be cached. For heavy use, an office-wide installation or offline work, use your own tile server or a commercial provider and set its address and attribution here. Without a connection the map shows the coordinates and the building outline only."),
		},
		[MAP_TILE_ATTRIBUTION_SETTING]: {
			type: 'string',
			default: '',
			scope: ConfigurationScope.MACHINE,
			markdownDescription: localize('saengine.map.tileAttribution', "The attribution shown on the site map for the tiles of `#saengine.map.tileUrl#` when it is not OpenStreetMap (OpenStreetMap's own attribution is always shown for its tiles)."),
		},
		[QGIS_PROGRAM_SETTING]: {
			type: 'string',
			default: '',
			// A program SAEngine starts: only from this machine's settings.
			scope: ConfigurationScope.MACHINE,
			restricted: true,
			markdownDescription: localize('saengine.qgis.program', "The QGIS that **Open in QGIS** starts (the full path of `qgis-bin.exe`, `qgis-ltr-bin.exe` or an OSGeo4W `qgis.bat`). When empty, an installed QGIS is looked for (the Windows uninstall entries, Program Files and OSGeo4W). QGIS is not part of SAEngine."),
		},
	},
});

/**
 * The soil report's results (`saengine.soil.soil_report`, returned as it is: the editor reads
 * it). Internal: the Soil Report editor calls it by id.
 */
CommandsRegistry.registerCommand('saengine.soil.compute', async (accessor, args: { soilText: string; settingsText?: string }) => {
	const python = resolvePython(accessor);
	// The project folder: the settings' code pack may be one of the project's own.
	return accessor.get(IFemSolverService).soilReport(python, args.soilText, args.settingsText, accessor.get(ISaengineProjectService).project?.root.fsPath);
});

/**
 * Equivalent-linear 1D site response (`saengine.soil.site_response.run_site_response`).
 * Internal: the Soil Report editor calls it by id.
 */
CommandsRegistry.registerCommand('saengine.soil.runSiteResponse', async (accessor, args: {
	readonly soilText: string;
	readonly settingsText?: string;
	readonly borehole?: string;
	readonly curveSet?: string;
	readonly bedrockVs?: number;
	readonly motionSource?: string;
	readonly maxIterations?: number;
}) => {
	const python = resolvePython(accessor);
	return accessor.get(IFemSolverService).engine(python, 'soil/siteResponse', {
		soilText: args.soilText,
		settingsText: args.settingsText,
		borehole: args.borehole,
		curveSet: args.curveSet,
		bedrockVs: args.bedrockVs,
		motionSource: args.motionSource,
		maxIterations: args.maxIterations,
		projectRoot: accessor.get(ISaengineProjectService).project?.root.fsPath,
	});
});

/**
 * Boreholes of a CSV or Excel file merged into the soil report: `{text, problems?}` with the
 * import's remarks (beyond the boreholes added) as `problems`, or `{problems}` when nothing
 * was imported. Internal: the Soil Report editor calls it by id.
 */
CommandsRegistry.registerCommand('saengine.soil.import', async (accessor, args: { path: string; soilText?: string }) => {
	const python = resolvePython(accessor);
	const result = await accessor.get(IFemSolverService).importSoil(python, args.path, args.soilText);
	if (!result.text) {
		return { problems: result.problems ?? [] };
	}
	const remarks = (result.notes ?? []).filter(note => !/: added \(/.test(note));
	return { text: result.text, notes: result.notes ?? [], problems: remarks.length ? remarks : undefined };
});

/** Writes the borehole import template. Internal: the Soil Report editor calls it by id. */
CommandsRegistry.registerCommand('saengine.soil.template', async (accessor, args: { path: string }) => {
	const python = resolvePython(accessor);
	return accessor.get(IFemSolverService).soilTemplate(python, args.path);
});

/** Writes the soil report's boreholes as AGS4 or DIGGS (alpha 9 L8). Internal: the Soil Report editor calls it by id. */
CommandsRegistry.registerCommand('saengine.soil.export', async (accessor, args: { path: string; soilText: string }) => {
	const python = resolvePython(accessor);
	return accessor.get(IFemSolverService).exportSoil(python, args.path, args.soilText);
});

/** Net allowable bearing pressure of one footing from the soil report (lengths in mm). */
CommandsRegistry.registerCommand('saengine.soil.allowableBearing', async (accessor, request: ISoilBearingRequest) => {
	const python = resolvePython(accessor);
	return accessor.get(IFemSolverService).soilAllowableBearing(python, { ...request, projectRoot: request.projectRoot ?? accessor.get(ISaengineProjectService).project?.root.fsPath });
});

/**
 * Where the site class and the allowable bearing pressure come from (the soil report or the
 * settings). Internal: the Project Settings editor calls it by id.
 */
CommandsRegistry.registerCommand('saengine.soil.sources', async (accessor, args: { soilText?: string; settingsText?: string }) => {
	const python = resolvePython(accessor);
	return accessor.get(IFemSolverService).soilSources(python, args.soilText, args.settingsText, accessor.get(ISaengineProjectService).project?.root.fsPath);
});

/**
 * 1 Soil Report's site map (`saengine.gis.site`): where the site, the boreholes and the
 * building are in WGS 84 with the nearest BNBC town, the GeoJSON/GeoPackage exchange with
 * QGIS, and Open in QGIS (when it is installed; QGIS is not bundled). Internal: the Soil Report
 * editor calls them by id.
 */
CommandsRegistry.registerCommand('saengine.soil.location', async (accessor, args: { readonly soilText: string; readonly bimText?: string; readonly settingsText?: string }) => {
	const python = resolvePython(accessor);
	return accessor.get(IFemSolverService).engine(python, 'soil/location', { soilText: args.soilText, bimText: args.bimText, settingsText: args.settingsText, projectRoot: accessor.get(ISaengineProjectService).project?.root.fsPath });
});

/** The plot and its envelope in project mm, and the floor plan's members outside them (Floor Plan warnings). */
CommandsRegistry.registerCommand('saengine.soil.plotCheck', async (accessor, args: { readonly soilText: string; readonly floorPlanText: string; readonly objectsText?: string }) => {
	const python = resolvePython(accessor);
	return accessor.get(IFemSolverService).engine(python, 'soil/plotCheck', { soilText: args.soilText, floorPlanText: args.floorPlanText, objectsText: args.objectsText });
});

CommandsRegistry.registerCommand('saengine.soil.gisExport', async (accessor, args: { readonly projectRoot: string; readonly format: 'geojson' | 'gpkg'; readonly outPath: string }) => {
	const python = resolvePython(accessor);
	return accessor.get(IFemSolverService).engine(python, 'soil/gisExport', { projectRoot: args.projectRoot, format: args.format, outPath: args.outPath });
});

CommandsRegistry.registerCommand('saengine.soil.gisImport', async (accessor, args: { readonly path: string; readonly soilText?: string }) => {
	const python = resolvePython(accessor);
	return accessor.get(IFemSolverService).engine(python, 'soil/gisImport', { path: args.path, soilText: args.soilText });
});

/** The QGIS Open in QGIS would start (the machine setting, else an installed one), or null. */
CommandsRegistry.registerCommand('saengine.soil.qgisProgram', async accessor => {
	const python = resolvePython(accessor);
	const configured = accessor.get(IConfigurationService).getValue<string>(QGIS_PROGRAM_SETTING)?.trim();
	const solver = accessor.get(IFemSolverService);
	// The program is checked again where it is started (openInQgis): it must exist.
	if (configured && isAbsolute(configured) && await accessor.get(IFileService).exists(URI.file(configured))) {
		return configured;
	}
	const found = await solver.engine(python, 'soil/qgisProgram', {});
	return typeof found === 'string' ? found : null;
});

CommandsRegistry.registerCommand(SOIL_OPEN_IN_QGIS_COMMAND, async (accessor, args: { readonly path: string }) => {
	const python = resolvePython(accessor);
	const program = accessor.get(IConfigurationService).getValue<string>(QGIS_PROGRAM_SETTING);
	return accessor.get(IFemSolverService).openInQgis(python, { path: args.path, program });
});
