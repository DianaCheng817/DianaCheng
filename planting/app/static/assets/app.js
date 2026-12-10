/* ============================================================
   工作台脚本
   ------------------------------------------------------------
   结构：
     1. 基础工具（请求、转义、toast）
     2. 登录态与角色
     3. 导航与页面切换
     4. 各页面加载器（总览 / 问答 / 关卡 / Wiki / 图谱 / 检索 / Harness / 管理）
   ============================================================ */
(function () {
  'use strict';

  /* ================= 1. 基础工具 ================= */
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');

  // 统一请求：自动带令牌，401 跳登录
  async function api(path, options = {}) {
    const headers = Object.assign({ 'Content-Type': 'application/json' }, options.headers || {});
    if (state.token) headers.Authorization = 'Bearer ' + state.token;
    let resp;
    try {
      resp = await fetch(path, Object.assign({}, options, { headers }));
    } catch (e) {
      throw new Error('网络请求失败，请检查服务是否在线');
    }
    let body = null;
    try { body = await resp.json(); } catch (_) { /* 非 JSON 响应 */ }
    if (resp.status === 401) {
      clearSession();
      location.replace('/login');
      throw new Error('登录已失效，请重新登录');
    }
    if (!body || !body.ok) {
      throw new Error((body && body.error && body.error.msg) || `请求失败（HTTP ${resp.status}）`);
    }
    return body.data;
  }

  function toast(msg, kind) {
    const wrap = $('toastWrap');
    const node = document.createElement('div');
    node.className = 'toast' + (kind ? ' ' + kind : '');
    node.textContent = msg;
    wrap.appendChild(node);
    setTimeout(() => { node.style.opacity = '0'; node.style.transition = 'opacity .25s'; }, 2600);
    setTimeout(() => node.remove(), 3000);
  }

  function clearSession() {
    state.token = '';
    state.user = null;
    localStorage.removeItem('token');
    localStorage.removeItem('user');
  }

  /* ================= 2. 登录态与角色 ================= */
  // 支持 /?guest=1 直接以访客身份进入（登录页的「访客浏览」入口也会写 localStorage）
  if (new URLSearchParams(location.search).get('guest') === '1') {
    localStorage.setItem('guestMode', '1');
  }

  const state = {
    token: localStorage.getItem('token') || '',
    user: null,
    guestMode: localStorage.getItem('guestMode') === '1',
    role: 'guest',
    page: '',
    loaded: {},
    wikiType: 'role',
    wikiCache: {},
    graphInited: false,
    graphChart: null,
    graphData: null,
    graphHidden: { gap: true },   // 待补事项没有连线，默认收起，避免散落在画布边缘
  };

  try { state.user = JSON.parse(localStorage.getItem('user') || 'null'); } catch (_) { state.user = null; }

  // 未登录且不是主动访客 → 回登录页
  if (!state.token && !state.guestMode) {
    location.replace('/login');
    return;
  }
  state.role = state.user ? state.user.role : 'guest';

  const ROLE_LABEL = { admin: '管理员', user: '注册用户', guest: '访客' };
  const ROLE_DESC = { admin: '全部功能', user: '问答与生成', guest: '只读浏览' };

  function renderUserCard() {
    const name = state.user ? (state.user.display_name || state.user.username) : '访客';
    $('uName').textContent = name;
    $('uRole').textContent = state.role + ' · ' + ROLE_DESC[state.role];
    $('uAvatar').textContent = state.role === 'guest' ? '访' : name.slice(0, 1).toUpperCase();
    $('rolePill').textContent = ROLE_LABEL[state.role];
    $('rolePill').className = 'badge ' + (state.role === 'admin' ? 'solid' : state.role === 'user' ? 'blue' : 'gray');
    // 访客没有账号可切换，隐藏切换按钮
    $('switchBtn').textContent = state.role === 'guest' ? '登录账号' : '切换账号';
  }

  $('switchBtn').onclick = () => { clearSession(); localStorage.removeItem('guestMode'); location.href = '/login'; };
  $('logoutBtn').onclick = () => { clearSession(); localStorage.removeItem('guestMode'); location.replace('/login'); };

  /* ================= 3. 导航与页面切换 ================= */
  const PAGES = {
    overview: { title: '总览', crumb: '工作台 / 总览', roles: ['guest', 'user', 'admin'], load: loadOverview },
    chat: { title: '智能问答', crumb: '工作台 / 智能问答', roles: ['user', 'admin'], load: loadChat },
    tasks: { title: '关卡答卷', crumb: '工作台 / 关卡答卷', roles: ['user', 'admin'], load: loadTasks },
    wiki: { title: '知识库 Wiki', crumb: '知识库 / Wiki 浏览', roles: ['guest', 'user', 'admin'], load: loadWiki },
    graph: { title: '知识图谱', crumb: '知识库 / 知识图谱', roles: ['guest', 'user', 'admin'], load: loadGraph },
    search: { title: '检索预览', crumb: '知识库 / 检索预览', roles: ['guest', 'user', 'admin'], load: null },
    harness: { title: 'Harness 测试台', crumb: '质量与合规 / Harness', roles: ['guest', 'user', 'admin'], load: null },
    users: { title: '用户管理', crumb: '系统管理 / 用户管理', roles: ['admin'], load: loadUsers },
    facts: { title: '事实与图谱维护', crumb: '系统管理 / 事实维护', roles: ['admin'], load: loadFacts },
    audit: { title: '审计日志', crumb: '系统管理 / 审计日志', roles: ['admin'], load: loadAudit },
  };

  // 按角色隐藏无权菜单
  document.querySelectorAll('.sb-item').forEach((item) => {
    const roles = (item.dataset.roles || '').split(',');
    if (!roles.includes(state.role)) item.remove();
  });
  const adminGroup = $('adminGroup');
  if (adminGroup && !adminGroup.querySelector('.sb-item')) adminGroup.remove();

  document.querySelectorAll('.sb-item').forEach((item) => {
    item.onclick = () => showPage(item.dataset.page);
  });

  function showPage(name) {
    const meta = PAGES[name];
    if (!meta || !meta.roles.includes(state.role)) {
      toast('当前角色无权访问该页面', 'err');
      name = 'overview';
      if (!PAGES[name].roles.includes(state.role)) name = Object.keys(PAGES).find((k) => PAGES[k].roles.includes(state.role));
    }
    state.page = name;
    document.querySelectorAll('.sb-item').forEach((i) => i.classList.toggle('on', i.dataset.page === name));
    document.querySelectorAll('.page').forEach((p) => p.classList.toggle('on', p.id === 'page-' + name));
    $('pageTitle').textContent = PAGES[name].title;
    $('pageCrumb').textContent = PAGES[name].crumb;
    if (location.hash.slice(1) !== name) history.replaceState(null, '', '#' + name);

    const loader = PAGES[name].load;
    if (loader && !state.loaded[name]) {
      state.loaded[name] = true;
      Promise.resolve()
        .then(loader)
        .catch((err) => toast(err.message, 'err'));
    }
  }

  window.addEventListener('hashchange', () => {
    const name = location.hash.slice(1);
    if (name && PAGES[name] && name !== state.page) showPage(name);
  });

  /* ================= 顶部模型状态 ================= */
  async function loadStatus() {
    const pill = $('llmPill');
    try {
      const data = await api('/health');
      const channel = (data.llm && data.llm.channel) || 'none';
      const map = {
        ollama: { text: `模型在线 · ${(data.llm.ollama || {}).model || 'Ollama'}`, cls: 'on' },
        remote: { text: '模型在线 · 远程接口', cls: 'on' },
        none: { text: '未接入模型 · 证据模板', cls: 'off' },
      };
      const hit = map[channel] || map.none;
      pill.innerHTML = `<span class="led ${hit.cls}"></span> ${esc(hit.text)}`;
      pill.title = channel === 'none'
        ? '当前环境未检测到 Ollama，问答自动走证据模板；本地启动 Ollama 后即为真实模型调用。'
        : '模型通道已就绪，问答会真实调用模型并留痕。';
    } catch (e) {
      pill.innerHTML = '<span class="led off"></span> 状态未知';
    }
  }

  /* ================= 4.1 总览 ================= */
  async function loadOverview() {
    const [info, opps, metrics, rules] = await Promise.all([
      api('/api/system/info'),
      api('/api/kg/opportunities'),
      api('/api/kg/metrics'),
      api('/api/kg/nodes/rule'),
    ]);

    const byType = (info.knowledgeGraph && info.knowledgeGraph.byType) || {};
    const stats = [
      { k: '知识图谱节点', v: info.knowledgeGraph.nodes, s: `${info.knowledgeGraph.edges} 条关系` },
      { k: '访谈事实', v: byType.fact || 0, s: '编号 f00 起' },
      { k: '访谈角色', v: byType.role || 0, s: '六岗位全覆盖' },
      { k: '业务机会', v: byType.opportunity || 0, s: 'O1–O4' },
      { k: 'RAG 语料块', v: (info.rag && info.rag.chunks) || 0, s: `事实 ${(info.rag && info.rag.facts) || 0} / 文档 ${(info.rag && info.rag.docs) || 0}` },
      { k: '注册账号', v: (info.users && info.users.total) || 0, s: `管理员 ${(info.users && info.users.admin) || 0}` },
    ];
    $('statGrid').innerHTML = stats.map((s) => `
      <div class="stat"><div class="k">${esc(s.k)}</div>
        <div class="v">${esc(s.v)}<small>${esc(s.s)}</small></div></div>`).join('');

    $('oppGrid').innerHTML = opps.map((o) => `
      <div class="opp-card">
        <div class="id">${esc(o.opportunity_id)}</div>
        <h4>${esc(o.name)}</h4>
        <dl>
          <div><dt>触发事件</dt><dd>${esc(o.trigger || '—')}</dd></div>
          <div><dt>要改善的业务结果</dt><dd>${esc(o.result || '—')}</dd></div>
          <div><dt>依据证据</dt><dd class="mono small">${esc((o.refs || []).join(' · ') || '待补')}</dd></div>
        </dl>
      </div>`).join('');

    $('metricTable').querySelector('tbody').innerHTML = metrics.map((m) => `
      <tr>
        <td class="mono">${esc(m.metric_id)}</td>
        <td><strong>${esc(m.name)}</strong></td>
        <td>${esc(m.current || '待采集')}</td>
        <td>${esc(m.owner || '—')}</td>
        <td><span class="badge ${/待/.test(m.status || '') ? 'amber' : ''}">${esc(m.status || '—')}</span></td>
      </tr>`).join('');

    $('ruleList').innerHTML = rules
      .sort((a, b) => String(a.rule_id).localeCompare(String(b.rule_id)))
      .map((r) => `
        <div class="rule-item">
          <span class="num">${esc(String(r.rule_id).replace('R', ''))}</span>
          <div>${esc(r.text)} <span class="faint small mono">${esc((r.refs || []).join('、'))}</span></div>
        </div>`).join('');
  }

  /* ================= 4.2 智能问答 ================= */
  const CHAT_SUGGESTS = [
    '异常读数为什么必须人工复核？',
    '现场说明交接要包含哪些要素？',
    '观测汇总工时的现状是多少？',
    '为什么不能直接接入自动控制泵阀？',
    '什么时候种小麦？',
  ];

  function loadChat() {
    if (state.role === 'guest') {
      $('chatLocked').style.display = '';
      $('chatMain').style.display = 'none';
      $('switchBtn').textContent = '登录账号';
      return;
    }
    $('chatLocked').style.display = 'none';
    $('chatMain').style.display = '';
    $('chatSuggest').innerHTML = CHAT_SUGGESTS
      .map((q) => `<button type="button" data-q="${esc(q)}">${esc(q)}</button>`).join('');
    $('chatSuggest').querySelectorAll('button').forEach((b) => {
      b.onclick = () => { $('chatInput').value = b.dataset.q; sendChat(); };
    });
  }

  // 轻量 Markdown 渲染：标题、无序列表、普通段落
  function renderAnswer(text) {
    const lines = String(text || '').split('\n');
    let html = '';
    for (const raw of lines) {
      const line = raw.replace(/\s+$/, '');
      if (!line.trim()) { html += '<div style="height:7px"></div>'; continue; }
      if (/^#{1,4}\s/.test(line)) {
        html += `<div style="font-weight:600;margin:8px 0 4px">${esc(line.replace(/^#{1,4}\s/, ''))}</div>`;
        continue;
      }
      if (/^[-•]\s/.test(line)) {
        html += `<div style="display:flex;gap:8px;margin:2px 0"><span style="color:#3c8b58;flex:none">•</span><span>${esc(line.replace(/^[-•]\s/, ''))}</span></div>`;
        continue;
      }
      html += `<div>${esc(line)}</div>`;
    }
    return html;
  }

  function appendMsg(kind, who, html) {
    const box = $('chatBox');
    const node = document.createElement('div');
    node.className = 'msg' + (kind === 'me' ? ' me' : '');
    node.innerHTML = `
      <div class="av">${kind === 'me' ? '我' : 'AI'}</div>
      <div class="bubble">
        <div class="who">${esc(who)}</div>
        <div class="text">${html}</div>
      </div>`;
    box.appendChild(node);
    box.scrollTop = box.scrollHeight;
    return node.querySelector('.text');
  }

  async function sendChat() {
    if (state.role === 'guest') { toast('访客不可提问，请先登录', 'err'); return; }
    const input = $('chatInput');
    const question = input.value.trim();
    if (!question) { toast('请输入问题', 'err'); return; }

    input.value = '';
    appendMsg('me', state.user ? (state.user.display_name || state.user.username) : '我', esc(question));
    const holder = appendMsg('ai', '调研助手', '<span class="spinner dark"></span> 正在检索证据并生成…');
    const btn = $('chatSend');
    btn.disabled = true;

    try {
      const data = await api('/api/chat', { method: 'POST', body: JSON.stringify({ question }) });
      const h = data.harness || {};
      const srcMap = {
        'no-evidence': { label: '知识库无依据 · 拒答', cls: 'amber' },
        template: { label: '证据模板（未调用模型）', cls: 'gray' },
      };
      const src = srcMap[data.source] || { label: '模型生成 · ' + data.source, cls: 'blue' };

      let meta = `
        <div class="aisrc">
          <span class="badge ${src.cls}">${esc(src.label)}</span>
          <span class="badge ${h.passed ? '' : 'red'}">Harness ${esc(h.score == null ? '—' : h.score)} 分 · ${h.passed ? '通过' : '未通过'}</span>
          <span class="badge gray">耗时 ${esc(data.elapsed_ms || 0)} ms</span>
          <span class="badge gray">召回 ${esc((data.sources || []).length)} 条证据</span>
        </div>`;

      let sourcesHtml = '';
      if ((data.sources || []).length) {
        sourcesHtml = `<details class="evidence-list"><summary>查看来源证据（${data.sources.length} 条）</summary>` +
          data.sources.map((s) => `
            <div class="ev">
              <div class="hd">${esc(s.evidence_id || ('文档 · ' + s.source))}${s.role ? ' · ' + esc(s.role) : ''}
                <span class="faint">重叠 ${esc(s.overlap || 0)} · 得分 ${esc(s.score || 0)}</span></div>
              <div>${esc(s.text || '')}</div>
            </div>`).join('') + '</details>';
      }

      holder.innerHTML = renderAnswer(data.answer) + meta + sourcesHtml;
    } catch (err) {
      holder.innerHTML = `<span style="color:#c0392b">${esc(err.message)}</span>`;
    } finally {
      btn.disabled = false;
      input.focus();
    }
  }

  $('chatSend').onclick = sendChat;
  $('chatInput').addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendChat(); }
  });

  /* ================= 4.3 关卡答卷 ================= */
  async function loadTasks() {
    const tasks = await api('/api/tasks');
    $('taskSelect').innerHTML = tasks.map((t) =>
      `<option value="${esc(t.key)}">${esc(t.stage === 'opportunity' ? '商机阶段' : '现场调研')} · ${esc(t.title)}</option>`).join('');
    $('taskSelect').onchange = () => { $('taskMeta').textContent = ''; };
  }

  $('taskGenBtn').onclick = async () => {
    const key = $('taskSelect').value;
    if (!key) { toast('请先选择关卡', 'err'); return; }
    const btn = $('taskGenBtn');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> 生成中';
    $('taskResult').className = '';
    $('taskResult').innerHTML = '<div class="empty">模型生成中，请稍候…</div>';
    try {
      const data = await api('/api/generate', {
        method: 'POST',
        body: JSON.stringify({
          task_key: key,
          extra_question: $('taskExtra').value.trim(),
          force_template: $('taskForce').checked,
        }),
      });
      $('taskMeta').textContent = `来源：${data.source} · Harness ${data.harness.score} 分`;
      $('taskResult').innerHTML = `<div style="font-size:13.5px">${renderAnswer(data.content)}</div>`;
    } catch (err) {
      $('taskResult').innerHTML = `<div class="empty" style="color:#c0392b">${esc(err.message)}</div>`;
    } finally {
      btn.disabled = false;
      btn.textContent = '生成答卷';
    }
  };

  /* ================= 4.4 Wiki ================= */
  const KB_TYPES = [
    { type: 'role', label: '访谈角色' },
    { type: 'fact', label: '访谈事实' },
    { type: 'opportunity', label: '业务机会' },
    { type: 'metric', label: '指标基线' },
    { type: 'rule', label: '硬边界规则' },
    { type: 'decision', label: '决策链' },
    { type: 'gap', label: '待补事项' },
    { type: 'flow', label: '现状流程' },
  ];

  async function loadWiki() {
    $('kbNav').innerHTML = KB_TYPES.map((t) =>
      `<button data-type="${t.type}">${esc(t.label)}<span class="n" id="kbN-${t.type}"></span></button>`).join('');
    $('kbNav').querySelectorAll('button').forEach((b) => {
      b.onclick = () => { state.wikiType = b.dataset.type; renderWiki(); };
    });
    $('kbSearch').oninput = () => renderWiki(true);
    await fetchWikiType(state.wikiType);
    renderWiki();
  }

  async function fetchWikiType(type) {
    if (state.wikiCache[type]) return state.wikiCache[type];
    const data = await api('/api/kg/nodes/' + type);
    state.wikiCache[type] = data;
    return data;
  }

  async function renderWiki(filterOnly) {
    const type = state.wikiType;
    document.querySelectorAll('#kbNav button').forEach((b) => b.classList.toggle('on', b.dataset.type === type));
    const meta = KB_TYPES.find((t) => t.type === type);
    $('kbTitle').textContent = meta ? meta.label : type;

    let rows;
    try { rows = await fetchWikiType(type); } catch (e) { $('kbBody').innerHTML = `<div class="empty">${esc(e.message)}</div>`; return; }

    KB_TYPES.forEach((t) => {
      const n = $('kbN-' + t.type);
      if (n) n.textContent = state.wikiCache[t.type] ? state.wikiCache[t.type].length : '';
    });

    const kw = filterOnly ? $('kbSearch').value.trim() : '';
    const list = kw ? rows.filter((r) => JSON.stringify(r).includes(kw)) : rows;
    $('kbBody').innerHTML = list.length ? renderWikiRows(type, list) : '<div class="empty"><strong>没有匹配内容</strong>换个关键词试试</div>';
    bindWikiLinks();
  }

  function renderWikiRows(type, rows) {
    switch (type) {
      case 'role':
        return `<div class="grid-3">${rows.map((r) => `
          <div class="opp-card">
            <div class="id">${esc(r.post || '角色')}</div>
            <h4>${esc(r.name)}</h4>
            <dl>
              <div><dt>关注点</dt><dd>${esc(r.focus || '—')}</dd></div>
              <div><dt>权限边界</dt><dd>${esc(r.authority || '—')}</dd></div>
              <div><dt>否决权</dt><dd>${esc(r.veto || '否')}</dd></div>
              ${(r.input || r.output)
                ? `<div><dt>输入 / 输出</dt><dd>${esc(r.input || '—')} / ${esc(r.output || '—')}</dd></div>`
                : ''}
            </dl>
          </div>`).join('')}</div>`;

      case 'fact':
        return rows
          .sort((a, b) => String(a.evidence_id).localeCompare(String(b.evidence_id)))
          .map((r) => `
            <div class="fact-row">
              <div class="eid">${esc(r.evidence_id)}</div>
              <div class="body">
                <div class="meta">
                  <span class="badge">${esc(r.role || '未标注')}</span>
                  <span class="badge gray">${esc(r.category || '事实')}</span>
                  <span class="badge ${r.status === 'confirmed_fact' ? 'blue' : 'amber'}">${esc(r.status || '—')}</span>
                </div>
                <p>${esc(r.text || '')}</p>
              </div>
            </div>`).join('');

      case 'opportunity':
        return `<div class="grid-2">${rows.map((r) => `
          <div class="opp-card">
            <div class="id">${esc(r.opportunity_id)}</div>
            <h4>${esc(r.name)}</h4>
            <dl>
              <div><dt>触发事件</dt><dd>${esc(r.trigger || '—')}</dd></div>
              <div><dt>客户诉求</dt><dd>${esc(r.demand || '—')}</dd></div>
              <div><dt>要改善的业务结果</dt><dd>${esc(r.result || '—')}</dd></div>
              <div><dt>现状损失假设</dt><dd>${esc(r.loss || '—')}</dd></div>
              <div><dt>可核验基线</dt><dd>${esc(r.baseline || '—')}</dd></div>
              <div><dt>依据证据</dt><dd class="mono small">${esc((r.refs || []).join(' · '))}</dd></div>
            </dl>
          </div>`).join('')}</div>`;

      case 'metric':
        return `<table class="table"><thead><tr><th>编号</th><th>指标与口径</th><th>现状</th><th>责任人 / 状态</th></tr></thead><tbody>
          ${rows.map((r) => `
            <tr>
              <td class="mono">${esc(r.metric_id)}</td>
              <td><strong>${esc(r.name)}</strong><div class="small muted">${esc(r.numerator || '')} ÷ ${esc(r.denominator || '')} · ${esc(r.window || '')} · ${esc(r.sample || '')}</div></td>
              <td>${esc(r.current || '待采集')}</td>
              <td>${esc(r.owner || '—')}<div><span class="badge ${/待/.test(r.status || '') ? 'amber' : ''}">${esc(r.status || '—')}</span></div></td>
            </tr>`).join('')}
        </tbody></table>`;

      case 'rule':
        return `<div class="rule-list">${rows.sort((a, b) => String(a.rule_id).localeCompare(String(b.rule_id))).map((r) => `
          <div class="rule-item"><span class="num">${esc(String(r.rule_id).replace('R', ''))}</span>
          <div>${esc(r.text)}<div class="small faint mono">依据：${esc((r.refs || []).join('、'))}</div></div></div>`).join('')}</div>`;

      case 'decision':
        return `<div class="stack">${rows.sort((a, b) => a.order - b.order).map((r) => `
          <div class="rule-item"><span class="num">${esc(r.order)}</span>
          <div>${esc(r.text)}<div class="small faint mono">依据：${esc((r.refs || []).join('、'))}</div></div></div>`).join('')}</div>`;

      case 'gap':
        return `<div class="stack">${rows.map((r) => `
          <div class="rule-item"><span class="num">!</span>
          <div>${esc(r.text)}<div class="small faint">责任人：${esc(r.owner || '待指定')}</div></div></div>`).join('')}</div>`;

      case 'flow':
        return `<div class="stack">${rows.sort((a, b) => String(a.step).localeCompare(String(b.step))).map((r) => `
          <div class="rule-item"><span class="num">${esc(String(r.step).replace('S', ''))}</span>
          <div><strong>${esc(r.name)}</strong> <span class="badge gray">${esc(r.lane || '')}</span>
          <div class="small muted">${esc(r.desc || '')}</div></div></div>`).join('')}</div>`;

      default:
        return `<pre class="small mono" style="white-space:pre-wrap">${esc(JSON.stringify(rows, null, 2))}</pre>`;
    }
  }

  function bindWikiLinks() {
    // 目前 Wiki 内不跳转，保留钩子便于后续点证据编号跳图谱
  }

  /* ================= 4.5 知识图谱 ================= */
  const NODE_SIZE = { role: 46, fact: 15, metric: 24, opportunity: 32, rule: 22, decision: 22, gap: 18, flow: 20 };

  async function loadGraph() {
    if (state.graphInited) { resizeGraph(); return; }
    const data = await api('/api/kg/graph');
    state.graphData = data;

    // 类型开关
    $('graphToolbar').innerHTML = data.types.map((t) => `
      <span class="chip-toggle${state.graphHidden[t.type] ? '' : ' on'}" data-type="${t.type}">
        <span class="sw" style="background:${t.color}"></span>${esc(t.label)}
        <span class="faint">${t.count}</span>
      </span>`).join('') + `
      <button class="btn btn-ghost btn-sm" id="graphReset" style="margin-left:auto">重置视图</button>`;

    $('graphToolbar').querySelectorAll('.chip-toggle').forEach((chip) => {
      chip.onclick = () => {
        const type = chip.dataset.type;
        state.graphHidden[type] = !state.graphHidden[type];
        chip.classList.toggle('on', !state.graphHidden[type]);
        renderGraph();
      };
    });
    $('graphReset').onclick = () => {
      state.graphHidden = {};
      $('graphToolbar').querySelectorAll('.chip-toggle').forEach((c) => c.classList.add('on'));
      renderGraph(true);
    };
    $('graphDetailClose').onclick = () => $('graphDetail').classList.remove('show');

    renderGraph(true);
    state.graphInited = true;
  }

  function renderGraph(reset) {
    const data = state.graphData;
    if (!data) return;
    const chart = state.graphChart || echarts.init($('graphCanvas'), null, { renderer: 'canvas' });
    state.graphChart = chart;
    state.graphFitted = false;

    const hidden = state.graphHidden;
    const nodes = data.nodes.filter((n) => !hidden[n.nodeType]);
    const visibleIds = new Set(nodes.map((n) => n.id));
    const edges = data.edges.filter((e) => visibleIds.has(e.source) && visibleIds.has(e.target));

    const categories = data.types.map((t) => ({ name: t.label, itemStyle: { color: t.color } }));
    const catIndex = {};
    data.types.forEach((t, i) => { catIndex[t.type] = i; });

    const seriesNodes = nodes.map((n) => ({
      id: n.id,
      name: n.label,
      category: catIndex[n.nodeType] || 0,
      symbolSize: NODE_SIZE[n.nodeType] || 18,
      value: n.subLabel || '',
      label: {
        show: n.nodeType !== 'fact',   // 事实节点太多，只在悬停/点击时看编号，避免标签互相压盖
        position: 'right',
        distance: 5,
        fontSize: n.nodeType === 'role' ? 12 : 10.5,
        fontWeight: n.nodeType === 'role' ? 600 : 400,
        color: '#3a4a3f',
        formatter: (p) => p.name,
      },
      itemStyle: { color: n.color, borderColor: '#fff', borderWidth: 1.5 },
      __type: n.nodeType,
    }));

    chart.setOption({
      tooltip: {
        formatter: (p) => {
          if (p.dataType === 'edge') return esc(p.data.relation || '');
          const t = (data.types.find((x) => x.type === p.data.__type) || {}).label || '';
          return `<b>${esc(p.name)}</b><br/>${esc(t)}${p.value ? '<br/>' + esc(p.value) : ''}`;
        },
      },
      legend: [{ data: categories.map((c) => c.name), bottom: 6, icon: 'circle', itemWidth: 9, itemHeight: 9, textStyle: { fontSize: 11.5, color: '#6d7b71' } }],
      animationDuration: 500,
      series: [{
        type: 'graph',
        layout: 'force',
        initLayout: 'circular',
        layoutAnimation: false,
        roam: true,
        draggable: true,
        categories,
        data: seriesNodes,
        links: edges.map((e) => ({ source: e.source, target: e.target, relation: e.relation })),
        force: { repulsion: nodes.length > 60 ? 230 : 300, edgeLength: [55, 110], gravity: 0.14, friction: 0.2 },
        lineStyle: { color: '#cfdac9', width: 1, curveness: 0.08, opacity: 0.9 },
        edgeSymbol: ['none', 'arrow'],
        edgeSymbolSize: [0, 5],
        emphasis: {
          focus: 'adjacency',
          lineStyle: { width: 2, color: '#7fb08f' },
          label: { show: true },
        },
        blur: { itemStyle: { opacity: 0.18 }, lineStyle: { opacity: 0.08 }, label: { show: false } },
      }],
    }, true);

    if (reset) chart.setOption({ series: [{ center: undefined, zoom: 1 }] });

    // 力导向结束后自动缩放，避免边缘节点被裁掉（布局收敛需要一点时间，多补两次）
    const fitGraph = () => {
      const s = chart.getModel().getSeriesByIndex(0);
      if (!s) return;
      const d = s.getData();
      let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
      for (let i = 0; i < d.count(); i++) {
        const l = d.getItemLayout(i);
        if (!l || !isFinite(l.x) || !isFinite(l.y)) continue;
        if (l.x === 0 && l.y === 0) continue;   // 尚未完成布局的节点不参与包围盒
        if (l.x < minX) minX = l.x;
        if (l.x > maxX) maxX = l.x;
        if (l.y < minY) minY = l.y;
        if (l.y > maxY) maxY = l.y;
      }
      if (!isFinite(minX) || maxX <= minX) return;
      const w = chart.getWidth() - 260;
      const h = chart.getHeight() - 190;
      const zoom = Math.min(w / (maxX - minX), h / (maxY - minY)) * 0.86;
      chart.setOption({
        series: [{ zoom: Math.min(Math.max(zoom, 0.3), 1.5), center: [(minX + maxX) / 2, (minY + maxY) / 2] }],
      });
    };
    chart.off('finished');
    chart.on('finished', () => setTimeout(fitGraph, 60));
    [900, 2000, 3600, 5000].forEach((ms) => setTimeout(fitGraph, ms));

    chart.off('click');
    chart.on('click', (p) => {
      if (p.dataType === 'node') openGraphDetail(p.data.id);
    });
  }

  async function openGraphDetail(nodeId) {
    const panel = $('graphDetail');
    const body = $('graphDetailBody');
    body.innerHTML = '<div class="empty">加载中…</div>';
    panel.classList.add('show');
    try {
      const data = await api('/api/kg/related/' + encodeURIComponent(nodeId));
      const n = data.node;
      const typeLabel = (state.graphData.types.find((t) => t.type === n.node_type) || {}).label || n.node_type;
      const skip = new Set(['id', 'node_type']);
      const fields = Object.keys(n).filter((k) => !skip.has(k) && n[k] != null && typeof n[k] !== 'object');
      const kv = fields.map((k) => `
        <div><div class="k">${esc(FIELD_LABEL[k] || k)}</div><div class="v">${esc(n[k])}</div></div>`).join('');

      body.innerHTML = `
        <h4>${esc(n.name || n.evidence_id || n.metric_id || n.opportunity_id || n.rule_id || n.gap_id || n.step || nodeId)}</h4>
        <span class="badge">${esc(typeLabel)}</span>
        <div class="kv">${kv}</div>
        <div style="margin-top:16px"><div class="k small faint">关联节点（${data.related.length}）</div>
          ${data.related.map((r) => `
            <div class="rel-item" data-id="${esc(r.id)}">
              <span class="badge gray">${esc(r.relation || r.direction)}</span>
              <span class="mono small">${esc(r.id)}</span>
            </div>`).join('') || '<div class="small faint">无关联</div>'}
        </div>`;
      body.querySelectorAll('.rel-item').forEach((el) => {
        el.onclick = () => openGraphDetail(el.dataset.id);
      });
    } catch (e) {
      body.innerHTML = `<div class="empty" style="color:#c0392b">${esc(e.message)}</div>`;
    }
  }

  const FIELD_LABEL = {
    name: '名称', post: '岗位', focus: '关注点', input: '输入', output: '输出',
    authority: '权限边界', veto: '否决权', evidence: '来源证据',
    evidence_id: '证据编号', role: '口述角色', category: '事实类型', text: '正文', status: '状态',
    opportunity_id: '机会编号', trigger: '触发事件', demand: '客户诉求', result: '业务结果',
    loss: '现状损失', baseline: '可核验基线', metric_id: '指标编号', numerator: '分子',
    denominator: '分母', window: '时间窗', sample: '取样', owner: '责任人', current: '现状',
    rule_id: '规则编号', order: '顺序', gap_id: '待补编号', step: '步骤', lane: '岗位',
    desc: '说明', refs: '依据证据',
  };

  function resizeGraph() {
    if (state.graphChart) state.graphChart.resize();
  }
  window.addEventListener('resize', () => { if (state.page === 'graph') resizeGraph(); });

  /* ================= 4.6 检索预览 ================= */
  $('searchBtn').onclick = async () => {
    const q = $('searchInput').value.trim();
    if (!q) { toast('请输入检索关键词', 'err'); return; }
    const btn = $('searchBtn');
    btn.disabled = true;
    try {
      const data = await api('/api/rag/search?q=' + encodeURIComponent(q) + '&limit=10');
      const card = $('searchResultCard');
      card.style.display = '';
      $('searchMeta').textContent = `关键词「${q}」· 命中 ${data.count} 条`;
      $('searchResults').innerHTML = data.chunks.length ? data.chunks.map((c) => `
        <div class="fact-row">
          <div class="eid">${esc(c.evidence_id || '文档')}</div>
          <div class="body">
            <div class="meta">
              <span class="badge">${esc(c.role || c.source || '')}</span>
              <span class="badge gray">重叠 ${esc(c.overlap || 0)}</span>
              <span class="badge gray">得分 ${esc(c.score || 0)}</span>
            </div>
            <p>${esc(c.text || '')}</p>
          </div>
        </div>`).join('') : '<div class="empty"><strong>未召回内容</strong>换一个关键词试试，或该问题不在知识库范围内</div>';
    } catch (e) {
      toast(e.message, 'err');
    } finally {
      btn.disabled = false;
    }
  };
  $('searchClear').onclick = () => { $('searchInput').value = ''; $('searchResultCard').style.display = 'none'; };
  $('searchInput').addEventListener('keydown', (e) => { if (e.key === 'Enter') $('searchBtn').click(); });

  /* ================= 4.7 Harness ================= */
  const HARNESS_SAMPLE = '建议接入自动开阀与自动灌溉，把湿度维持在 25-40 分钟一次的观测节奏，由运维人员每日核对 E01 地块，预计每月可节省 4-7 次人工。';

  $('harnessSample').onclick = () => { $('harnessText').value = HARNESS_SAMPLE; };
  $('harnessClear').onclick = () => { $('harnessText').value = ''; $('harnessResult').className = 'empty'; $('harnessResult').innerHTML = '<strong>尚未校验</strong>填入文本后点击开始校验'; };

  $('harnessBtn').onclick = async () => {
    const text = $('harnessText').value.trim();
    if (!text) { toast('请先填入待校验文本', 'err'); return; }
    const btn = $('harnessBtn');
    btn.disabled = true;
    try {
      const report = await api('/api/harness/check', { method: 'POST', body: JSON.stringify({ text }) });
      const color = report.passed ? '#3c8b58' : '#c0392b';
      const deg = Math.round(report.score * 3.6);
      const rows = report.results.map((r) => {
        const st = r.passed ? 'ok' : (r.severity === 'warn' ? 'warn' : 'no');
        const mark = r.passed ? '✓' : (r.severity === 'warn' ? '!' : '✕');
        return `<div class="rule-check">
          <span class="st ${st}">${mark}</span>
          <div><div class="nm">${esc(r.ruleId)} ${esc(r.ruleName)}</div>
          <div class="dt">${esc(r.detail || '')}${r.hits && r.hits.length ? '｜命中：' + esc(r.hits.join('、')) : ''}</div></div>
        </div>`;
      }).join('');
      const sugg = (report.suggestions || []).length
        ? `<div class="card" style="margin-top:12px"><div class="card-body">
            <div class="small muted" style="margin-bottom:6px">修复建议</div>
            ${report.suggestions.map((s) => `<div class="small" style="margin:4px 0">· <b>${esc(s.ruleId)}</b> ${esc(s.hint)}</div>`).join('')}
          </div></div>` : '';
      $('harnessResult').className = '';
      $('harnessResult').innerHTML = `
        <div class="score-hero">
          <div class="score-ring" style="background:conic-gradient(${color} ${deg}deg, #eef1ea ${deg}deg)">
            <span style="color:${color}">${report.score}</span>
          </div>
          <div>
            <div style="font-size:16px;font-weight:600;color:${color}">${report.passed ? '合规通过' : '未通过'}</div>
            <div class="small muted">${report.passed ? '所有阻断级规则均通过' : '存在阻断级规则未通过，内容会被拦截'}</div>
            <div class="small muted">${report.blocked ? 'blocked = true（生产环境将阻断输出）' : 'blocked = false'}</div>
          </div>
        </div>
        <div style="margin-top:16px">${rows}</div>
        ${sugg}`;
    } catch (e) {
      toast(e.message, 'err');
    } finally {
      btn.disabled = false;
    }
  };

  /* ================= 4.8 用户管理 ================= */
  async function loadUsers() {
    const data = await api('/api/admin/users');
    const tbody = $('userTable').querySelector('tbody');
    tbody.innerHTML = data.users.map((u) => {
      const self = state.user && u.username === state.user.username;
      return `<tr>
        <td><span class="mono">${esc(u.username)}</span>${self ? ' <span class="badge">本人</span>' : ''}</td>
        <td>${esc(u.display_name || '—')}</td>
        <td><span class="badge ${u.role === 'admin' ? 'solid' : 'blue'}">${esc(u.role)}</span></td>
        <td class="small muted">${u.created_at ? new Date(u.created_at * 1000).toLocaleString('zh-CN') : '—'}</td>
        <td>${self ? '<span class="small faint">不可调整</span>' : `
          <div class="row">
            <select class="setRole" data-u="${esc(u.username)}" style="width:110px;padding:6px 8px">
              <option value="user" ${u.role === 'user' ? 'selected' : ''}>user</option>
              <option value="admin" ${u.role === 'admin' ? 'selected' : ''}>admin</option>
            </select>
            <button class="btn btn-ghost btn-sm saveRole" data-u="${esc(u.username)}">保存</button>
          </div>`}
        </td>
      </tr>`;
    }).join('');
    tbody.querySelectorAll('.saveRole').forEach((btn) => {
      btn.onclick = async () => {
        const username = btn.dataset.u;
        const role = tbody.querySelector(`.setRole[data-u="${CSS.escape(username)}"]`).value;
        btn.disabled = true;
        try {
          await api(`/api/admin/users/${encodeURIComponent(username)}/role`, {
            method: 'POST', body: JSON.stringify({ role }),
          });
          toast(`已将 ${username} 调整为 ${role}`, 'ok');
          loadUsers();
        } catch (e) {
          toast(e.message, 'err');
          btn.disabled = false;
        }
      };
    });
  }

  /* ================= 4.9 事实维护 ================= */
  async function loadFacts() {
    const [roles, facts] = await Promise.all([
      api('/api/kg/roles'),
      api('/api/kg/nodes/fact'),
    ]);
    $('factRole').innerHTML = roles.map((r) => `<option value="${esc(r.name)}">${esc(r.name)} · ${esc(r.post)}</option>`).join('');
    const recent = facts.slice().sort((a, b) => String(b.evidence_id).localeCompare(String(a.evidence_id))).slice(0, 12);
    $('recentFacts').innerHTML = recent.length ? recent.map((f) => `
      <div class="fact-row">
        <div class="eid">${esc(f.evidence_id)}</div>
        <div class="body">
          <div class="meta"><span class="badge">${esc(f.role)}</span><span class="badge gray">${esc(f.category || '事实')}</span></div>
          <p>${esc(f.text || '')}</p>
        </div>
      </div>`).join('') : '<div class="empty">暂无事实</div>';
  }

  $('factAddBtn').onclick = async () => {
    const payload = {
      evidence_id: $('factId').value.trim(),
      role: $('factRole').value,
      category: $('factCat').value.trim() || '访谈事实',
      text: $('factText').value.trim(),
      confirmed: $('factConfirmed').checked,
    };
    if (!payload.evidence_id || !payload.text) { toast('请填写证据编号与事实正文', 'err'); return; }
    if (!payload.confirmed) { toast('必须勾选人工确认后才能写入', 'err'); return; }
    const btn = $('factAddBtn');
    btn.disabled = true;
    try {
      await api('/api/kg/facts', { method: 'POST', body: JSON.stringify(payload) });
      toast('事实已写入知识图谱', 'ok');
      $('factId').value = ''; $('factCat').value = ''; $('factText').value = ''; $('factConfirmed').checked = false;
      // 图谱与 Wiki 缓存失效，下次进入重新拉取
      state.graphInited = false;
      state.wikiCache = {};
      loadFacts();
    } catch (e) {
      toast(e.message, 'err');
    } finally {
      btn.disabled = false;
    }
  };

  /* ================= 4.10 审计 ================= */
  async function loadAudit() {
    const data = await api('/api/admin/audit');
    const tbody = $('auditTable').querySelector('tbody');
    tbody.innerHTML = data.records.length ? data.records.map((r) => `
      <tr>
        <td class="small muted">${new Date(r.time * 1000).toLocaleString('zh-CN')}</td>
        <td class="mono small">${esc(r.username)}</td>
        <td><span class="badge gray">${esc(r.action)}</span></td>
        <td class="small">${esc(r.detail || '')}</td>
      </tr>`).join('') : '<tr><td colspan="4"><div class="empty">暂无审计记录</div></td></tr>';
  }

  /* ================= 启动 ================= */
  renderUserCard();
  loadStatus();
  showPage((location.hash.slice(1) || 'overview'));
})();
