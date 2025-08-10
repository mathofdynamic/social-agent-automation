// Social Agent Dashboard JavaScript (Enhanced)
console.log('=== DASHBOARD.JS LOADED ===');

class Dashboard {
  constructor() {
    console.log('=== DASHBOARD CONSTRUCTOR CALLED ===');
    this.websocket = null;
    this.isConnected = false;
    this.currentTaskList = null;
    this.currentTaskListId = null;
    this.executionStatus = { is_running: false, is_paused: false, progress: 0 };
    this.tasksConfirmed = false; // Add state tracking for task confirmation

    console.log('Dashboard constructor - tasksConfirmed initialized to:', this.tasksConfirmed);

    this.initializeEventListeners();
    this.connectWebSocket();
    this.loadDefaultRules();
    
    // Initialize task action buttons state
    this.updateTaskActionButtons();
    
    // Check if current task list is already confirmed
    this.checkTaskListConfirmationStatus();
  }

  initializeEventListeners() {
    console.log('=== INITIALIZING EVENT LISTENERS ===');
    
    const taskForm = document.getElementById('taskForm');
    if (taskForm) {
      taskForm.addEventListener('submit', (e) => {
        e.preventDefault();
        this.submitTaskRequest();
      });
    }

    // Test if buttons exist before binding events
    console.log('Checking button existence:');
    console.log('startBtn:', !!document.getElementById('startBtn'));
    console.log('confirmTasksBtn:', !!document.getElementById('confirmTasksBtn'));
    console.log('editTasksBtn:', !!document.getElementById('editTasksBtn'));

    // Add direct click listener to startBtn for debugging
    const startBtn = document.getElementById('startBtn');
    if (startBtn) {
      console.log('Adding direct click listener to startBtn');
      console.log('Start button details:', {
        element: startBtn,
        id: startBtn.id,
        className: startBtn.className,
        disabled: startBtn.disabled,
        style: startBtn.style.cssText,
        computedStyle: window.getComputedStyle(startBtn),
        offsetWidth: startBtn.offsetWidth,
        offsetHeight: startBtn.offsetHeight,
        clientWidth: startBtn.clientWidth,
        clientHeight: startBtn.clientHeight
      });
      startBtn.addEventListener('click', (e) => {
        console.log('=== DIRECT CLICK ON START BUTTON DETECTED ===');
        console.log('Event:', e);
        console.log('Button element:', startBtn);
        console.log('About to call startExecution()');
        this.startExecution();
      });
    } else {
      console.log('ERROR: startBtn element not found!');
    }

    this.bindClick('startBtn', () => this.startExecution());
    this.bindClick('stopBtn', () => this.stopExecution());
    this.bindClick('pauseBtn', () => this.pauseExecution());
    this.bindClick('resumeBtn', () => this.resumeExecution());
    this.bindClick('clearLogsBtn', () => this.clearLogs());

    document.querySelectorAll('.platform-checkbox').forEach(cb => cb.addEventListener('change', () => this.updatePlatformSelection()));

    this.bindClick('addRuleBtn', () => this.addCustomRule());
    this.bindClick('saveRulesBtn', () => this.saveRules());

    const cookieInput = document.getElementById('cookieFile');
    if (cookieInput) {
      cookieInput.addEventListener('change', (e) => this.handleCookieUpload(e.target.files[0]));
    }

    this.bindClick('confirmTasksBtn', () => this.confirmTaskList());
    this.bindClick('editTasksBtn', () => this.editTaskList());
    
    console.log('=== EVENT LISTENERS INITIALIZED ===');
  }

  bindClick(id, handler) {
    console.log(`=== BINDING CLICK FOR ${id} ===`);
    const el = document.getElementById(id);
    console.log(`Element for ${id}:`, el);
    if (el) {
      el.addEventListener('click', handler);
      console.log(`Successfully bound click event for ${id}`);
    } else {
      console.log(`Failed to bind click event for ${id} - element not found`);
    }
  }

  connectWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws`;

    this.websocket = new WebSocket(wsUrl);

    this.websocket.onopen = () => {
      this.isConnected = true;
      this.updateConnectionStatus(true);
      this.log('WebSocket connected', 'success');
    };

    this.websocket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        this.handleWebSocketMessage(data);
      } catch (e) {
        this.log('WS message parse error', 'warning');
      }
    };

    this.websocket.onclose = () => {
      this.isConnected = false;
      this.updateConnectionStatus(false);
      this.log('WebSocket disconnected', 'warning');
      setTimeout(() => this.connectWebSocket(), 5000);
    };

    this.websocket.onerror = () => this.log('WebSocket error', 'error');
  }

  handleWebSocketMessage(data) {
    switch (data.type) {
      case 'execution_status':
        this.updateExecutionStatus(data.data);
        break;
      case 'task_update':
        this.updateTaskStatus(data.data);
        break;
      case 'log_update':
        this.addLogEntry(data.data);
        break;
      case 'error':
        this.showError(data.data.message, data.data.context);
        break;
    }
  }

  async submitTaskRequest() {
    const prompt = document.getElementById('promptInput').value.trim();
    if (!prompt) { this.showError('Please enter a task prompt'); return; }

    const platforms = this.getSelectedPlatforms();
    const rules = this.getActiveRules();

    this.showLoading(true);
    this.log('Generating task list...', 'info');

    try {
      const response = await fetch('/api/tasks/plan', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt, platforms, rules })
      });
      const result = await response.json();
      if (!result.success) throw new Error(result.error || 'Failed to plan tasks');

      this.currentTaskListId = result.task_list_id;

      // Fetch full task list details
      const detailsRes = await fetch(`/api/tasks/${this.currentTaskListId}`);
      const taskList = await detailsRes.json();
      this.currentTaskList = taskList;
      this.displayTaskList(taskList);
      this.log('Task list generated successfully', 'success');
      
      // Reset confirmation state and show action buttons for new tasks
      this.tasksConfirmed = false;
      console.log('submitTaskRequest - Reset tasksConfirmed to false');
      this.updateTaskActionButtons();
    } catch (e) {
      this.showError(e.message || 'Network error');
    } finally {
      this.showLoading(false);
    }
  }

  displayTaskList(taskList) {
    const taskListContainer = document.getElementById('taskList');
    if (!taskListContainer) return;
    taskListContainer.innerHTML = '';

    taskList.tasks.forEach((task, index) => {
      const el = document.createElement('div');
      el.className = 'task-item';
      el.dataset.taskId = task.id;
      el.innerHTML = `
        <div class="task-header">
          <span class="task-number">${index + 1}</span>
          <span class="task-type">${task.type}</span>
          <span class="task-platform">${task.platform}</span>
        </div>
        <div class="task-description">${task.description}</div>
        ${task.content ? `<div class="task-content">${task.content}</div>` : ''}
        <div class="task-status pending">Pending</div>
      `;
      taskListContainer.appendChild(el);
    });

    const stats = document.getElementById('taskListStats');
    if (stats) {
      stats.innerHTML = `
        <div class="stat"><span class="stat-label">Total Tasks:</span><span class="stat-value">${taskList.tasks.length}</span></div>
        <div class="stat"><span class="stat-label">Estimated Time:</span><span class="stat-value">${taskList.estimated_duration} min</span></div>
        <div class="stat"><span class="stat-label">Platforms:</span><span class="stat-value">${taskList.platforms.join(', ')}</span></div>
      `;
    }

    const section = document.getElementById('taskListSection');
    if (section) section.style.display = 'block';
    
    // Reset confirmation state when new tasks are generated
    this.tasksConfirmed = false;
    console.log('displayTaskList - Reset tasksConfirmed to false');
    this.updateTaskActionButtons();
    
    // Check if this task list is already confirmed in the backend
    if (this.currentTaskListId) {
      this.checkTaskListConfirmationStatus();
    }
    
    // Add a note about confirmation requirement
    this.log('Tasks generated. Please review and confirm before execution.', 'info');
  }

  async confirmTaskList() {
    console.log('=== CONFIRM TASK LIST METHOD CALLED ===');
    if (!this.currentTaskListId) return this.showError('No task list to confirm');
    try {
      console.log('Confirming task list:', this.currentTaskListId);
      console.log('Current tasksConfirmed state:', this.tasksConfirmed);
      
      const res = await fetch(`/api/tasks/${this.currentTaskListId}/confirm`, { method: 'POST' });
      const result = await res.json();
      console.log('Confirmation response:', result);
      
      if (!result.success) throw new Error(result.error || 'Failed to confirm task list');
      this.log('Task list confirmed', 'success');
      
      // Fetch the updated status from the backend to ensure consistency
      await this.checkTaskListConfirmationStatus();
      
      this.updateControlButtons(true, false);
    } catch (e) { 
      console.error('Error confirming task list:', e);
      this.showError(e.message); 
    }
  }

  async startExecution() {
    console.log('=== START EXECUTION METHOD CALLED ===');
    console.log('startExecution called');
    console.log('Current state:', {
      currentTaskListId: this.currentTaskListId,
      tasksConfirmed: this.tasksConfirmed
    });
    
    if (!this.currentTaskListId) {
      console.log('No task list ID, showing error');
      this.showError('No task list to execute');
      return;
    }
    if (!this.tasksConfirmed) {
      console.log('Tasks not confirmed, showing error');
      this.showError('Please confirm tasks before starting execution');
      return;
    }
    
    console.log('Starting execution for task list:', this.currentTaskListId);
    
    try {
      console.log('Making API call to /api/tasks/${this.currentTaskListId}/execute');
      const res = await fetch(`/api/tasks/${this.currentTaskListId}/execute`, { method: 'POST' });
      console.log('API response received:', res);
      const result = await res.json();
      console.log('Execution response:', result);
      
      if (!result.success) throw new Error(result.error || 'Failed to start execution');
      this.log('Execution started', 'success');
      this.updateControlButtons(true, false);
    } catch (e) { 
      console.error('Error in startExecution:', e);
      this.showError(e.message); 
    }
  }

  async stopExecution() {
    try {
      const res = await fetch('/api/execution/stop', { method: 'POST' });
      const result = await res.json();
      if (result.success) { this.log('Execution stopped', 'info'); this.updateControlButtons(false, false); }
    } catch (e) { this.showError(e.message); }
  }

  async pauseExecution() {
    try {
      const res = await fetch('/api/execution/pause', { method: 'POST' });
      const result = await res.json();
      if (result.success) { this.log('Execution paused', 'warning'); this.updateControlButtons(true, true); }
    } catch (e) { this.showError(e.message); }
  }

  async resumeExecution() {
    try {
      const res = await fetch('/api/execution/resume', { method: 'POST' });
      const result = await res.json();
      if (result.success) { this.log('Execution resumed', 'info'); this.updateControlButtons(true, false); }
    } catch (e) { this.showError(e.message); }
  }

  updateExecutionStatus(status) {
    this.executionStatus = status;
    const bar = document.getElementById('progressBar');
    if (bar) { bar.style.width = `${status.progress ?? 0}%`; bar.textContent = `${Math.round(status.progress ?? 0)}%`; }

    const ind = document.getElementById('statusIndicator');
    const txt = document.getElementById('statusText');
    if (ind && txt) {
      const running = Boolean(status.is_running)
      const paused = Boolean(status.is_paused)
      ind.className = `status-indicator ${running ? 'running' : 'stopped'}`;
      txt.textContent = running ? (paused ? 'Paused' : 'Running') : 'Stopped';
    }
    this.updateControlButtons(status.is_running, status.is_paused);
    if (status.current_task) {
      const curr = document.getElementById('currentTask');
      if (curr) curr.textContent = status.current_task.description;
    }
  }

  updateTaskStatus(data) {
    const taskId = data.task_id;
    const status = data.status;
    const message = data.message;

    document.querySelectorAll('.task-item').forEach(el => {
      if (el.dataset.taskId === taskId) {
        const s = el.querySelector('.task-status');
        if (s) { s.className = `task-status ${status}`; s.textContent = status.charAt(0).toUpperCase() + status.slice(1); }
      }
    });
    this.log(message, status === 'completed' ? 'success' : status === 'failed' ? 'error' : 'info');
  }

  updateControlButtons(isRunning, isPaused = false) {
    const set = (id, disabled) => { const el = document.getElementById(id); if (el) el.disabled = disabled; }
    set('startBtn', isRunning);
    set('stopBtn', !isRunning);
    set('pauseBtn', !isRunning || isPaused);
    set('resumeBtn', !isRunning || !isPaused);
  }

  getSelectedPlatforms() {
    const arr = []; document.querySelectorAll('.platform-checkbox:checked').forEach(cb => arr.push(cb.value)); return arr;
  }

  getActiveRules() {
    const rules = [];
    document.querySelectorAll('.rule-item').forEach(el => {
      const active = el.querySelector('.rule-toggle input')?.checked;
      if (active) {
        rules.push({ id: el.dataset.ruleId, name: el.querySelector('.rule-name').textContent, content: el.querySelector('.rule-content').textContent })
      }
    });
    return rules;
  }

  loadDefaultRules() {
    const rulesContainer = document.getElementById('rulesList');
    if (!rulesContainer) return;
    const defaultRules = [
      { id: 'rule_001', name: 'Avoid Robot-like Text', description: 'Make content sound natural and human-like', content: 'Avoid robotic or overly formal language. Prefer contractions and natural phrasing.' },
      { id: 'rule_002', name: 'Subtle Promotion', description: 'Promote our platform subtly, not overtly', content: 'When relevant, mention our platform naturally in conversation without sounding like an ad.' },
      { id: 'rule_003', name: 'Avoid AI-like Responses', description: 'Avoid sounding like AI in comments or posts', content: 'Use personal experiences and opinions; avoid generic or overly perfect responses.' }
    ];

    rulesContainer.innerHTML = '';
    defaultRules.forEach(rule => {
      const el = document.createElement('div');
      el.className = 'rule-item active';
      el.dataset.ruleId = rule.id;
      el.innerHTML = `
        <div class="rule-header">
          <span class="rule-name">${rule.name}</span>
          <label class="rule-toggle"><input type="checkbox" checked><span class="toggle-slider"></span></label>
        </div>
        <div class="rule-description">${rule.description}</div>
        <div class="rule-content">${rule.content}</div>
      `;
      rulesContainer.appendChild(el);
    });
  }

  addCustomRule() {
    const name = prompt('Enter rule name:'); if (!name) return;
    const description = prompt('Enter rule description:'); if (!description) return;
    const content = prompt('Enter rule content:'); if (!content) return;
    const rulesContainer = document.getElementById('rulesList');
    const el = document.createElement('div');
    el.className = 'rule-item active';
    el.dataset.ruleId = `custom_${Date.now()}`;
    el.innerHTML = `
      <div class="rule-header">
        <span class="rule-name">${name}</span>
        <label class="rule-toggle"><input type="checkbox" checked><span class="toggle-slider"></span></label>
      </div>
      <div class="rule-description">${description}</div>
      <div class="rule-content">${content}</div>
    `;
    rulesContainer.appendChild(el);
  }

  saveRules() { this.showToast('Rules saved', 'success'); }

  async handleCookieUpload(file) {
    if (!file) return;
    try {
      const fd = new FormData();
      fd.append('cookies_file', file);
      const res = await fetch('/api/cookies/upload', { method: 'POST', body: fd });
      const result = await res.json();
      if (!result.success) throw new Error(result.error || 'Invalid cookie file');
      this.showToast('Cookies uploaded', 'success');
    } catch (e) { this.showError(e.message || 'Cookie upload failed'); }
  }

  clearLogs() {
    const c = document.getElementById('logContainer');
    if (c) c.innerHTML = '';
  }

  addLogEntry(entry) {
    const msg = entry?.message || JSON.stringify(entry);
    this.log(msg, 'info');
  }

  log(message, level = 'info') {
    const logContainer = document.getElementById('logContainer');
    if (!logContainer) return;
    const time = new Date().toLocaleTimeString();
    const el = document.createElement('div');
    el.className = `log-entry log-${level}`;
    el.innerHTML = `<span class="log-timestamp">${time}</span><span class="log-message">${message}</span>`;
    logContainer.appendChild(el);
    logContainer.scrollTop = logContainer.scrollHeight;
    while (logContainer.children.length > 200) logContainer.removeChild(logContainer.firstChild);
  }

  showError(message, context = null) { this._showAlert(`ERROR${context ? ` (${context})` : ''}: ${message}`, 'error'); }
  showToast(message, type = 'success') { this._showAlert(message, type === 'success' ? 'success' : 'info'); }

  _showAlert(message, type) {
    const alert = document.createElement('div');
    alert.className = `alert alert-${type}`;
    alert.innerHTML = `<span class="alert-message">${message}</span><button class="alert-close" onclick="this.parentElement.remove()">×</button>`;
    document.body.appendChild(alert);
    setTimeout(() => alert.remove(), 4000);
  }

  showLoading(show) {
    const overlay = document.getElementById('loadingIndicator');
    if (!overlay) return;
    overlay.style.display = show ? 'grid' : 'none';
  }

  updateConnectionStatus(connected) {
    const el = document.getElementById('connectionStatus');
    if (!el) return;
    el.className = `connection-status ${connected ? 'connected' : 'disconnected'}`;
    el.innerHTML = `<i class="fas fa-circle"></i> <span>${connected ? 'Connected' : 'Disconnected'}</span>`;
  }

  updatePlatformSelection() {
    const selected = this.getSelectedPlatforms();
    const el = document.getElementById('selectedPlatforms');
    if (el) el.textContent = selected.length > 0 ? selected.join(', ') : 'None selected';
  }

  updateTaskActionButtons() {
    console.log('updateTaskActionButtons called, tasksConfirmed:', this.tasksConfirmed);
    
    const confirmBtn = document.getElementById('confirmTasksBtn');
    const editBtn = document.getElementById('editTasksBtn');
    const taskActionsDiv = document.querySelector('.task-actions');
    
    console.log('Found elements:', { confirmBtn: !!confirmBtn, editBtn: !!editBtn, taskActionsDiv: !!taskActionsDiv });
    
    if (confirmBtn && editBtn) {
      console.log('Button elements found, current display values:', {
        confirmBtnDisplay: confirmBtn.style.display,
        editBtnDisplay: editBtn.style.display
      });
      
      if (this.tasksConfirmed) {
        console.log('Tasks are confirmed, hiding buttons');
        // Hide both buttons when tasks are confirmed
        confirmBtn.style.display = 'none';
        editBtn.style.display = 'none';
        
        console.log('After hiding, display values:', {
          confirmBtnDisplay: confirmBtn.style.display,
          editBtnDisplay: editBtn.style.display
        });
        
        // Add a confirmation indicator
        if (taskActionsDiv && !taskActionsDiv.querySelector('.confirmation-indicator')) {
          console.log('Adding confirmation indicator');
          const indicator = document.createElement('div');
          indicator.className = 'confirmation-indicator';
          indicator.innerHTML = '<i class="fas fa-check-circle"></i> Tasks Confirmed';
          indicator.style.color = '#10b981';
          indicator.style.fontWeight = 'bold';
          taskActionsDiv.appendChild(indicator);
        }
        
        // Update task statuses to show confirmed
        this.updateTaskStatusesToConfirmed();
      } else {
        console.log('Tasks are NOT confirmed, showing buttons');
        // Show both buttons when tasks are not yet confirmed
        confirmBtn.style.display = 'inline-flex';
        editBtn.style.display = 'inline-flex';
        
        console.log('After showing, display values:', {
          confirmBtnDisplay: confirmBtn.style.display,
          editBtnDisplay: editBtn.style.display
        });
        
        // Remove confirmation indicator if it exists
        const indicator = taskActionsDiv?.querySelector('.confirmation-indicator');
        if (indicator) {
          console.log('Removing confirmation indicator');
          indicator.remove();
        }
      }
    } else {
      console.log('Could not find confirm or edit buttons');
      console.log('Available elements with similar IDs:', {
        confirmTasksBtn: !!document.getElementById('confirmTasksBtn'),
        editTasksBtn: !!document.getElementById('editTasksBtn'),
        allButtons: Array.from(document.querySelectorAll('button')).map(b => ({ id: b.id, text: b.textContent.trim() }))
      });
    }
  }
  
  updateTaskStatusesToConfirmed() {
    console.log('updateTaskStatusesToConfirmed called');
    // Update all task statuses to show "Confirmed" instead of "Pending"
    const pendingStatuses = document.querySelectorAll('.task-item .task-status.pending');
    console.log('Found pending statuses:', pendingStatuses.length);
    
    pendingStatuses.forEach(statusEl => {
      console.log('Updating status element:', statusEl);
      statusEl.className = 'task-status confirmed';
      statusEl.textContent = 'Confirmed';
      statusEl.style.background = 'rgba(34,197,94,.12)';
      statusEl.style.color = '#86efac';
    });
  }

  editTaskList() { 
    // For now, just show a message, but in the future this could reset confirmation state
    this.showToast('Edit mode is not implemented yet. You can re-generate tasks after updating the prompt.','info'); 
  }
  
  resetTaskConfirmation() {
    this.tasksConfirmed = false;
    this.updateTaskActionButtons();
    this.log('Task confirmation reset', 'info');
  }

  async checkTaskListConfirmationStatus() {
    console.log('=== CHECKING TASK LIST CONFIRMATION STATUS ===');
    console.log('Current currentTaskListId:', this.currentTaskListId);
    
    if (this.currentTaskListId) {
      try {
        console.log('Making API call to check status for task list:', this.currentTaskListId);
        const res = await fetch(`/api/tasks/${this.currentTaskListId}/status`);
        const result = await res.json();
        console.log('Status API response:', result);
        
        if (result.success && result.data.confirmed) {
          this.tasksConfirmed = true;
          console.log('Task list already confirmed, setting tasksConfirmed to true');
          this.updateTaskActionButtons();
        } else {
          this.tasksConfirmed = false;
          console.log('Task list not confirmed, setting tasksConfirmed to false');
          this.updateTaskActionButtons();
        }
      } catch (e) {
        console.error('Error checking task list confirmation status:', e);
        this.showError('Failed to check task list confirmation status');
      }
    } else {
      console.log('No currentTaskListId, skipping status check');
    }
  }
}

console.log('=== ABOUT TO SET UP DOM CONTENT LOADED ===');
document.addEventListener('DOMContentLoaded', () => { 
  console.log('=== DOM CONTENT LOADED EVENT FIRED ===');
  try {
    console.log('=== CREATING DASHBOARD INSTANCE ===');
    window.dashboard = new Dashboard(); 
    console.log('=== DASHBOARD INSTANCE CREATED SUCCESSFULLY ===');
    console.log('Dashboard instance:', window.dashboard);
  } catch (error) {
    console.error('=== ERROR CREATING DASHBOARD ===', error);
    console.error('Error stack:', error.stack);
  }
});
