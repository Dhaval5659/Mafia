/**
 * Party & Mafia Game Manager - Unified Frontend Controller
 *
 * STRICT PRIVACY CONTRACT:
 * - Never handles or displays secret assignments unless the active game mode
 *   explicitly allows reveal (Spyfall/Undercover) AND the host clicks End Game & Reveal.
 * - For Mafia (allow_reveal=false), NO reveal button or secret display exists.
 * - Live summary shows COUNTS ONLY.
 */

const state = {
    players: [],
    games: [],
    currentGameId: 'mafia',
    activeGame: null,
    currentCountsSummary: ''
};

const elements = {
    // Theme Toggle
    btnThemeToggle: document.getElementById('btnThemeToggle'),
    themeToggleIcon: document.getElementById('themeToggleIcon'),
    themeToggleText: document.getElementById('themeToggleText'),

    // Form
    addPlayerForm: document.getElementById('addPlayerForm'),
    playerName: document.getElementById('playerName'),
    playerEmail: document.getElementById('playerEmail'),
    btnAddPlayer: document.getElementById('btnAddPlayer'),

    // Game Switcher & Dynamic Settings
    gameSwitcher: document.getElementById('gameSwitcher'),
    gameDescription: document.getElementById('gameDescription'),
    gameSettingsContainer: document.getElementById('gameSettingsContainer'),
    btnAssignAndSend: document.getElementById('btnAssignAndSend'),
    btnAssignAndSendText: document.getElementById('btnAssignAndSendText'),
    btnNewGame: document.getElementById('btnNewGame'),

    // Live Summary
    activePlayerCountBadge: document.getElementById('activePlayerCountBadge'),
    liveSummaryText: document.getElementById('liveSummaryText'),
    validationWarning: document.getElementById('validationWarning'),
    validationWarningText: document.getElementById('validationWarningText'),

    // Active Game Banner
    activeGameBanner: document.getElementById('activeGameBanner'),
    activeGameBannerTitle: document.getElementById('activeGameBannerTitle'),
    activeGameBannerSubtext: document.getElementById('activeGameBannerSubtext'),
    btnOpenDeliveryModal: document.getElementById('btnOpenDeliveryModal'),
    btnBannerReveal: document.getElementById('btnBannerReveal'),

    // Roster Table & Filters
    playersTableBody: document.getElementById('playersTableBody'),
    emptyRow: document.getElementById('emptyRow'),
    totalRosterBadge: document.getElementById('totalRosterBadge'),
    rosterSearch: document.getElementById('rosterSearch'),
    activeInGameCount: document.getElementById('activeInGameCount'),
    inactiveCount: document.getElementById('inactiveCount'),
    btnSelectAll: document.getElementById('btnSelectAll'),
    btnDeselectAll: document.getElementById('btnDeselectAll'),
    btnClearAll: document.getElementById('btnClearAll'),

    // SMTP & Alerts
    smtpStatusBadge: document.getElementById('smtpStatusBadge'),
    smtpStatusText: document.getElementById('smtpStatusText'),
    alertBanner: document.getElementById('alertBanner'),
    alertMessage: document.getElementById('alertMessage'),
    alertClose: document.getElementById('alertClose'),

    // Confirm Modal
    confirmModal: document.getElementById('confirmModal'),
    confirmModalTitle: document.getElementById('confirmModalTitle'),
    confirmIconBox: document.getElementById('confirmIconBox'),
    confirmGameMode: document.getElementById('confirmGameMode'),
    confirmActiveCount: document.getElementById('confirmActiveCount'),
    confirmBreakdownText: document.getElementById('confirmBreakdownText'),
    confirmPrivacyNotice: document.getElementById('confirmPrivacyNotice'),
    btnConfirmSend: document.getElementById('btnConfirmSend'),

    // Delivery & Reveal Modal
    deliveryModal: document.getElementById('deliveryModal'),
    deliveryModalTitle: document.getElementById('deliveryModalTitle'),
    deliveryStatusBanner: document.getElementById('deliveryStatusBanner'),
    deliverySpinner: document.getElementById('deliverySpinner'),
    deliveryBannerHeading: document.getElementById('deliveryBannerHeading'),
    deliveryBannerSubtext: document.getElementById('deliveryBannerSubtext'),
    starterPlayerCallout: document.getElementById('starterPlayerCallout'),
    starterPlayerName: document.getElementById('starterPlayerName'),
    deliveryTableSection: document.getElementById('deliveryTableSection'),
    deliveryTableBody: document.getElementById('deliveryTableBody'),
    revealDetailsContainer: document.getElementById('revealDetailsContainer'),
    btnRetryFailed: document.getElementById('btnRetryFailed'),
    btnRevealGame: document.getElementById('btnRevealGame'),

    // Timer Elements (Mafia Only)
    timerCard: document.getElementById('timerCard'),
    headerTimerText: document.getElementById('headerTimerText'),
    btnHeaderTimer: document.getElementById('btnHeaderTimer'),
    timerDisplay: document.getElementById('timerDisplay'),
    timerStatusPill: document.getElementById('timerStatusPill'),
    timerProgressBar: document.getElementById('timerProgressBar'),
    btnTimerStartPause: document.getElementById('btnTimerStartPause'),
    timerPlayIcon: document.getElementById('timerPlayIcon'),
    timerPlayText: document.getElementById('timerPlayText'),
    btnTimerReset: document.getElementById('btnTimerReset'),
    btnTimerSub10: document.getElementById('btnTimerSub10'),
    btnTimerAdd30: document.getElementById('btnTimerAdd30'),
    btnTimerAdd60: document.getElementById('btnTimerAdd60'),
    btnTimerSound: document.getElementById('btnTimerSound'),
    btnTimerExpand: document.getElementById('btnTimerExpand'),
    timerCustomInput: document.getElementById('timerCustomInput'),
    btnSetCustomTimer: document.getElementById('btnSetCustomTimer'),

    // Focus Timer Modal Elements
    focusTimerModal: document.getElementById('focusTimerModal'),
    focusTimerDisplay: document.getElementById('focusTimerDisplay'),
    focusTimerStatusPill: document.getElementById('focusTimerStatusPill'),
    focusTimerProgressBar: document.getElementById('focusTimerProgressBar'),
    btnFocusTimerStartPause: document.getElementById('btnFocusTimerStartPause'),
    focusTimerPlayIcon: document.getElementById('focusTimerPlayIcon'),
    focusTimerPlayText: document.getElementById('focusTimerPlayText'),
    btnFocusTimerReset: document.getElementById('btnFocusTimerReset'),
    btnFocusTimerSub10: document.getElementById('btnFocusTimerSub10'),
    btnFocusTimerAdd30: document.getElementById('btnFocusTimerAdd30'),

    // Start-Player Spinner Elements (Spyfall & Undercover Only)
    spinnerCard: document.getElementById('spinnerCard'),
    btnHeaderSpinner: document.getElementById('btnHeaderSpinner'),
    btnSpinnerSound: document.getElementById('btnSpinnerSound'),
    btnSpinnerExpand: document.getElementById('btnSpinnerExpand'),
    spinnerCanvas: document.getElementById('spinnerCanvas'),
    spinnerResultBox: document.getElementById('spinnerResultBox'),
    spinnerWinnerName: document.getElementById('spinnerWinnerName'),
    btnSpinWheel: document.getElementById('btnSpinWheel'),
    focusSpinnerModal: document.getElementById('focusSpinnerModal'),
    focusSpinnerCanvas: document.getElementById('focusSpinnerCanvas'),
    focusSpinnerResultBox: document.getElementById('focusSpinnerResultBox'),
    focusSpinnerWinnerName: document.getElementById('focusSpinnerWinnerName'),
    btnFocusSpinWheel: document.getElementById('btnFocusSpinWheel'),

    toastContainer: document.getElementById('toastContainer')
};

