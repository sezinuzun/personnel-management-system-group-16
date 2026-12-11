(() => {
  const dialog = document.getElementById('confirm-dialog');
  if (!dialog) return;
  let pendingForm = null;
  let trigger = null;
  let pendingUrl = null;
  let statusConfirmed = false;
  let navigating = false;
  const editForm = document.querySelector('form[data-edit-form]');
  const snapshot = form => new URLSearchParams(new FormData(form)).toString();
  let initial = editForm ? snapshot(editForm) : '';
  const initialStatus = editForm?.querySelector('[name="status"]')?.value;
  if (editForm) {
    window.addEventListener('beforeunload', event => {
      if (!navigating && snapshot(editForm) !== initial) {
        event.preventDefault();
        event.returnValue = '';
      }
    });
    editForm.addEventListener('submit', event => {
      const status = editForm.querySelector('[name="status"]');
      if (editForm.hasAttribute('data-confirm-status') && status && status.value !== initialStatus && !statusConfirmed) {
        event.preventDefault();
        pendingForm = editForm;
        trigger = event.submitter;
        const employee = editForm.querySelector('[name="employee_id"]');
        const employeeName = employee?.selectedOptions[0]?.textContent.trim() || 'this employee';
        title.textContent = 'Change leave status?';
        description.textContent = `Change ${employeeName} · ${editForm.elements.start_date.value} to ${editForm.elements.end_date.value} to ${status.value}?`;
        submit.textContent = 'Confirm';
        submit.className = 'action-button edit-button';
        dialog.showModal();
        document.getElementById('confirm-cancel').focus();
        return;
      }
      initial = snapshot(editForm);
      const button = editForm.querySelector('button[type="submit"], button:not([type])');
      if (button) { button.disabled = true; button.textContent = 'Saving…'; }
    });
  }
  const title = document.getElementById('confirm-title');
  const description = document.getElementById('confirm-description');
  const submit = document.getElementById('confirm-submit');
  document.addEventListener('click', event => {
    const link = event.target.closest('a[href]');
    if (link && editForm && snapshot(editForm) !== initial && !event.ctrlKey && !event.metaKey && !event.shiftKey && event.button === 0) {
      event.preventDefault();
      pendingUrl = link.href;
      trigger = link;
      title.textContent = 'Discard changes?';
      description.textContent = 'Your unsaved changes will be lost.';
      submit.textContent = 'Discard';
      submit.className = 'action-button delete-button';
      dialog.showModal();
      document.getElementById('confirm-cancel').focus();
      return;
    }
    const button = event.target.closest('[data-confirm]');
    if (!button) return;
    pendingForm = button.closest('form');
    trigger = button;
    const action = button.dataset.confirm;
    title.textContent = action === 'Cancel Request' ? 'Cancel leave request?' : `${action} record?`;
    description.textContent = action === 'Cancel Request' ? `Cancel the leave request for ${button.dataset.record}?` : `${action} ${button.dataset.record}?`;
    submit.textContent = action;
    submit.className = `action-button ${action === 'Approve' ? 'approve-button' : action === 'Reject' ? 'reject-button' : 'delete-button'}`;
    dialog.showModal();
    document.getElementById('confirm-cancel').focus();
  });
  document.getElementById('confirm-cancel').addEventListener('click', () => dialog.close());
  submit.addEventListener('click', () => {
    if (pendingUrl) {
      const destination = pendingUrl;
      pendingUrl = null;
      navigating = true;
      dialog.close();
      window.location.assign(destination);
      return;
    }
    if (!pendingForm) return;
    const form = pendingForm;
    pendingForm = null;
    if (form === editForm && form.hasAttribute('data-confirm-status')) statusConfirmed = true;
    dialog.close();
    form.requestSubmit();
  });
  dialog.addEventListener('close', () => {
    pendingForm = null;
    pendingUrl = null;
    if (trigger) trigger.focus();
  });
})();
