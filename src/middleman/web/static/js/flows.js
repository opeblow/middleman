(() => {
  const roleOptions = {
    rent: [['tenant', 'Tenant'], ['landlord', 'Landlord']],
    price: [['buyer', 'Buyer'], ['seller', 'Seller']],
    salary: [['employer', 'Employer'], ['candidate', 'Candidate']],
    mistletoe: [['yes_no', 'Yes or no']]
  };
  let selectedMode = '';
  let selectedRole = '';
  const modeInput = document.getElementById('mode');
  const roleInput = document.getElementById('role');
  const roleSection = document.getElementById('role-section');
  const roleList = document.getElementById('roles');
  const submit = document.getElementById('create-button');
  const form = document.getElementById('create-form');
  const message = document.getElementById('create-message');

  document.querySelectorAll('.mode-card').forEach((button) => {
    button.addEventListener('click', () => {
      selectedMode = button.dataset.mode || '';
      selectedRole = '';
      modeInput.value = selectedMode;
      roleInput.value = '';
      message.textContent = '';
      document.querySelectorAll('.mode-card').forEach((option) => {
        option.setAttribute('aria-pressed', String(option === button));
      });
      const choices = roleOptions[selectedMode] || [];
      roleList.replaceChildren();
      choices.forEach(([value, label]) => {
        const option = document.createElement('button');
        option.type = 'button';
        option.className = 'role-option';
        option.textContent = label;
        option.setAttribute('aria-pressed', 'false');
        option.addEventListener('click', () => {
          selectedRole = value;
          roleInput.value = value;
          roleList.querySelectorAll('button').forEach((item) => {
            item.setAttribute('aria-pressed', String(item === option));
          });
          submit.disabled = false;
          submit.innerHTML = 'Make your computer <span aria-hidden="true">→</span>';
        });
        roleList.append(option);
      });
      roleSection.hidden = false;
      submit.disabled = true;
      submit.textContent = 'Choose your side to continue';
      roleSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    });
  });

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (!selectedMode || !selectedRole || submit.disabled) return;
    submit.disabled = true;
    submit.textContent = 'Preparing your room…';
    message.textContent = '';
    try {
      const response = await fetch('/api/rooms', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRF-Token': document.querySelector('[name="csrf"]').value
        },
        body: JSON.stringify({ mode: selectedMode, role: selectedRole })
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.message || 'Could not create a room. Try again.');
      window.location.assign('/room/' + encodeURIComponent(result.id));
    } catch (error) {
      message.textContent = error instanceof Error ? error.message : 'Could not create a room. Try again.';
      submit.disabled = false;
      submit.innerHTML = 'Try again <span aria-hidden="true">→</span>';
    }
  });
})();