// ==========================================================================
// Initialization
// ==========================================================================

document.addEventListener('DOMContentLoaded', async () => {
    initTheme();
    initEventListeners();
    initTimer();
    initSpinner();
    await Promise.all([loadPlayers(), loadGamesManifest(), checkSmtpStatus()]);
    await checkActiveGameStatus();
});

function initEventListeners() {
    elements.btnThemeToggle.addEventListener('click', toggleTheme);
    elements.addPlayerForm.addEventListener('submit', handleAddPlayer);

    elements.btnSelectAll.addEventListener('click', () => toggleAllPlayers(true));
    elements.btnDeselectAll.addEventListener('click', () => toggleAllPlayers(false));
    elements.btnClearAll.addEventListener('click', handleClearAllPlayers);
    elements.rosterSearch.addEventListener('input', filterRosterRows);

    elements.btnAssignAndSend.addEventListener('click', openConfirmModal);
    elements.btnConfirmSend.addEventListener('click', triggerStartGame);
    elements.btnRetryFailed.addEventListener('click', () => triggerRetryFailed(null));
    elements.btnRevealGame.addEventListener('click', handleRevealGame);
    elements.btnBannerReveal.addEventListener('click', handleRevealGame);
    elements.btnOpenDeliveryModal.addEventListener('click', () => {
        if (state.activeGame) {
            renderActiveGameModal(state.activeGame);
            openModal('deliveryModal');
        }
    });
    elements.btnNewGame.addEventListener('click', handleNewGame);

    document.querySelectorAll('[data-close]').forEach(btn => {
        btn.addEventListener('click', () => {
            closeModal(btn.getAttribute('data-close'));
        });
    });

    elements.alertClose.addEventListener('click', () => {
        elements.alertBanner.classList.add('hidden');
    });
}

// ==========================================================================
// Theme Switcher (Mafia Dark Noir <-> White Theme)
// ==========================================================================

function initTheme() {
    const saved = localStorage.getItem('partyMafiaTheme');
    applyTheme(saved === 'light' ? 'light' : 'dark');
}

function toggleTheme() {
    const isLight = document.documentElement.getAttribute('data-theme') === 'light';
    const next = isLight ? 'dark' : 'light';
    applyTheme(next);
    localStorage.setItem('partyMafiaTheme', next);
}

function applyTheme(theme) {
    if (theme === 'light') {
        document.documentElement.setAttribute('data-theme', 'light');
        elements.themeToggleIcon.textContent = '🌙';
        elements.themeToggleText.textContent = 'Dark Theme';
    } else {
        document.documentElement.removeAttribute('data-theme');
        elements.themeToggleIcon.textContent = '☀️';
        elements.themeToggleText.textContent = 'White Theme';
    }
}

// ==========================================================================
// Game Modes & Dynamic Settings
// ==========================================================================

async function loadGamesManifest() {
    try {
        const res = await fetch('/api/games');
        const data = await res.json();
        if (data.success) {
            state.games = data.games || [];
            if (!state.games.find(g => g.id === state.currentGameId) && state.games.length > 0) {
                state.currentGameId = state.games[0].id;
            }
            renderGameSwitcher();
            renderGameSettings();
            await refreshCountsAndValidation();
        }
    } catch (err) {
        showToast('Failed to load game modes.', 'error');
    }
}

function getCurrentGameMeta() {
    return state.games.find(g => g.id === state.currentGameId) || null;
}

function renderGameSwitcher() {
    elements.gameSwitcher.innerHTML = '';
    state.games.forEach(game => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = `game-tab-btn ${game.id === state.currentGameId ? 'active' : ''}`;
        btn.setAttribute('role', 'tab');
        btn.setAttribute('aria-selected', game.id === state.currentGameId ? 'true' : 'false');
        btn.innerHTML = `<span>${escapeHtml(game.icon || '🎲')}</span><span>${escapeHtml(game.name)}</span>`;
        btn.addEventListener('click', () => selectGameMode(game.id));
        elements.gameSwitcher.appendChild(btn);
    });

    const current = getCurrentGameMeta();
    if (current) {
        elements.gameDescription.textContent = current.description || '';
        elements.btnAssignAndSendText.textContent = `✉️ Start ${current.name} & Send Emails`;
    }
    syncGameUtilityPanels();
}

function syncGameUtilityPanels() {
    const isMafia = state.currentGameId === 'mafia';

    if (isMafia) {
        elements.timerCard.classList.remove('hidden');
        elements.btnHeaderTimer.classList.remove('hidden');
        elements.spinnerCard.classList.add('hidden');
        elements.btnHeaderSpinner.classList.add('hidden');
        closeModal('focusSpinnerModal');
    } else {
        pauseTimer();
        elements.timerCard.classList.add('hidden');
        elements.btnHeaderTimer.classList.add('hidden');
        closeModal('focusTimerModal');
        elements.spinnerCard.classList.remove('hidden');
        elements.btnHeaderSpinner.classList.remove('hidden');
        drawSpinnerWheels();
    }
}

async function selectGameMode(gameId) {
    if (state.currentGameId === gameId) return;
    state.currentGameId = gameId;
    renderGameSwitcher();
    renderGameSettings();
    await refreshCountsAndValidation();
}

function renderGameSettings() {
    const current = getCurrentGameMeta();
    const container = elements.gameSettingsContainer;
    container.innerHTML = '';

    if (!current || !current.settings_schema) return;

    current.settings_schema.forEach(field => {
        const fieldId = `setting-${field.id}`;
        const row = document.createElement('div');

        if (field.type === 'fixed') {
            row.className = 'setting-item';
            row.innerHTML = `
                <div class="setting-info">
                    <span class="setting-label">${escapeHtml(field.name)}</span>
                    ${field.help ? `<p class="setting-subtext">${escapeHtml(field.help)}</p>` : ''}
                </div>
                <div class="setting-control">
                    <span class="badge badge-fixed">${escapeHtml(field.value_label || 'Fixed')}</span>
                </div>
            `;
        } else if (field.type === 'number') {
            row.className = 'setting-item';
            row.innerHTML = `
                <div class="setting-info">
                    <label for="${fieldId}" class="setting-label">${escapeHtml(field.name)}</label>
                    ${field.help ? `<p class="setting-subtext">${escapeHtml(field.help)}</p>` : ''}
                </div>
                <div class="setting-control">
                    <input type="number" id="${fieldId}" data-setting-id="${field.id}" class="number-input setting-control-input"
                        value="${field.default}" min="${field.min ?? 1}" max="${field.max ?? 100}">
                </div>
            `;
        } else if (field.type === 'checkbox') {
            row.className = 'setting-item';
            row.innerHTML = `
                <div class="setting-info">
                    <label for="${fieldId}" class="setting-label">${escapeHtml(field.name)}</label>
                    ${field.help ? `<p class="setting-subtext">${escapeHtml(field.help)}</p>` : ''}
                </div>
                <div class="setting-control">
                    <label class="switch">
                        <input type="checkbox" id="${fieldId}" data-setting-id="${field.id}" class="setting-control-input"
                            ${field.default ? 'checked' : ''}>
                        <span class="slider"></span>
                    </label>
                </div>
            `;
        } else if (field.type === 'select') {
            row.className = 'setting-item setting-item-stacked';
            const optsHtml = (field.options || []).map(opt => `
                <option value="${escapeHtml(opt.value)}" ${String(opt.value) === String(field.default) ? 'selected' : ''}>
                    ${escapeHtml(opt.label)}
                </option>
            `).join('');
            row.innerHTML = `
                <div class="setting-info">
                    <label for="${fieldId}" class="setting-label">${escapeHtml(field.name)}</label>
                    ${field.help ? `<p class="setting-subtext">${escapeHtml(field.help)}</p>` : ''}
                </div>
                <select id="${fieldId}" data-setting-id="${field.id}" class="form-control form-control-sm setting-control-input">
                    ${optsHtml}
                </select>
            `;
        }

        container.appendChild(row);
    });

    container.querySelectorAll('.setting-control-input').forEach(el => {
        el.addEventListener('change', refreshCountsAndValidation);
        el.addEventListener('input', refreshCountsAndValidation);
    });
}

