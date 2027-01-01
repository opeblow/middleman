(() => {
  const roleOptions = {
    rent: [['tenant', 'Tenant'], ['landlord', 'Landlord']],
    price: [['buyer', 'Buyer'], ['seller', 'Seller']],
    salary: [['employer', 'Employer'], ['candidate', 'Candidate']],
    mistletoe: [['yes_no', 'Yes or no']]
  };
  const periods = { rent: ['month', 'year'], salary: ['year', 'month'], price: ['once'], mistletoe: [] };
  let selectedMode = '';
  let selectedRole = '';
  let createInFlight = false;
  const modeInput = document.getElementById('mode');
  const roleInput = document.getElementById('role');
  const roleSection = document.getElementById('role-section');
  const roleList = document.getElementById('roles');
  const submit = document.getElementById('create-button');
  const form = document.getElementById('create-form');
  const message = document.getElementById('create-message');
  const activeRoom = document.getElementById('active-room');
  const activeCopy = document.getElementById('active-room-copy');
  const activeResume = document.getElementById('active-room-resume');
  const activeCancel = document.getElementById('active-room-cancel');
  const activeMessage = document.getElementById('active-room-message');
  const csrf = () => document.querySelector('[name="csrf"]').value;

  function showActive(room) {
    if (!activeRoom || !room) {
      if (activeRoom) activeRoom.hidden = true;
      return;
    }
    activeRoom.hidden = false;
    activeCopy.textContent = `Your ${room.mode} room is ${String(room.status).replace('_', ' ')}. Resume it, or cancel it before starting a new one.`;
    activeResume.href = room.room_url;
    activeCancel.dataset.roomId = room.id;
    activeCancel.hidden = !room.is_creator;
  }

  async function loadActiveRoom() {
    if (!activeRoom) return;
    try {
      const response = await fetch('/api/rooms/active', { headers: { 'Accept': 'application/json' } });
      if (!response.ok) return;
      const result = await response.json();
      showActive(result.room);
    } catch (_) {
      /* no-op: create page still works */
    }
  }

  async function cancelActiveRoom() {
    const roomId = activeCancel?.dataset.roomId;
    if (!roomId) return;
    activeCancel.disabled = true;
    activeMessage.textContent = 'Cancelling room…';
    try {
      const response = await fetch('/api/rooms/' + encodeURIComponent(roomId) + '/cancel', {
        method: 'POST',
        headers: { 'X-CSRF-Token': csrf() }
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.message || 'Could not cancel room.');
      activeMessage.textContent = 'Room cancelled.';
      activeRoom.hidden = true;
      message.textContent = '';
    } catch (error) {
      activeMessage.textContent = error instanceof Error ? error.message : 'Could not cancel room.';
    } finally {
      activeCancel.disabled = false;
    }
  }

  if (activeCancel) activeCancel.addEventListener('click', cancelActiveRoom);
  loadActiveRoom();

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
      const unitSection = document.getElementById('unit-section');
      const periodSelect = document.getElementById('period');
      periodSelect.replaceChildren();
      (periods[selectedMode] || []).forEach((p) => {
        const o = document.createElement('option');
        o.value = p; o.textContent = p === 'once' ? 'one-off amount' : p;
        periodSelect.append(o);
      });
      document.getElementById('period-field').hidden = (periods[selectedMode] || []).length < 2;
      unitSection.hidden = !(periods[selectedMode] || []).length;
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
    if (!selectedMode || !selectedRole || submit.disabled || createInFlight) return;
    createInFlight = true;
    submit.disabled = true;
    submit.textContent = 'Preparing your room…';
    message.textContent = '';
    try {
      const response = await fetch('/api/rooms', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRF-Token': csrf()
        },
        body: JSON.stringify({
          mode: selectedMode,
          role: selectedRole,
          currency: document.getElementById('currency').value,
          period: document.getElementById('period').value || undefined
        })
      });
      const result = await response.json();
      if (!response.ok) {
        if (response.status === 409) await loadActiveRoom();
        throw new Error(result.message || 'Could not create a room. Try again.');
      }
      window.location.assign('/room/' + encodeURIComponent(result.id));
    } catch (error) {
      message.textContent = error instanceof Error ? error.message : 'Could not create a room. Try again.';
      submit.disabled = false;
      submit.innerHTML = 'Try again <span aria-hidden="true">→</span>';
      createInFlight = false;
    }
  });
})();
