const lineFilter = document.querySelector('.schedule-line-filter');
const filterSearch = document.querySelector('#filter-line-search');
const siteFilter = document.querySelector('#schedule-site');
if (lineFilter && filterSearch && siteFilter) {
	const options = [...lineFilter.querySelectorAll('input[name="line"]')];
	const summary = lineFilter.querySelector('summary');
	const count = document.querySelector('#filter-line-count');
	const updateCount = () => {
		const selected = options.filter(option => option.checked).length;
		count.textContent = selected ? `\u5df2\u9009 ${selected} \u53f0` : '\u5168\u90e8';
	};
	lineFilter.addEventListener('change', updateCount);
	document.querySelector('#filter-line-clear').addEventListener('click', () => {
		for (const option of options) option.checked = false;
		updateCount();
	});
	const updateOptions = () => {
		const query = filterSearch.value.trim().toLowerCase();
		for (const option of options) {
			option.disabled = option.parentElement.dataset.site !== siteFilter.value;
			option.parentElement.hidden = option.disabled || !option.value.toLowerCase().includes(query);
		}
		document.querySelector('#filter-line-no-match').hidden = options.some(option => !option.parentElement.hidden);
	};
	filterSearch.addEventListener('input', updateOptions);
	siteFilter.addEventListener('change', () => {
		for (const option of options) option.checked = false;
		filterSearch.value = '';
		updateOptions();
		updateCount();
	});
	lineFilter.addEventListener('keydown', event => {
		if (event.key !== 'Escape' || !lineFilter.open) return;
		lineFilter.open = false;
		summary.focus();
	});
	document.addEventListener('click', event => {
		if (!lineFilter.contains(event.target)) lineFilter.open = false;
	});
	updateOptions();
	updateCount();
}

const bulkForm = document.querySelector('#schedule-bulk-delete');
if (bulkForm) {
	const selectAll = bulkForm.querySelector('#schedule-bulk-all');
	const rows = [...bulkForm.querySelectorAll('input[name="plan_ids"]')];
	const count = bulkForm.querySelector('#schedule-bulk-count');
	const submit = bulkForm.querySelector('button[type="submit"]');
	const updateBulkSelection = () => {
		const selected = rows.filter(row => row.checked).length;
		count.textContent = selected;
		submit.disabled = selected === 0;
		selectAll.checked = selected === rows.length;
		selectAll.indeterminate = selected > 0 && selected < rows.length;
		return selected;
	};
	bulkForm.addEventListener('change', event => {
		if (event.target === selectAll) {
			for (const row of rows) row.checked = selectAll.checked;
		}
		updateBulkSelection();
	});
	bulkForm.addEventListener('submit', event => {
		const selected = updateBulkSelection();
		if (!selected || !window.confirm(`\u786e\u8ba4\u53d6\u6d88\u9009\u4e2d\u7684 ${selected} \u6761\u6392\u7a0b\uff1f`)) event.preventDefault();
	});
	for (const element of bulkForm.querySelectorAll('.schedule-plan-select, .schedule-bulk-actions')) element.hidden = false;
	updateBulkSelection();
}

const singleDeleteForm = document.querySelector('#schedule-single-delete');
if (singleDeleteForm) {
	singleDeleteForm.addEventListener('submit', event => {
		const message = event.submitter?.dataset.singleDelete;
		if (!message || !window.confirm(message)) event.preventDefault();
	});
	for (const button of document.querySelectorAll('[data-single-delete]')) button.hidden = false;
	for (const link of document.querySelectorAll('[data-single-delete-fallback]')) link.hidden = true;
}

const quickEdit = document.querySelector('#schedule-quick-edit');
if (quickEdit && typeof quickEdit.showModal === 'function') {
	const form = quickEdit.querySelector('form');
	const start = form.elements.namedItem('opentime');
	const end = form.elements.namedItem('endtime');
	for (const button of document.querySelectorAll('[data-quick-edit]')) {
		button.hidden = false;
		button.addEventListener('click', () => {
			form.action = button.dataset.action;
			form.elements.namedItem('lines').value = button.dataset.line;
			quickEdit.querySelector('[data-quick-line]').textContent = button.dataset.line;
			start.value = button.dataset.start;
			end.value = button.dataset.end;
			end.setCustomValidity('');
			quickEdit.showModal();
			start.focus();
		});
	}
	form.addEventListener('input', () => end.setCustomValidity(''));
	form.addEventListener('submit', event => {
		if (start.value >= end.value) {
			event.preventDefault();
			end.setCustomValidity('\u505c\u673a\u65f6\u95f4\u5fc5\u987b\u665a\u4e8e\u5f00\u673a\u65f6\u95f4\u3002');
			end.reportValidity();
		}
	});
	quickEdit.querySelector('[data-quick-close]').addEventListener('click', () => quickEdit.close());
	quickEdit.addEventListener('keydown', event => { if (event.key === 'Escape') quickEdit.close(); });
}

const scheduleShift = document.querySelector('#schedule-editor select[name="shift"]');
if (scheduleShift) {
	const fields = [...scheduleShift.form.querySelectorAll('[data-schedule-date], [data-schedule-time]')];
	const updateScheduleInputs = () => {
		for (const field of fields) {
			const enabled = field.hasAttribute('data-schedule-date') === Boolean(scheduleShift.value);
			const input = field.querySelector('input');
			field.hidden = !enabled;
			input.disabled = !enabled;
			input.required = enabled;
		}
	};
	scheduleShift.addEventListener('change', updateScheduleInputs);
	updateScheduleInputs();
}

const scheduleSearch = document.querySelector('#schedule-search');
if (scheduleSearch) {
	const lines = [...document.querySelectorAll('.schedule-editor .schedule-lines label')];
	const selectAll = document.querySelector('#schedule-select-all');
	if (selectAll) {
		const checkboxes = lines.map(line => line.querySelector('input[type="checkbox"]'));
		const syncSelection = () => {
			const selected = checkboxes.filter(checkbox => checkbox.checked).length;
			selectAll.checked = selected === checkboxes.length;
			selectAll.indeterminate = selected > 0 && selected < checkboxes.length;
		};
		selectAll.addEventListener('change', () => {
			for (const checkbox of checkboxes) checkbox.checked = selectAll.checked;
			syncSelection();
		});
		for (const checkbox of checkboxes) checkbox.addEventListener('change', syncSelection);
		syncSelection();
		selectAll.parentElement.hidden = false;
	}
	scheduleSearch.addEventListener('input', () => {
		const query = scheduleSearch.value.trim().toLowerCase();
		let matches = 0;
		for (const line of lines) {
			line.hidden = !line.textContent.trim().toLowerCase().includes(query);
			if (!line.hidden) matches++;
		}
		document.querySelector('#schedule-no-match').hidden = matches > 0;
	});
}