function collectCurrentSettings() {
    const settings = {};
    elements.gameSettingsContainer.querySelectorAll('[data-setting-id]').forEach(el => {
        const key = el.getAttribute('data-setting-id');
        if (el.type === 'checkbox') {
            settings[key] = el.checked;
        } else if (el.type === 'number') {
            settings[key] = parseInt(el.value, 10);
        } else {
            // Convert purely numeric select options (like Undercover count "1"/"2") to int
            settings[key] = /^\d+$/.test(el.value) ? parseInt(el.value, 10) : el.value;
        }
    });
    return settings;
}

async function refreshCountsAndValidation() {
    const activeCount = state.players.filter(p => p.in_game).length;
    elements.activePlayerCountBadge.textContent = `${activeCount} Player${activeCount === 1 ? '' : 's'}`;
    drawSpinnerWheels();

    const settings = collectCurrentSettings();
    try {
        const [countsRes, valRes] = await Promise.all([
            fetch('/api/game/counts', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ game_id: state.currentGameId, settings })
            }),
            fetch('/api/game/validate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ game_id: state.currentGameId, settings })
            })
        ]);

        const countsData = await countsRes.json();
        const valData = await valRes.json();

        if (countsData.success && countsData.counts) {
            const c = countsData.counts;
            state.currentCountsSummary = c.summary_text || '';
            if (Array.isArray(c.pills) && c.pills.length > 0) {
                elements.liveSummaryText.innerHTML = c.pills
                    .map(p => `<span class="role-pill pill-${escapeHtml(p.style || 'citizen')}">${escapeHtml(p.label)}</span>`)
                    .join('');
            } else {
                elements.liveSummaryText.textContent = c.summary_text || '';
            }
        }

        if (valData.success) {
            if (!valData.valid && valData.errors && valData.errors.length > 0) {
                elements.validationWarningText.textContent = valData.errors[0];
                elements.validationWarning.classList.remove('hidden');
                elements.btnAssignAndSend.disabled = true;
            } else {
                elements.validationWarning.classList.add('hidden');
                elements.btnAssignAndSend.disabled = false;
            }
        }
    } catch (err) {
        console.error('Failed to refresh counts/validation:', err);
    }
}

// ==========================================================================
// Player Roster API & Rendering
// ==========================================================================

async function loadPlayers() {
    try {
        const res = await fetch('/api/players');
        const data = await res.json();
        if (data.success) {
            state.players = data.players || [];
            renderRosterTable();
            await refreshCountsAndValidation();
        }
    } catch (err) {
        showToast('Failed to load player roster.', 'error');
    }
}

async function handleAddPlayer(e) {
    e.preventDefault();
    const name = elements.playerName.value.trim();
    const email = elements.playerEmail.value.trim();

    if (!name || !email) {
        showToast('Please enter both name and email.', 'error');
        return;
    }

    elements.btnAddPlayer.disabled = true;
    try {
        const res = await fetch('/api/players', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, email })
        });
        const data = await res.json();

        if (data.success) {
            state.players.push(data.player);
            state.players.sort((a, b) => a.name.localeCompare(b.name));
            renderRosterTable();
            await refreshCountsAndValidation();
            elements.playerName.value = '';
            elements.playerEmail.value = '';
            elements.playerName.focus();
            showToast(`Added ${name} to roster!`, 'success');
        } else {
            showToast(data.error || 'Failed to add player.', 'error');
        }
    } catch (err) {
        showToast('Network error while adding player.', 'error');
    } finally {
        elements.btnAddPlayer.disabled = false;
    }
}

async function handleTogglePlayer(playerId, inGame) {
    try {
        const res = await fetch(`/api/players/${playerId}/toggle`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ in_game: inGame })
        });
        const data = await res.json();
        if (data.success) {
            const player = state.players.find(p => p.id === playerId);
            if (player) player.in_game = inGame;
            updateRosterStats();
            await refreshCountsAndValidation();
        } else {
            showToast(data.error || 'Failed to update player.', 'error');
            loadPlayers();
        }
    } catch (err) {
        showToast('Failed to update player status.', 'error');
        loadPlayers();
    }
}

async function toggleAllPlayers(inGame) {
    try {
        const res = await fetch('/api/players/toggle-all', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ in_game: inGame })
        });
        const data = await res.json();
        if (data.success) {
            state.players.forEach(p => { p.in_game = inGame; });
            renderRosterTable();
            await refreshCountsAndValidation();
            showToast(inGame ? 'Included all players.' : 'Skipped all players.', 'info');
        }
    } catch (err) {
        showToast('Failed to toggle all players.', 'error');
    }
}

async function handleClearAllPlayers() {
    if (state.players.length === 0) return;
    if (!confirm(`Remove ALL ${state.players.length} saved players from the roster?`)) {
        return;
    }

    try {
        const res = await fetch('/api/players/clear', { method: 'POST' });
        const data = await res.json();
        if (data.success) {
            state.players = [];
            renderRosterTable();
            await refreshCountsAndValidation();
            showToast('Cleared all saved players.', 'info');
        }
    } catch (err) {
        showToast('Failed to clear roster.', 'error');
    }
}

async function handleDeletePlayer(playerId, playerName) {
    if (!confirm(`Remove "${playerName}" from the saved roster?`)) {
        return;
    }

    try {
        const res = await fetch(`/api/players/${playerId}`, { method: 'DELETE' });
        const data = await res.json();
        if (data.success) {
            state.players = state.players.filter(p => p.id !== playerId);
            renderRosterTable();
            await refreshCountsAndValidation();
            showToast(`Removed ${playerName}.`, 'info');
        } else {
            showToast(data.error || 'Failed to delete player.', 'error');
        }
    } catch (err) {
        showToast('Failed to delete player.', 'error');
    }
}

async function checkSmtpStatus() {
    try {
        const res = await fetch('/api/smtp/status');
        const data = await res.json();

        elements.smtpStatusBadge.classList.remove('checking', 'connected', 'disconnected');

        if (data.configured) {
            elements.smtpStatusBadge.classList.add('connected');
            elements.smtpStatusText.textContent = `SMTP Ready (${data.sender_email})`;
            elements.alertBanner.classList.add('hidden');
        } else {
            elements.smtpStatusBadge.classList.add('disconnected');
            elements.smtpStatusText.textContent = 'SMTP Unconfigured';
            elements.alertMessage.textContent = 'Gmail credentials missing in .env! Set GMAIL_ADDRESS and GMAIL_APP_PASSWORD before starting a game.';
            elements.alertBanner.classList.remove('hidden');
        }
    } catch (err) {
        elements.smtpStatusBadge.classList.add('disconnected');
        elements.smtpStatusText.textContent = 'SMTP Status Unknown';
    }
}

