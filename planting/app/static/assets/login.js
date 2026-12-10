/* ============================================================
   登录页脚本：登录 / 注册 / 访客进入
   ============================================================ */
(function () {
  const $ = (id) => document.getElementById(id);

  const formError = $('formError');
  const loginForm = $('loginForm');
  const registerForm = $('registerForm');

  // 已登录则直接进工作台，避免重复登录
  if (localStorage.getItem('token')) {
    location.replace('/');
    return;
  }

  function showError(msg) {
    formError.textContent = msg;
    formError.classList.add('show');
  }
  function clearError() {
    formError.classList.remove('show');
    formError.textContent = '';
  }

  // ---------- 标签切换 ----------
  function setMode(mode) {
    const isLogin = mode === 'login';
    $('tabLogin').classList.toggle('on', isLogin);
    $('tabRegister').classList.toggle('on', !isLogin);
    loginForm.style.display = isLogin ? '' : 'none';
    registerForm.style.display = isLogin ? 'none' : '';
    $('cardTitle').textContent = isLogin ? '登录工作台' : '注册新账号';
    $('cardLead').textContent = isLogin
      ? '使用分配给你的账号登录，或注册新账号后进入。'
      : '注册后默认为「注册用户」角色，可发起问答与生成任务。';
    clearError();
  }
  $('tabLogin').onclick = () => setMode('login');
  $('tabRegister').onclick = () => setMode('register');

  // ---------- 请求封装 ----------
  async function post(path, body) {
    const resp = await fetch(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    let data = null;
    try { data = await resp.json(); } catch (_) { /* 空响应体 */ }
    if (!data || !data.ok) {
      throw new Error((data && data.error && data.error.msg) || `请求失败（HTTP ${resp.status}）`);
    }
    return data.data;
  }

  function enter(user, token) {
    localStorage.setItem('token', token);
    localStorage.setItem('user', JSON.stringify(user));
    localStorage.removeItem('guestMode');
    location.replace('/');
  }

  // ---------- 登录 ----------
  loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    clearError();
    const username = $('loginUser').value.trim();
    const password = $('loginPass').value;
    if (!username || !password) return showError('请填写用户名和密码');

    const btn = $('loginBtn');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> 正在登录';
    try {
      const data = await post('/api/auth/login', { username, password });
      enter(data.user, data.token);
    } catch (err) {
      showError(err.message || '登录失败，请稍后重试');
      btn.disabled = false;
      btn.textContent = '进入工作台';
    }
  });

  // ---------- 注册 ----------
  registerForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    clearError();
    const username = $('regUser').value.trim();
    const displayName = $('regName').value.trim();
    const password = $('regPass').value;
    const password2 = $('regPass2').value;

    if (!/^[A-Za-z][A-Za-z0-9_]{2,19}$/.test(username)) {
      return showError('用户名需以字母开头，含字母/数字/下划线，3–20 位');
    }
    if (password.length < 6) return showError('密码至少 6 位');
    if (password !== password2) return showError('两次输入的密码不一致');

    const btn = $('regBtn');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> 正在创建';
    try {
      await post('/api/auth/register', { username, password, display_name: displayName });
      // 注册成功后直接登录，少一步操作
      const data = await post('/api/auth/login', { username, password });
      enter(data.user, data.token);
    } catch (err) {
      showError(err.message || '注册失败，请稍后重试');
      btn.disabled = false;
      btn.textContent = '创建账号并登录';
    }
  });

  // ---------- 访客 ----------
  $('guestLink').addEventListener('click', (e) => {
    e.preventDefault();
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    localStorage.setItem('guestMode', '1');
    location.href = '/';
  });
})();
