/*---------------------------------------------------------------------------------------------
 *  Copyright (c) SAEngine contributors. All rights reserved.
 *  Licensed under the AGPL-3.0-only license. See LICENSE in the repository root for license information.
 *--------------------------------------------------------------------------------------------*/

import assert from 'assert';
import { MarkdownString } from '../../../../../base/common/htmlContent.js';
import { URI } from '../../../../../base/common/uri.js';
import { ensureNoDisposablesAreLeakedInTestSuite } from '../../../../../base/test/common/utils.js';
import { FileOperationError, FileOperationResult } from '../../../../../platform/files/common/files.js';
import { ITextFileService } from '../../../../services/textfile/common/textfiles.js';
import { saveEditAtOnce } from '../../browser/saveEditAtOnce.js';

suite('SAEngine - an edit saved at once', () => {

	ensureNoDisposablesAreLeakedInTestSuite();

	const resource = URI.file('/p/02 Project Settings/project-settings.json');
	const conflict = () => new FileOperationError('changed', FileOperationResult.FILE_MODIFIED_SINCE);

	/** Appends "+qa" to a file holding "old"; `saves`: how each save ends (an error, or false for no save). */
	async function edit(saves: (Error | boolean)[], state: { readonly?: boolean | MarkdownString; dirty?: boolean } = {}) {
		let disk = 'old';
		let text = disk;
		const service = {
			files: { get: () => ({ isReadonly: () => state.readonly ?? false, isDirty: () => state.dirty ?? false }) },
			save: async () => {
				const end = saves.shift();
				if (end instanceof FileOperationError && end.fileOperationResult === FileOperationResult.FILE_MODIFIED_SINCE) {
					disk = 'other';
				}
				if (end instanceof Error) {
					throw end;
				}
				if (end) {
					disk = text;
				}
				return end ? resource : undefined;
			},
			revert: async () => { text = disk; },
		} as unknown as ITextFileService;
		const problem = await saveEditAtOnce(service, resource, () => text += '+qa');
		return { saved: !problem, text, disk };
	}

	test('what is not saved does not stay in the text', async () => {
		assert.deepStrictEqual({
			saved: await edit([true]),
			failed: await edit([new Error('disk full')]),
			ignored: await edit([false]),
			conflict: await edit([conflict(), true]),
			twice: await edit([conflict(), conflict(), true]),
		}, {
			saved: { saved: true, text: 'old+qa', disk: 'old+qa' },
			failed: { saved: false, text: 'old', disk: 'old' },
			ignored: { saved: false, text: 'old', disk: 'old' },
			conflict: { saved: true, text: 'other+qa', disk: 'other+qa' },
			twice: { saved: false, text: 'other', disk: 'other' },
		});
	});

	test('a read-only file or one with other changes is not edited', async () => {
		const untouched = { saved: false, text: 'old', disk: 'old' };
		assert.deepStrictEqual([await edit([true], { readonly: true }), await edit([true], { readonly: new MarkdownString('newer') }), await edit([true], { dirty: true })], [untouched, untouched, untouched]);
	});
});