function renderRosterTable() {
    elements.playersTableBody.innerHTML = '';

    if (state.players.length === 0) {
        elements.playersTableBody.appendChild(elements.emptyRow);
        elements.totalRosterBadge.textContent = '0 Total';
        updateRosterStats();
        return;
    }

    elements.totalRosterBadge.textContent = `${state.players.length} Total`;

    state.players.forEach(player => {
        const tr = document.createElement('tr');
        tr.dataset.playerId = player.id;
        tr.dataset.name = player.name.toLowerCase();
        tr.dataset.email = player.email.toLowerCase();

        const tdName = document.createElement('td');
        tdName.className = 'player-name-cell';
        tdName.textContent = player.name;

        const tdEmail = document.createElement('td');
        tdEmail.className = 'player-email-cell';
        tdEmail.textContent = player.email;

        const tdToggle = document.createElement('td');
        tdToggle.className = 'text-center';
        const labelSwitch = document.createElement('label');
        labelSwitch.className = 'switch';
        const inputCheck = document.createElement('input');
        inputCheck.type = 'checkbox';
        inputCheck.checked = player.in_game;
        inputCheck.addEventListener('change', (e) => {
            handleTogglePlayer(player.id, e.target.checked);
        });
        const spanSlider = document.createElement('span');
        spanSlider.className = 'slider';
        labelSwitch.appendChild(inputCheck);
        labelSwitch.appendChild(spanSlider);
        tdToggle.appendChild(labelSwitch);

        const tdAction = document.createElement('td');
        tdAction.className = 'text-right';
        const btnDelete = document.createElement('button');
        btnDelete.className = 'btn btn-danger-outline';
        btnDelete.innerHTML = '🗑️ Delete';
        btnDelete.title = `Delete ${player.name}`;
        btnDelete.addEventListener('click', () => handleDeletePlayer(player.id, player.name));
        tdAction.appendChild(btnDelete);

        tr.appendChild(tdName);
        tr.appendChild(tdEmail);
        tr.appendChild(tdToggle);
        tr.appendChild(tdAction);
        elements.playersTableBody.appendChild(tr);
    });

    filterRosterRows();
    updateRosterStats();
}

function updateRosterStats() {
    const active = state.players.filter(p => p.in_game).length;
    const inactive = state.players.length - active;
    elements.activeInGameCount.textContent = active;
    elements.inactiveCount.textContent = inactive;
}

function filterRosterRows() {
    const term = elements.rosterSearch.value.trim().toLowerCase();
    const rows = elements.playersTableBody.querySelectorAll('tr[data-player-id]');
    rows.forEach(row => {
        const name = row.dataset.name || '';
        const email = row.dataset.email || '';
        row.style.display = (name.includes(term) || email.includes(term)) ? '' : 'none';
    });
}

// ==========================================================================
// Game Execution, Delivery Status, Retry & Reveal
// ==========================================================================

function openConfirmModal() {
    const current = getCurrentGameMeta();
    const activeCount = state.players.filter(p => p.in_game).length;
    const gameName = current ? current.name : state.currentGameId;

    elements.confirmModalTitle.textContent = `Confirm ${gameName} Assignment`;
    elements.confirmIconBox.textContent = current ? current.icon : '🎲';
    elements.confirmGameMode.textContent = gameName;
    elements.confirmActiveCount.textContent = `${activeCount} players`;
    elements.confirmBreakdownText.textContent = state.currentCountsSummary || `${activeCount} active players`;

    if (current && current.allow_reveal === false) {
        elements.confirmPrivacyNotice.innerHTML =
            '🔒 <strong>Strict Privacy:</strong> As the host, you will NEVER see any assigned Mafia roles. Only delivery status (Sent/Failed) will be shown.';
    } else {
        elements.confirmPrivacyNotice.innerHTML =
            '🔒 <strong>Zero-Leak Protection:</strong> Secrets stay in server memory only until you explicitly click "End Game &amp; Reveal".';
    }

    openModal('confirmModal');
}

async function triggerStartGame() {
    closeModal('confirmModal');
    openDeliveryModalInProgress();

    const settings = collectCurrentSettings();
    try {
        const res = await fetch('/api/game/start', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ game_id: state.currentGameId, settings })
        });
        const data = await res.json();

        if (!data.success) {
            renderDeliveryFailure(data.error || (data.errors && data.errors[0]) || 'Failed to start game.');
            return;
        }

        state.activeGame = {
            has_active_game: true,
            game_id: data.game_id,
            game_name: data.game_name,
            allow_reveal: data.allow_reveal,
            show_starter_player: data.show_starter_player,
            starter_player: data.starter_player,
            results: data.results,
            summary: data.summary,
            revealed: false,
            reveal: null
        };
        updateActiveGameBanner();
        renderActiveGameModal(state.activeGame);
    } catch (err) {
        renderDeliveryFailure('Network or server connection failed while sending emails.');
    }
}

async function checkActiveGameStatus() {
    try {
        const res = await fetch('/api/game/status');
        const data = await res.json();
        if (data.has_active_game) {
            state.activeGame = data;
            updateActiveGameBanner();
        } else {
            state.activeGame = null;
            updateActiveGameBanner();
        }
    } catch (err) {
        console.error('Failed to check game status:', err);
    }
}

function updateActiveGameBanner() {
    if (!state.activeGame || !state.activeGame.has_active_game) {
        elements.activeGameBanner.classList.add('hidden');
        return;
    }

    const g = state.activeGame;
    elements.activeGameBanner.classList.remove('hidden');
    elements.activeGameBannerTitle.textContent = `${g.game_name} in Progress`;
    elements.activeGameBannerSubtext.textContent = g.revealed
        ? 'Game concluded — answers revealed.'
        : `${g.summary.sent}/${g.summary.total} secret emails delivered — play offline!`;

    if (g.allow_reveal && !g.revealed) {
        elements.btnBannerReveal.classList.remove('hidden');
    } else {
        elements.btnBannerReveal.classList.add('hidden');
    }
}

function openDeliveryModalInProgress() {
    const current = getCurrentGameMeta();
    elements.deliveryModalTitle.textContent = `${current ? current.name : 'Game'} — Email Delivery Status`;
    elements.deliveryTableBody.innerHTML = '';
    elements.deliveryStatusBanner.className = 'delivery-banner in-progress';
    elements.deliverySpinner.classList.remove('hidden');
    elements.deliveryBannerHeading.textContent = 'Sending Secret Emails...';
    elements.deliveryBannerSubtext.textContent = 'Delivering individual emails via Gmail SMTP with no delay.';
    elements.starterPlayerCallout.classList.add('hidden');
    elements.deliveryTableSection.classList.remove('hidden');
    elements.revealDetailsContainer.classList.add('hidden');
    elements.btnRetryFailed.classList.add('hidden');
    elements.btnRevealGame.classList.add('hidden');
    openModal('deliveryModal');
}

function renderDeliveryFailure(errorMessage) {
    elements.deliverySpinner.classList.add('hidden');
    elements.deliveryStatusBanner.className = 'delivery-banner has-errors';
    elements.deliveryBannerHeading.textContent = 'Email Dispatch Failed';
    elements.deliveryBannerSubtext.textContent = errorMessage;
}

