/* ─── Proctoring Engine ─── */
class ProctoringEngine {
  constructor(username) {
    this.username = username;
    this.suspicionScore = 0;
    this.traces = [];
    this.tabSwitchCount = 0;
    this.inactivityTimer = null;
    this.lastActivity = Date.now();
    this.rapidClickCount = 0;
    this.rapidClickTimer = null;
    this.keyPressCount = 0;
    this.keyPressTimer = null;
    this.isFullscreen = false;
    this.listeners = [];
    this.onUpdate = null;
  }

  start() {
    this._bind('visibilitychange', document, () => this._onVisibilityChange());
    this._bind('fullscreenchange', document, () => this._onFullscreenChange());
    this._bind('mousemove', document, () => this._onActivity());
    this._bind('keydown', document, (e) => this._onKeyPress(e));
    this._bind('click', document, () => this._onClick());
    this._bind('contextmenu', document, (e) => { e.preventDefault(); this._logEvent('Right Click Attempt', 'Student attempted to open context menu, possibly to copy content', 5, 'warning'); });
    this._bind('copy', document, (e) => { e.preventDefault(); this._logEvent('Copy Attempt', 'Student attempted to copy exam content', 8, 'danger'); });
    this._bind('paste', document, (e) => { e.preventDefault(); this._logEvent('Paste Attempt', 'Student attempted to paste external content into exam', 10, 'danger'); });
    this._startInactivityCheck();
  }

  stop() {
    this.listeners.forEach(({ event, target, handler }) => target.removeEventListener(event, handler));
    this.listeners = [];
    if (this.inactivityTimer) clearInterval(this.inactivityTimer);
  }

  _bind(event, target, handler) {
    target.addEventListener(event, handler);
    this.listeners.push({ event, target, handler });
  }

  _onVisibilityChange() {
    if (document.hidden) {
      this.tabSwitchCount++;
      let score = 5;
      let level = 'warning';
      let reason = `Tab switch detected (count: ${this.tabSwitchCount}). Student may be looking up answers.`;
      if (this.tabSwitchCount > 3) { score = 15; level = 'danger'; reason = `Excessive tab switching (${this.tabSwitchCount} times). High likelihood of using external resources.`; }
      else if (this.tabSwitchCount > 1) { score = 10; level = 'warning'; reason = `Repeated tab switching (${this.tabSwitchCount} times). Possible attempt to access external material.`; }
      this._logEvent('Tab Switch', reason, score, level);
    }
  }

  _onFullscreenChange() {
    if (!document.fullscreenElement && this.isFullscreen) {
      this._logEvent('Fullscreen Exit', 'Student exited fullscreen mode. Possible attempt to access external material or other applications.', 15, 'danger');
    }
    this.isFullscreen = !!document.fullscreenElement;
  }

  _onActivity() { this.lastActivity = Date.now(); }

  _startInactivityCheck() {
    this.inactivityTimer = setInterval(() => {
      const idle = (Date.now() - this.lastActivity) / 1000;
      if (idle > 30) {
        this._logEvent('Inactivity Detected', `Student inactive for ${Math.floor(idle)} seconds. May indicate distraction or external activity.`, 8, 'warning');
        this.lastActivity = Date.now();
      }
    }, 10000);
  }

  _onClick() {
    this.rapidClickCount++;
    if (!this.rapidClickTimer) {
      this.rapidClickTimer = setTimeout(() => {
        if (this.rapidClickCount > 8) {
          this._logEvent('Rapid Clicking', `${this.rapidClickCount} clicks in 2 seconds. May indicate frustration or automated interaction.`, 7, 'warning');
        }
        this.rapidClickCount = 0;
        this.rapidClickTimer = null;
      }, 2000);
    }
  }

  _onKeyPress(e) {
    this.lastActivity = Date.now();
    if ((e.ctrlKey || e.metaKey) && ['c','v','a','Tab'].includes(e.key)) {
      e.preventDefault();
      this._logEvent('Keyboard Shortcut Blocked', `Attempted ${e.ctrlKey ? 'Ctrl' : 'Cmd'}+${e.key}. Keyboard shortcuts are disabled during exam.`, 6, 'warning');
      return;
    }
    this.keyPressCount++;
    if (!this.keyPressTimer) {
      this.keyPressTimer = setTimeout(() => {
        if (this.keyPressCount > 15) {
          this._logEvent('Rapid Key Presses', `${this.keyPressCount} key presses in 3 seconds. May indicate automated input.`, 5, 'info');
        }
        this.keyPressCount = 0;
        this.keyPressTimer = null;
      }, 3000);
    }
  }

  _logEvent(event, reason, scoreDelta, level = 'info') {
    this.suspicionScore += scoreDelta;
    const trace = {
      event, reason, scoreDelta, level,
      timestamp: new Date().toISOString(),
      totalScore: this.suspicionScore
    };
    this.traces.push(trace);
    showToast(`${event}: +${scoreDelta} suspicion`, level === 'info' ? 'info' : level);

    // Send to server
    fetch('/api/log-activity', {
      method: 'POST',
      headers: { 
        'Content-Type': 'application/json',
        'X-Session-ID': Auth.getSession()
      },
      body: JSON.stringify({ username: this.username, event, reason, scoreDelta })
    }).catch(() => {});

    if (this.onUpdate) this.onUpdate(this.suspicionScore, this.traces);
  }

  getScore() { return this.suspicionScore; }
  getTraces() { return this.traces; }

  enterFullscreen() {
    document.documentElement.requestFullscreen().then(() => { this.isFullscreen = true; }).catch(() => {});
  }
}
