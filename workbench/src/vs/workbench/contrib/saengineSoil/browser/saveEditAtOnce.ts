/*---------------------------------------------------------------------------------------------
 *  Copyright (c) SAEngine contributors. All rights reserved.
 *  Licensed under the AGPL-3.0-only license. See LICENSE in the repository root for license information.
 *--------------------------------------------------------------------------------------------*/

import { toErrorMessage } from '../../../../base/common/errorMessage.js';
import { URI } from '../../../../base/common/uri.js';
import { localize } from '../../../../nls.js';
import { FileOperationError, FileOperationResult } from '../../../../platform/files/common/files.js';
import { ITextFileService } from '../../../services/textfile/common/textfiles.js';

/**
 * Makes `edit` in the open text of `resource` and saves it at once, for a file this program has no
 * editor for: an edit that cannot be saved is taken back, as calculations read the open text and
 * nobody could see or revert it. Made again once when another program saved the file meanwhile.
 * Returns why it was not saved, undefined when it was.
 */
export async function saveEditAtOnce(textFileService: ITextFileService, resource: URI, edit: () => void): Promise<string | undefined> {
	const file = textFileService.files.get(resource);
	const readonly = file?.isReadonly();
	if (!file || readonly) {
		return typeof readonly === 'object' ? readonly.value : localize('saveEdit.readonly', "The file is read-only.");
	}
	if (file.isDirty()) {
		return localize('saveEdit.dirty', "The file has other changes that are not saved yet: save or revert them first.");
	}
	for (let retried = false; ; retried = true) {
		edit();
		let problem: string;
		let conflict = false;
		try {
			if (await textFileService.save(resource, { ignoreErrorHandler: true })) {
				return undefined;
			}
			problem = localize('saveEdit.notSaved', "The file could not be saved.");
		} catch (error) {
			problem = toErrorMessage(error);
			conflict = (error as FileOperationError).fileOperationResult === FileOperationResult.FILE_MODIFIED_SINCE;
		}
		try {
			await textFileService.revert(resource);
		} catch (error) {
			return toErrorMessage(error);
		}
		if (!conflict || retried) {
			return problem;
		}
	}
}