function renderActiveGameModal(gameData) {
    elements.deliverySpinner.classList.add('hidden');
    elements.deliveryModalTitle.textContent = `${gameData.game_name} — ${gameData.revealed ? 'Answers Revealed' : 'Delivery Status'}`;

    const summary = gameData.summary || { total: 0, sent: 0, failed: 0 };
    const hasFailures = summary.failed > 0;

    if (gameData.revealed && gameData.allow_reveal && gameData.reveal) {
        elements.deliveryStatusBanner.className = 'delivery-banner success';
        elements.deliveryBannerHeading.textContent = `${gameData.game_name} — Secrets Revealed`;
        elements.deliveryBannerSubtext.textContent = 'Game has concluded. Press New Game when ready for the next round.';
        elements.starterPlayerCallout.classList.add('hidden');
        elements.deliveryTableSection.classList.add('hidden');
        elements.btnRetryFailed.classList.add('hidden');
        elements.btnRevealGame.classList.add('hidden');
        renderRevealDetails(gameData.reveal);
        elements.revealDetailsContainer.classList.remove('hidden');
        return;
    }

    elements.deliveryTableSection.classList.remove('hidden');
    elements.revealDetailsContainer.classList.add('hidden');

    if (hasFailures) {
        elements.deliveryStatusBanner.className = 'delivery-banner has-errors';
        elements.deliveryBannerHeading.textContent = `Completed with ${summary.failed} Failed Delivery(s)`;
        elements.deliveryBannerSubtext.textContent = `${summary.sent} of ${summary.total} emails sent successfully. Retry failed recipients below.`;
        elements.btnRetryFailed.classList.remove('hidden');
    } else {
        elements.deliveryStatusBanner.className = 'delivery-banner success';
        elements.deliveryBannerHeading.textContent = 'All Secret Emails Sent Successfully!';
        elements.deliveryBannerSubtext.textContent = `All ${summary.sent} active players have received their secret email.`;
        elements.btnRetryFailed.classList.add('hidden');
    }

    // Starter player callout ONLY for games with SHOW_STARTER_PLAYER=true (Spyfall/Undercover)
    if (gameData.show_starter_player && gameData.starter_player) {
        elements.starterPlayerName.textContent = gameData.starter_player;
        elements.starterPlayerCallout.classList.remove('hidden');
    } else {
        elements.starterPlayerCallout.classList.add('hidden');
    }

    // Reveal button ONLY for games with ALLOW_REVEAL=true (NEVER for Mafia)
    if (gameData.allow_reveal) {
        elements.btnRevealGame.classList.remove('hidden');
    } else {
        elements.btnRevealGame.classList.add('hidden');
    }

    // Render Delivery Table (Name, Email, Status, Details/Retry — NEVER secrets)
    elements.deliveryTableBody.innerHTML = '';
    (gameData.results || []).forEach(item => {
        const tr = document.createElement('tr');
        const isSent = item.status === 'sent';

        const tdName = document.createElement('td');
        tdName.className = 'player-name-cell';
        tdName.textContent = item.name;

        const tdEmail = document.createElement('td');
        tdEmail.className = 'player-email-cell';
        tdEmail.textContent = item.email;

        const tdStatus = document.createElement('td');
        tdStatus.className = 'text-center';
        const badge = document.createElement('span');
        badge.className = `badge ${isSent ? 'badge-sent' : 'badge-failed'}`;
        badge.textContent = isSent ? '✓ Sent' : '✗ Failed';
        tdStatus.appendChild(badge);

        const tdDetails = document.createElement('td');
        tdDetails.style.fontSize = '12px';
        if (isSent) {
            tdDetails.style.color = 'var(--pill-doctor-text)';
            tdDetails.textContent = 'Delivered to recipient';
        } else {
            const errSpan = document.createElement('div');
            errSpan.style.color = 'var(--pill-mafia-text)';
            errSpan.style.marginBottom = '4px';
            errSpan.textContent = item.error || 'Delivery failed';

            const retryBtn = document.createElement('button');
            retryBtn.type = 'button';
            retryBtn.className = 'btn btn-ghost btn-xs';
            retryBtn.textContent = '🔄 Retry';
            retryBtn.addEventListener('click', () => triggerRetryFailed(item.player_id));

            tdDetails.appendChild(errSpan);
            tdDetails.appendChild(retryBtn);
        }

        tr.appendChild(tdName);
        tr.appendChild(tdEmail);
        tr.appendChild(tdStatus);
        tr.appendChild(tdDetails);
        elements.deliveryTableBody.appendChild(tr);
    });
}

async function triggerRetryFailed(playerId = null) {
    elements.btnRetryFailed.disabled = true;
    elements.deliveryStatusBanner.className = 'delivery-banner in-progress';
    elements.deliverySpinner.classList.remove('hidden');
    elements.deliveryBannerHeading.textContent = 'Retrying Failed Deliveries...';
    elements.deliveryBannerSubtext.textContent = 'Contacting Gmail SMTP to retry failed recipient(s).';

    try {
        const res = await fetch('/api/game/retry', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ player_id: playerId })
        });
        const data = await res.json();

        if (data.success && state.activeGame) {
            state.activeGame.results = data.results;
            state.activeGame.summary = data.summary;
            updateActiveGameBanner();
            renderActiveGameModal(state.activeGame);
            showToast('Email retry completed.', 'success');
        } else {
            showToast(data.error || 'Retry failed.', 'error');
        }
    } catch (err) {
        showToast('Network error while retrying.', 'error');
    } finally {
        elements.btnRetryFailed.disabled = false;
    }
}

async function handleRevealGame() {
    if (!state.activeGame || !state.activeGame.allow_reveal) return;

    if (!confirm('Are you sure you want to End Game & Reveal all secret identities/words?')) {
        return;
    }

    try {
        const res = await fetch('/api/game/reveal', { method: 'POST' });
        const data = await res.json();
        if (data.success) {
            state.activeGame.revealed = true;
            state.activeGame.reveal = data.reveal;
            updateActiveGameBanner();
            renderActiveGameModal(state.activeGame);
            openModal('deliveryModal');
            showToast('Game concluded — answers revealed!', 'success');
        } else {
            showToast(data.error || 'Failed to reveal game.', 'error');
        }
    } catch (err) {
        showToast('Network error while revealing game.', 'error');
    }
}

