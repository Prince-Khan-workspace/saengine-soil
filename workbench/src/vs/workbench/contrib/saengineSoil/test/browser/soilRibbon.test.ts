/*---------------------------------------------------------------------------------------------
 *  Copyright (c) SAEngine contributors. All rights reserved.
 *  Licensed under the AGPL-3.0-only license. See LICENSE in the repository root for license information.
 *--------------------------------------------------------------------------------------------*/

import assert from 'assert';
import { ensureNoDisposablesAreLeakedInTestSuite } from '../../../../../base/test/common/utils.js';
import { CATALOG_TAB_SCOPES } from '../../../saengineRibbon/browser/ribbonCatalog.generated.js';
import { CATALOG_GROUPS } from '../../browser/soilRibbonCatalog.generated.js';

suite('SAEngine - ribbon tools of the Soil Report', () => {

	ensureNoDisposablesAreLeakedInTestSuite();

	test('the file holds the soil tabs, all of them and no others', () => {
		const tabs = (list: readonly string[]) => [...new Set(list)].sort();
		assert.deepStrictEqual({
			parts: tabs(CATALOG_GROUPS.map(group => group.part)),
			tabs: tabs(CATALOG_GROUPS.map(group => group.tab)),
		}, {
			parts: ['soil'],
			tabs: tabs(Object.keys(CATALOG_TAB_SCOPES).filter(tab => CATALOG_TAB_SCOPES[tab].split('.')[0] === 'soil')),
		});
	});
});
