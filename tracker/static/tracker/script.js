/* TrackSure JavaScript interactivity */
document.addEventListener('DOMContentLoaded', () => {
  // Search/filter shipment status
  const searchBtn = document.querySelector('#status-search-btn');
  const trackingInput = document.querySelector('#status-tracking');
  const statusMessage = document.querySelector('#status-message');

  if (searchBtn && trackingInput) {
    const checkShipment = () => {
      const value = trackingInput.value.trim().toUpperCase();
      if (!value) {
        statusMessage.textContent = 'Please enter a tracking number.';
        statusMessage.className = 'js-message error';
        trackingInput.focus();
      } else if (value === 'TS-2048-7319') {
        statusMessage.textContent = 'Shipment found: Investigation needed — last scan was in transit.';
        statusMessage.className = 'js-message success';
      } else {
        statusMessage.textContent = 'No demo record found for ' + value + '. Try TS-2048-7319.';
        statusMessage.className = 'js-message error';
      }
    };
    searchBtn.addEventListener('click', checkShipment);
    trackingInput.addEventListener('keydown', e => { if (e.key === 'Enter') checkShipment(); });
  }

  // Show/hide timeline
  const toggleTimeline = document.querySelector('#toggle-timeline');
  const timeline = document.querySelector('#shipment-timeline');
  if (toggleTimeline && timeline) {
    toggleTimeline.addEventListener('click', () => {
      timeline.hidden = !timeline.hidden;
      toggleTimeline.textContent = timeline.hidden ? 'Show tracking timeline ↓' : 'Hide tracking timeline ↑';
    });
  }

  // Filter the status reference table
  const filter = document.querySelector('#status-filter');
  if (filter) {
    filter.addEventListener('change', () => {
      const selected = filter.value.toLowerCase();
      document.querySelectorAll('.status-row').forEach(row => {
        row.hidden = selected !== 'all' && row.dataset.status !== selected;
      });
    });
  }

  // Character counter and dynamic issue message on report form
  const details = document.querySelector('#details');
  const detailCount = document.querySelector('#detail-count');
  if (details && detailCount) {
    const updateCount = () => detailCount.textContent = details.value.length + ' / 300 characters';
    details.addEventListener('input', updateCount);
    updateCount();
  }

  const issue = document.querySelector('#issue');
  const issueHint = document.querySelector('#issue-hint');
  if (issue && issueHint) issue.addEventListener('change', () => {
    issueHint.textContent = issue.value ? 'Selected issue: ' + issue.value : 'Select the issue that best describes the shipment problem.';
  });

  // Form validation + demo confirmation/reference number
  const form = document.querySelector('#missing-form');
  if (form) form.addEventListener('submit', e => {
    e.preventDefault();
    const tracking = document.querySelector('#tracking').value.trim();
    const carrier = document.querySelector('#carrier').value;
    const destination = document.querySelector('#destination').value.trim();
    const name = document.querySelector('#full-name').value.trim();
    const email = document.querySelector('#email').value.trim();
    const phone = document.querySelector('#phone').value.trim();
    const detailsText = details.value.trim();
    const consent = document.querySelector('#confirm').checked;
    const emailOK = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
    const phoneOK = !phone || /^[0-9+\-\s()]{7,18}$/.test(phone);

    if (!tracking || !carrier || !destination || !name || !email || !emailOK || !phoneOK ||
        !issue.value || detailsText.length < 10 || !consent) {
      alert('Please complete the required fields correctly. Details must contain at least 10 characters.');
      return;
    }

    const reference = 'TS-' + Math.floor(100000 + Math.random() * 900000);
    const result = document.querySelector('#form-result');
    result.innerHTML = '<strong>Report submitted successfully.</strong><br>Reference: ' + reference +
      '<br>Your demo shipment report has been recorded.';
    result.hidden = false;
    result.scrollIntoView({ behavior: 'smooth', block: 'center' });
    form.reset();
    detailCount.textContent = '0 / 300 characters';
    issueHint.textContent = 'Select the issue that best describes the shipment problem.';
  });
});