function renderRevealDetails(reveal) {
    if (!reveal) return;

    if (reveal.game_id === 'spyfall') {
        elements.revealDetailsContainer.innerHTML = `
            <div class="reveal-secret-card">
                <div class="reveal-secret-label">Secret Location (${escapeHtml(reveal.category || 'General')})</div>
                <div class="reveal-secret-value">${escapeHtml(reveal.secret_answer || 'Unknown')}</div>
            </div>
            <div class="reveal-roles-grid">
                <div class="reveal-card spy-card">
                    <div class="reveal-card-title">
                        <span>🕵️ Spy / Spies</span>
                        <span class="badge badge-failed">${reveal.spies.length}</span>
                    </div>
                    <ul class="reveal-list">
                        ${reveal.spies.map(s => `<li><strong>${escapeHtml(s)}</strong><span class="badge badge-failed">SPY</span></li>`).join('')}
                    </ul>
                </div>
                <div class="reveal-card">
                    <div class="reveal-card-title">
                        <span>🏛️ Citizens</span>
                        <span class="badge badge-neutral">${reveal.non_spies.length}</span>
                    </div>
                    <ul class="reveal-list">
                        ${reveal.non_spies.map(ns => `
                            <li>
                                <span>${escapeHtml(ns.name)}</span>
                                ${ns.role ? `<span class="badge badge-count">${escapeHtml(ns.role)}</span>` : `<span class="badge badge-neutral">Location</span>`}
                            </li>
                        `).join('')}
                    </ul>
                </div>
            </div>
        `;
    } else if (reveal.game_id === 'undercover') {
        elements.revealDetailsContainer.innerHTML = `
            <div class="reveal-secret-card">
                <div class="reveal-secret-label">Secret Word Pair (${escapeHtml(reveal.category || 'General')})</div>
                <div style="display: flex; justify-content: space-around; align-items: center; margin-top: 10px; gap: 12px; flex-wrap: wrap;">
                    <div>
                        <div style="font-size: 12px; color: var(--text-secondary); text-transform: uppercase;">Civilians' Word</div>
                        <div style="font-size: 22px; font-weight: 800;">${escapeHtml(reveal.civilian_word || '')}</div>
                    </div>
                    <div style="font-size: 16px; color: var(--text-muted);">vs</div>
                    <div>
                        <div style="font-size: 12px; color: var(--pill-mafia-text); text-transform: uppercase;">Undercover Word</div>
                        <div style="font-size: 22px; font-weight: 800; color: var(--accent-red);">${escapeHtml(reveal.undercover_word || '')}</div>
                    </div>
                </div>
            </div>
            <div class="reveal-roles-grid">
                <div class="reveal-card spy-card">
                    <div class="reveal-card-title">
                        <span>🎭 Undercover</span>
                        <span class="badge badge-failed">${reveal.undercover.length}</span>
                    </div>
                    <ul class="reveal-list">
                        ${reveal.undercover.map(u => `<li><strong>${escapeHtml(u)}</strong><span class="badge badge-failed">${escapeHtml(reveal.undercover_word)}</span></li>`).join('')}
                    </ul>
                </div>
                <div class="reveal-card">
                    <div class="reveal-card-title">
                        <span>👥 Civilians</span>
                        <span class="badge badge-neutral">${reveal.civilians.length}</span>
                    </div>
                    <ul class="reveal-list">
                        ${reveal.civilians.map(c => `<li><span>${escapeHtml(c)}</span><span class="badge badge-count">${escapeHtml(reveal.civilian_word)}</span></li>`).join('')}
                    </ul>
                </div>
            </div>
            ${reveal.mr_white ? `
                <div class="reveal-card" style="margin-top: 12px; border-color: var(--pill-citizen-border);">
                    <div class="reveal-card-title">
                        <span>🃏 Mr. White (Blank Word)</span>
                        <span class="badge badge-neutral">No Word</span>
                    </div>
                    <ul class="reveal-list">
                        <li><strong>${escapeHtml(reveal.mr_white)}</strong><span class="badge badge-neutral">Mr. White</span></li>
                    </ul>
                </div>
            ` : ''}
        `;
    }
}

async function handleNewGame() {
    if (!confirm('Start a New Game? This wipes the previous assignment from server memory while keeping your saved player roster intact.')) {
        return;
    }

    try {
        const res = await fetch('/api/game/new', { method: 'POST' });
        const data = await res.json();
        if (data.success) {
            state.activeGame = null;
            updateActiveGameBanner();
            closeModal('deliveryModal');
            showToast('New game ready. Previous assignment wiped.', 'success');
        }
    } catch (err) {
        showToast('Failed to reset game.', 'error');
    }
}

// ==========================================================================
// Modal, Escaping & Toast Helpers
// ==========================================================================

function openModal(id) {
    const modal = document.getElementById(id);
    if (modal) modal.classList.remove('hidden');
}

function closeModal(id) {
    const modal = document.getElementById(id);
    if (modal) modal.classList.add('hidden');
}

function escapeHtml(str) {
    if (str === null || str === undefined) return '';
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}

function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;

    let icon = 'ℹ️';
    if (type === 'success') icon = '✅';
    if (type === 'error') icon = '❌';
    if (type === 'warning') icon = '⏰';

    toast.innerHTML = `<span>${icon}</span> <span>${escapeHtml(message)}</span>`;
    elements.toastContainer.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateY(8px)';
        setTimeout(() => toast.remove(), 250);
    }, 3500);
}

// ==========================================================================
// Discussion Timer / Stopwatch Implementation (Default: 100 Seconds)
// ==========================================================================

const DEFAULT_TIMER_SECONDS = 100;

const timerState = {
    totalSeconds: DEFAULT_TIMER_SECONDS,
    remainingSeconds: DEFAULT_TIMER_SECONDS,
    isRunning: false,
    soundEnabled: true,
    intervalId: null
};

function initTimer() {
    elements.btnTimerStartPause.addEventListener('click', toggleTimer);
    elements.btnFocusTimerStartPause.addEventListener('click', toggleTimer);

    elements.btnTimerReset.addEventListener('click', resetTimer);
    elements.btnFocusTimerReset.addEventListener('click', resetTimer);

    elements.btnTimerSub10.addEventListener('click', () => adjustTimerSeconds(-10));
    elements.btnTimerAdd30.addEventListener('click', () => adjustTimerSeconds(30));
    elements.btnTimerAdd60.addEventListener('click', () => adjustTimerSeconds(60));
    elements.btnFocusTimerSub10.addEventListener('click', () => adjustTimerSeconds(-10));
    elements.btnFocusTimerAdd30.addEventListener('click', () => adjustTimerSeconds(30));

    document.querySelectorAll('.btn-preset').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const sec = parseInt(e.target.dataset.seconds, 10);
            if (!isNaN(sec) && sec > 0) {
                setTimerTotalDuration(sec);
            }
        });
    });

    elements.btnSetCustomTimer.addEventListener('click', () => {
        const sec = parseInt(elements.timerCustomInput.value, 10);
        if (!isNaN(sec) && sec >= 5 && sec <= 999) {
            setTimerTotalDuration(sec);
            showToast(`Discussion timer set to ${sec} seconds.`, 'info');
        } else {
            showToast('Please enter a duration between 5 and 999 seconds.', 'error');
        }
    });

    elements.btnHeaderTimer.addEventListener('click', () => openModal('focusTimerModal'));
    elements.btnTimerExpand.addEventListener('click', () => openModal('focusTimerModal'));
    elements.btnTimerSound.addEventListener('click', toggleTimerSound);

    document.addEventListener('keydown', (e) => {
        if (!elements.focusTimerModal.classList.contains('hidden')) {
            if (e.code === 'Space' && e.target.tagName !== 'INPUT') {
                e.preventDefault();
                toggleTimer();
            } else if ((e.key === 'r' || e.key === 'R') && e.target.tagName !== 'INPUT') {
                e.preventDefault();
                resetTimer();
            }
        }
    });

    updateTimerDisplay();
}

function toggleTimer() {
    if (timerState.isRunning) {
        pauseTimer();
    } else {
        startTimer();
    }
}

function startTimer() {
    if (timerState.remainingSeconds <= 0) {
        timerState.remainingSeconds = timerState.totalSeconds;
    }
    timerState.isRunning = true;
    updateTimerControlsUI();

    if (timerState.intervalId) {
        clearInterval(timerState.intervalId);
    }

    timerState.intervalId = setInterval(() => {
        if (timerState.remainingSeconds > 0) {
            timerState.remainingSeconds--;
            updateTimerDisplay();
            if (timerState.remainingSeconds === 0) {
                handleTimerFinished();
            }
        }
    }, 1000);

    updateTimerDisplay();
}

function pauseTimer() {
    timerState.isRunning = false;
    if (timerState.intervalId) {
        clearInterval(timerState.intervalId);
        timerState.intervalId = null;
    }
    updateTimerControlsUI();
    updateTimerDisplay();
}

function resetTimer() {
    pauseTimer();
    timerState.totalSeconds = DEFAULT_TIMER_SECONDS;
    timerState.remainingSeconds = DEFAULT_TIMER_SECONDS;

    if (elements.timerCustomInput) {
        elements.timerCustomInput.value = DEFAULT_TIMER_SECONDS;
    }

    document.querySelectorAll('.btn-preset').forEach(btn => {
        const btnSec = parseInt(btn.dataset.seconds, 10);
        btn.classList.toggle('active', btnSec === DEFAULT_TIMER_SECONDS);
    });

    updateTimerDisplay();
}

function adjustTimerSeconds(delta) {
    timerState.remainingSeconds = Math.max(0, timerState.remainingSeconds + delta);
    if (timerState.remainingSeconds > timerState.totalSeconds) {
        timerState.totalSeconds = timerState.remainingSeconds;
    }
    updateTimerDisplay();
}

function setTimerTotalDuration(seconds) {
    pauseTimer();
    timerState.totalSeconds = seconds;
    timerState.remainingSeconds = seconds;
    elements.timerCustomInput.value = seconds;

    document.querySelectorAll('.btn-preset').forEach(btn => {
        const btnSec = parseInt(btn.dataset.seconds, 10);
        btn.classList.toggle('active', btnSec === seconds);
    });

    updateTimerDisplay();
}

function handleTimerFinished() {
    pauseTimer();
    updateTimerDisplay();
    if (timerState.soundEnabled) {
        playTimerAlertSound();
    }
    showToast("Time's up! Discussion phase has concluded.", 'warning');
}

function toggleTimerSound() {
    timerState.soundEnabled = !timerState.soundEnabled;
    elements.btnTimerSound.textContent = timerState.soundEnabled ? '🔊' : '🔇';
    elements.btnTimerSound.title = timerState.soundEnabled ? 'Sound alert enabled' : 'Sound alert muted';
    showToast(timerState.soundEnabled ? 'Timer sound enabled.' : 'Timer sound muted.', 'info');
}

function formatTime(totalSeconds) {
    const mins = Math.floor(totalSeconds / 60);
    const secs = totalSeconds % 60;
    return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

function updateTimerDisplay() {
    const timeFormatted = formatTime(timerState.remainingSeconds);
    const pct = timerState.totalSeconds > 0
        ? Math.max(0, Math.min(100, (timerState.remainingSeconds / timerState.totalSeconds) * 100))
        : 0;

    elements.timerDisplay.textContent = timeFormatted;
    elements.headerTimerText.textContent = timeFormatted;
    elements.focusTimerDisplay.textContent = timeFormatted;

    elements.timerProgressBar.style.width = `${pct}%`;
    elements.focusTimerProgressBar.style.width = `${pct}%`;

    const isFinished = timerState.remainingSeconds === 0;
    const isDanger = timerState.remainingSeconds > 0 && timerState.remainingSeconds <= 10;
    const isWarning = timerState.remainingSeconds > 10 && timerState.remainingSeconds <= 30;

    elements.timerProgressBar.classList.remove('warning', 'danger');
    elements.focusTimerProgressBar.classList.remove('warning', 'danger');
    elements.focusTimerDisplay.classList.remove('warning', 'danger');

    if (isDanger) {
        elements.timerProgressBar.classList.add('danger');
        elements.focusTimerProgressBar.classList.add('danger');
        elements.focusTimerDisplay.classList.add('danger');
    } else if (isWarning) {
        elements.timerProgressBar.classList.add('warning');
        elements.focusTimerProgressBar.classList.add('warning');
        elements.focusTimerDisplay.classList.add('warning');
    }

    const pillClass = isFinished
        ? 'finished'
        : (timerState.isRunning ? 'running' : (timerState.remainingSeconds < timerState.totalSeconds ? 'paused' : 'ready'));

    const pillText = isFinished
        ? "Time's Up!"
        : (timerState.isRunning ? 'Discussing...' : (timerState.remainingSeconds < timerState.totalSeconds ? 'Paused' : 'Ready'));

    [elements.timerStatusPill, elements.focusTimerStatusPill].forEach(pill => {
        pill.className = `timer-status-pill ${pillClass}`;
        pill.textContent = pillText;
    });

    updateTimerControlsUI();
}

function updateTimerControlsUI() {
    const playIcon = timerState.isRunning ? '⏸' : '▶';
    const playText = timerState.isRunning
        ? 'Pause'
        : (timerState.remainingSeconds < timerState.totalSeconds && timerState.remainingSeconds > 0 ? 'Resume' : 'Start');

    elements.timerPlayIcon.textContent = playIcon;
    elements.timerPlayText.textContent = playText;
    elements.focusTimerPlayIcon.textContent = playIcon;
    elements.focusTimerPlayText.textContent = playText;
}

function playTimerAlertSound() {
    try {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (!AudioCtx) return;
        const ctx = new AudioCtx();

        const playChime = (freq, startTime, duration) => {
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.type = 'sine';
            osc.frequency.setValueAtTime(freq, ctx.currentTime + startTime);
            gain.gain.setValueAtTime(0.25, ctx.currentTime + startTime);
            gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + startTime + duration);
            osc.connect(gain);
            gain.connect(ctx.destination);
            osc.start(ctx.currentTime + startTime);
            osc.stop(ctx.currentTime + startTime + duration);
        };

        playChime(698.46, 0.0, 0.35);
        playChime(880.00, 0.2, 0.40);
        playChime(1046.50, 0.45, 0.70);
    } catch (err) {
        console.warn('Audio alert could not be played:', err);
    }
}

// ==========================================================================
// Start-Player Spinner Wheel (Spyfall & Undercover Only)
// ==========================================================================

const SPINNER_COLORS = [
    '#3b82f6', '#ef4444', '#10b981', '#f59e0b',
    '#8b5cf6', '#ec4899', '#06b6d4', '#f97316',
    '#6366f1', '#14b8a6', '#e11d48', '#84cc16'
];

const spinnerState = {
    currentAngle: 0,
    isSpinning: false,
    soundEnabled: true,
    lastWinner: null,
    audioCtx: null
};

function initSpinner() {
    elements.btnSpinWheel.addEventListener('click', spinStartPlayerWheel);
    elements.btnFocusSpinWheel.addEventListener('click', spinStartPlayerWheel);
    elements.btnHeaderSpinner.addEventListener('click', () => {
        openModal('focusSpinnerModal');
        drawSpinnerWheels();
    });
    elements.btnSpinnerExpand.addEventListener('click', () => {
        openModal('focusSpinnerModal');
        drawSpinnerWheels();
    });
    elements.btnSpinnerSound.addEventListener('click', () => {
        spinnerState.soundEnabled = !spinnerState.soundEnabled;
        elements.btnSpinnerSound.textContent = spinnerState.soundEnabled ? '🔊' : '🔇';
        showToast(spinnerState.soundEnabled ? 'Spinner sound enabled.' : 'Spinner sound muted.', 'info');
    });

    drawSpinnerWheels();
}

function getSpinnerPlayers() {
    return state.players.filter(p => p.in_game);
}

function getSecureRandomUnit() {
    if (window.crypto && window.crypto.getRandomValues) {
        const arr = new Uint32Array(1);
        window.crypto.getRandomValues(arr);
        return arr[0] / (0xffffffff + 1);
    }
    return Math.random();
}

function getSliceIndexAtPointer(angle, count) {
    if (count <= 0) return -1;
    const sliceAngle = (2 * Math.PI) / count;
    const pointerAngle = 1.5 * Math.PI; // Top 12 o'clock
    const rel = (((pointerAngle - angle) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
    return Math.floor(rel / sliceAngle) % count;
}

function drawWheelOnCanvas(canvas, size, players) {
    if (!canvas) return;
    const dpr = window.devicePixelRatio || 1;
    if (canvas.width !== size * dpr || canvas.height !== size * dpr) {
        canvas.width = size * dpr;
        canvas.height = size * dpr;
        canvas.style.width = `${size}px`;
        canvas.style.height = `${size}px`;
    }

    const ctx = canvas.getContext('2d');
    ctx.save();
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, size, size);

    const cx = size / 2;
    const cy = size / 2;
    const radius = size / 2 - 6;

    if (players.length === 0) {
        ctx.beginPath();
        ctx.arc(cx, cy, radius, 0, 2 * Math.PI);
        ctx.fillStyle = '#1e293b';
        ctx.fill();
        ctx.lineWidth = 3;
        ctx.strokeStyle = '#334155';
        ctx.stroke();

        ctx.fillStyle = '#94a3b8';
        ctx.font = '600 13px sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText('No active players', cx, cy);
        ctx.restore();
        return;
    }

    const sliceAngle = (2 * Math.PI) / players.length;
    const fontSize = players.length > 10 ? 11 : (size >= 340 ? 15 : 13);

    players.forEach((player, idx) => {
        const start = spinnerState.currentAngle + idx * sliceAngle;
        const end = start + sliceAngle;

        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.arc(cx, cy, radius, start, end);
        ctx.closePath();
        ctx.fillStyle = SPINNER_COLORS[idx % SPINNER_COLORS.length];
        ctx.fill();

        ctx.lineWidth = 2;
        ctx.strokeStyle = 'rgba(15, 23, 42, 0.65)';
        ctx.stroke();

        // Draw player name radially inside slice
        ctx.save();
        ctx.translate(cx, cy);
        ctx.rotate(start + sliceAngle / 2);
        ctx.textAlign = 'right';
        ctx.textBaseline = 'middle';
        ctx.fillStyle = '#ffffff';
        ctx.font = `700 ${fontSize}px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`;
        ctx.shadowColor = 'rgba(0, 0, 0, 0.5)';
        ctx.shadowBlur = 3;

        const maxLen = size >= 340 ? 15 : 12;
        const label = player.name.length > maxLen ? `${player.name.slice(0, maxLen - 1)}…` : player.name;
        ctx.fillText(label, radius - 14, 0);
        ctx.restore();
    });

    // Outer ring
    ctx.beginPath();
    ctx.arc(cx, cy, radius, 0, 2 * Math.PI);
    ctx.lineWidth = 4;
    ctx.strokeStyle = '#f8fafc';
    ctx.stroke();

    // Center hub
    ctx.beginPath();
    ctx.arc(cx, cy, size >= 340 ? 22 : 16, 0, 2 * Math.PI);
    ctx.fillStyle = '#0f172a';
    ctx.fill();
    ctx.lineWidth = 3;
    ctx.strokeStyle = '#f59e0b';
    ctx.stroke();

    ctx.restore();
}

function drawSpinnerWheels() {
    const players = getSpinnerPlayers();
    drawWheelOnCanvas(elements.spinnerCanvas, 260, players);
    drawWheelOnCanvas(elements.focusSpinnerCanvas, 360, players);

    const canSpin = !spinnerState.isSpinning && players.length >= 2;
    elements.btnSpinWheel.disabled = !canSpin;
    elements.btnFocusSpinWheel.disabled = !canSpin;

    if (players.length < 2 && !spinnerState.isSpinning) {
        elements.spinnerResultBox.classList.remove('winner');
        elements.focusSpinnerResultBox.classList.remove('winner');
        elements.spinnerWinnerName.textContent = 'Need 2+ active players';
        elements.focusSpinnerWinnerName.textContent = 'Need 2+ active players';
    } else if (!spinnerState.isSpinning && !spinnerState.lastWinner) {
        elements.spinnerWinnerName.textContent = 'Spin to pick starter';
        elements.focusSpinnerWinnerName.textContent = 'Spin to pick starter';
    }
}

function playSpinnerTick() {
    if (!spinnerState.soundEnabled) return;
    try {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (!AudioCtx) return;
        if (!spinnerState.audioCtx) spinnerState.audioCtx = new AudioCtx();
        const ctx = spinnerState.audioCtx;
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = 'triangle';
        osc.frequency.setValueAtTime(720, ctx.currentTime);
        gain.gain.setValueAtTime(0.08, ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.035);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start(ctx.currentTime);
        osc.stop(ctx.currentTime + 0.035);
    } catch (e) {}
}

function spinStartPlayerWheel() {
    const players = getSpinnerPlayers();
    if (spinnerState.isSpinning || players.length < 2) return;

    spinnerState.isSpinning = true;
    spinnerState.lastWinner = null;
    elements.btnSpinWheel.disabled = true;
    elements.btnFocusSpinWheel.disabled = true;
    elements.spinnerResultBox.classList.remove('winner');
    elements.focusSpinnerResultBox.classList.remove('winner');
    elements.spinnerWinnerName.textContent = 'Spinning...';
    elements.focusSpinnerWinnerName.textContent = 'Spinning...';

    const startAngle = spinnerState.currentAngle;
    const extraSpins = (5 + Math.floor(getSecureRandomUnit() * 3)) * 2 * Math.PI;
    const randomOffset = getSecureRandomUnit() * 2 * Math.PI;
    const totalDelta = extraSpins + randomOffset;
    const durationMs = 3600;
    const startTime = performance.now();

    let lastSliceIdx = getSliceIndexAtPointer(startAngle, players.length);

    function step(now) {
        const elapsed = now - startTime;
        const t = Math.min(1, elapsed / durationMs);
        const eased = 1 - Math.pow(1 - t, 3); // Cubic ease-out

        spinnerState.currentAngle = startAngle + totalDelta * eased;
        drawWheelOnCanvas(elements.spinnerCanvas, 260, players);
        drawWheelOnCanvas(elements.focusSpinnerCanvas, 360, players);

        const curSlice = getSliceIndexAtPointer(spinnerState.currentAngle, players.length);
        if (curSlice !== lastSliceIdx) {
            lastSliceIdx = curSlice;
            playSpinnerTick();
        }

        if (t < 1) {
            requestAnimationFrame(step);
        } else {
            spinnerState.isSpinning = false;
            spinnerState.currentAngle = spinnerState.currentAngle % (2 * Math.PI);
            const winnerIdx = getSliceIndexAtPointer(spinnerState.currentAngle, players.length);
            const winner = players[winnerIdx];
            spinnerState.lastWinner = winner ? winner.name : null;

            drawSpinnerWheels();

            if (winner) {
                elements.spinnerWinnerName.textContent = `${winner.name} begins!`;
                elements.focusSpinnerWinnerName.textContent = `${winner.name} begins!`;
                elements.spinnerResultBox.classList.add('winner');
                elements.focusSpinnerResultBox.classList.add('winner');
                if (spinnerState.soundEnabled) {
                    playTimerAlertSound();
                }
                showToast(`🎯 ${winner.name} goes first!`, 'success');
            }
        }
    }

    requestAnimationFrame(step);
}
