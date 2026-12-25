import type { Project } from '@/types/reqflow'

export const DEMO_PROTOTYPE_HTML = `<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>企业采购审批工作台 · 原型 v1.2</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
      background: #f5f5f3;
      color: #18181b;
      line-height: 1.5;
      padding: 24px;
    }
    .shell { max-width: 980px; margin: 0 auto; background: #ffffff; border: 1px solid #e4e4e0; border-radius: 10px; overflow: hidden; }
    .topbar { display: flex; justify-content: space-between; align-items: center; padding: 16px 22px; border-bottom: 1px solid #ecece8; background: #fafaf8; }
    .topbar h1 { font-size: 16px; font-weight: 600; letter-spacing: -0.01em; }
    .topbar .sub { font-size: 12px; color: #71717a; margin-top: 2px; }
    .btn { display: inline-flex; align-items: center; gap: 6px; height: 34px; padding: 0 14px; border-radius: 6px; border: 1px solid #d4d4ce; background: #ffffff; color: #18181b; font-size: 13px; font-weight: 500; cursor: pointer; }
    .btn:hover { background: #f4f4f0; }
    .btn-primary { background: #18181b; color: #ffffff; border-color: #18181b; }
    .btn-primary:hover { background: #27272a; }
    .stats { display: grid; grid-template-columns: repeat(3, 1fr); border-bottom: 1px solid #ecece8; }
    .stat { padding: 14px 22px; border-right: 1px solid #ecece8; }
    .stat:last-child { border-right: none; }
    .stat-label { font-size: 12px; color: #71717a; }
    .stat-val { font-size: 20px; font-weight: 600; margin-top: 4px; font-variant-numeric: tabular-nums; }
    .toolbar { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 14px 22px; border-bottom: 1px solid #ecece8; }
    .tabs { display: flex; gap: 6px; }
    .tab { padding: 5px 11px; font-size: 13px; border-radius: 6px; border: 1px solid transparent; background: transparent; color: #52525b; cursor: pointer; }
    .tab.active { background: #f0f0ec; color: #18181b; font-weight: 500; border-color: #e4e4de; }
    .search-input { height: 32px; width: 220px; padding: 0 10px; border: 1px solid #d4d4ce; border-radius: 6px; font-size: 13px; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th { text-align: left; padding: 10px 22px; font-size: 12px; font-weight: 500; color: #71717a; background: #fafaf8; border-bottom: 1px solid #ecece8; }
    td { padding: 12px 22px; border-bottom: 1px solid #f0f0ec; vertical-align: middle; }
    .badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 12px; font-weight: 500; }
    .badge-pending { background: #fef3c7; color: #92400e; }
    .badge-director { background: #fee2e2; color: #991b1b; }
    .badge-approved { background: #dcfce7; color: #166534; }
    .overlay { position: fixed; inset: 0; background: rgba(24, 24, 27, 0.36); display: none; align-items: center; justify-content: center; z-index: 50; }
    .overlay.open { display: flex; }
    .modal { width: 460px; background: #ffffff; border: 1px solid #e4e4e0; border-radius: 10px; overflow: hidden; box-shadow: 0 18px 40px rgba(0, 0, 0, 0.14); }
    .modal-head { padding: 15px 20px; border-bottom: 1px solid #ecece8; display: flex; justify-content: space-between; align-items: center; font-weight: 600; font-size: 15px; }
    .modal-body { padding: 18px 20px; display: flex; flex-direction: column; gap: 14px; }
    .field label { display: block; font-size: 12px; font-weight: 500; color: #3f3f46; margin-bottom: 5px; }
    .field input, .field select, .field textarea { width: 100%; padding: 8px 10px; border: 1px solid #d4d4ce; border-radius: 6px; font-size: 13px; font-family: inherit; }
    .risk-banner { display: none; padding: 10px 12px; border-radius: 6px; background: #fef2f2; border: 1px solid #fecaca; color: #991b1b; font-size: 12px; }
    .risk-banner.show { display: block; }
    .modal-foot { padding: 12px 20px; background: #fafaf8; border-top: 1px solid #ecece8; display: flex; justify-content: flex-end; gap: 8px; }
    .toast { position: fixed; top: 18px; right: 18px; background: #18181b; color: #fff; padding: 10px 14px; border-radius: 6px; font-size: 13px; display: none; z-index: 80; }
    .toast.show { display: block; }
  </style>
</head>
<body>
  <div class="shell">
    <div class="topbar">
      <div>
        <h1>企业采购审批工作台</h1>
        <div class="sub">需求评审原型 · 支持金额分级风控与加急审批流转</div>
      </div>
      <button class="btn btn-primary" data-testid="btn-new-order" id="btnNewOrder">+ 新建采购申请</button>
    </div>
    <div class="stats">
      <div class="stat"><div class="stat-label">待处理申请</div><div class="stat-val" id="statPending">2</div></div>
      <div class="stat"><div class="stat-label">触发总监复核</div><div class="stat-val" id="statDirector">1</div></div>
      <div class="stat"><div class="stat-label">本月累计金额</div><div class="stat-val" id="statTotal">¥14,800</div></div>
    </div>
    <div class="toolbar">
      <div class="tabs">
        <button class="tab active" data-filter="all" data-testid="tab-all">全部申请</button>
        <button class="tab" data-filter="pending" data-testid="tab-pending">主管待审</button>
        <button class="tab" data-filter="director" data-testid="tab-director">总监风控</button>
        <button class="tab" data-filter="approved" data-testid="tab-approved">已通过</button>
      </div>
      <input class="search-input" data-testid="search-input" id="searchInput" placeholder="搜索申请单标题..." />
    </div>
    <table>
      <thead>
        <tr><th>申请单号</th><th>采购事由</th><th>采购类目</th><th>申请金额</th><th>当前节点</th><th>操作</th></tr>
      </thead>
      <tbody id="orderTableBody"></tbody>
    </table>
  </div>
  <div class="overlay" id="createModal">
    <div class="modal">
      <div class="modal-head">
        <span>新建采购申请</span>
        <button class="btn" style="height:26px;padding:0 8px" data-testid="btn-close-modal" id="btnCloseModal">关闭</button>
      </div>
      <div class="modal-body">
        <div class="field">
          <label for="orderTitle">采购事由</label>
          <input id="orderTitle" data-testid="input-order-title" placeholder="例如：研发团队显示器增补采购" />
        </div>
        <div class="field">
          <label for="orderCategory">采购类目</label>
          <select id="orderCategory" data-testid="select-order-category">
            <option value="办公设备">办公设备</option>
            <option value="云服务资源">云服务资源</option>
            <option value="外部咨询服务">外部咨询服务</option>
          </select>
        </div>
        <div class="field">
          <label for="orderAmount">预估金额（元）</label>
          <input id="orderAmount" type="number" data-testid="input-order-amount" placeholder="输入金额，超过 5000 将自动触发总监审批" />
        </div>
        <div class="risk-banner" id="riskBanner" data-testid="risk-banner">
          风控提示：当前申请金额已超过 5,000 元阈值，提交后将自动进入「总监复核」节点，并需补充采购立项依据。
        </div>
        <div class="field">
          <label for="orderReason">补充说明 / 立项依据</label>
          <textarea id="orderReason" rows="2" data-testid="input-order-reason" placeholder="填写业务背景或立项编号..."></textarea>
        </div>
      </div>
      <div class="modal-foot">
        <button class="btn" data-testid="btn-cancel-create" id="btnCancelCreate">取消</button>
        <button class="btn btn-primary" data-testid="btn-submit-order" id="btnSubmitOrder">提交审批</button>
      </div>
    </div>
  </div>
  <div class="toast" id="toast"></div>
  <script>
    const orders = [
      { id: 'PO-2026-001', title: '测试机采购（iOS / Android）', category: '办公设备', amount: 3200, status: 'pending' },
      { id: 'PO-2026-002', title: '季度云服务器扩容包', category: '云服务资源', amount: 8600, status: 'director' },
      { id: 'PO-2026-003', title: '团队人体工学椅采购', category: '办公设备', amount: 3000, status: 'approved' }
    ];
    let activeFilter = 'all';
    let keyword = '';
    const tbody = document.getElementById('orderTableBody');
    const modal = document.getElementById('createModal');
    const riskBanner = document.getElementById('riskBanner');
    const amountInput = document.getElementById('orderAmount');
    function showToast(msg) {
      const el = document.getElementById('toast');
      el.textContent = msg;
      el.classList.add('show');
      setTimeout(() => el.classList.remove('show'), 2600);
    }
    function statusBadge(status) {
      if (status === 'pending') return '<span class="badge badge-pending">主管待审</span>';
      if (status === 'director') return '<span class="badge badge-director">总监风控复核</span>';
      return '<span class="badge badge-approved">已通过</span>';
    }
    function render() {
      const filtered = orders.filter(o => {
        const matchTab = activeFilter === 'all' || o.status === activeFilter;
        const matchKw = !keyword || o.title.includes(keyword) || o.id.includes(keyword);
        return matchTab && matchKw;
      });
      tbody.innerHTML = filtered.map(o => \`
        <tr>
          <td style="font-family:monospace;color:#52525b">\${o.id}</td>
          <td style="font-weight:500">\${o.title}</td>
          <td>\${o.category}</td>
          <td style="font-variant-numeric:tabular-nums">¥\${o.amount.toLocaleString()}</td>
          <td>\${statusBadge(o.status)}</td>
          <td>\${o.status !== 'approved'
            ? \`<button class="btn" style="height:28px;padding:0 10px" data-testid="btn-approve-\${o.id}" onclick="approveOrder('\${o.id}')">审批通过</button>\`
            : '<span style="color:#71717a;font-size:12px">已归档</span>'}</td>
        </tr>
      \`).join('');
      document.getElementById('statPending').textContent = orders.filter(o => o.status === 'pending').length;
      document.getElementById('statDirector').textContent = orders.filter(o => o.status === 'director').length;
      const total = orders.reduce((s, o) => s + o.amount, 0);
      document.getElementById('statTotal').textContent = '¥' + total.toLocaleString();
    }
    window.approveOrder = function(id) {
      const item = orders.find(o => o.id === id);
      if (!item) return;
      item.status = 'approved';
      render();
      showToast('申请单 ' + id + ' 已审批通过');
    };
    document.getElementById('btnNewOrder').addEventListener('click', () => modal.classList.add('open'));
    function closeModal() {
      modal.classList.remove('open');
      document.getElementById('orderTitle').value = '';
      amountInput.value = '';
      document.getElementById('orderReason').value = '';
      riskBanner.classList.remove('show');
    }
    document.getElementById('btnCloseModal').addEventListener('click', closeModal);
    document.getElementById('btnCancelCreate').addEventListener('click', closeModal);
    amountInput.addEventListener('input', () => {
      if (Number(amountInput.value || 0) > 5000) riskBanner.classList.add('show');
      else riskBanner.classList.remove('show');
    });
    document.getElementById('btnSubmitOrder').addEventListener('click', () => {
      const title = document.getElementById('orderTitle').value.trim() || '未命名采购申请';
      const category = document.getElementById('orderCategory').value;
      const amount = Number(amountInput.value || 0);
      const status = amount > 5000 ? 'director' : 'pending';
      const nextNum = String(orders.length + 1).padStart(3, '0');
      orders.unshift({ id: 'PO-2026-' + nextNum, title, category, amount, status });
      closeModal();
      render();
      showToast(status === 'director' ? '已提交：触发总监风控复核' : '已提交：进入主管待审');
    });
    document.querySelectorAll('.tab').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        activeFilter = btn.dataset.filter;
        render();
      });
    });
    document.getElementById('searchInput').addEventListener('input', (e) => {
      keyword = e.target.value.trim();
      render();
    });
    render();
  </script>
</body>
</html>`

const EMPTY_LOC = {
  css: '',
  text: '',
  tag: '',
  testId: '',
  ariaLabel: '',
  placeholder: '',
  name: '',
}

export function buildDemoProject(): Project {
  const now = new Date().toISOString()
  return {
    id: 'proj_sample_purchase',
    name: '企业采购审批工作台 v1.2',
    description: '内置示例项目：体验虚拟鼠标回放、暂停接管、手动录制与独立 HTML 导出。',
    prototypeName: 'purchase-approval-v1.2.html',
    prototypeHtml: DEMO_PROTOTYPE_HTML,
    requirements: [
      {
        id: 'doc_sample_prd',
        title: '采购审批分级风控 PRD v1.2',
        sourceType: 'markdown',
        updatedAt: now,
        content: `# 企业采购审批流 v1.2 需求说明

## 1. 业务背景
为控制部门预算风险，在采购审批工作台中引入 **金额分级风控机制**，明确普通主管审批与总监风控复核的流转边界。

## 2. 核心规则
1. **常规采购流（金额 ≤ 5,000 元）**
   - 发起人点击「新建采购申请」填写采购事由、类目与预估金额；
   - 提交后自动进入「主管待审」节点；
   - 部门主管在列表中可直接点击「审批通过」归档。
2. **高额风控流（金额 > 5,000 元）**
   - 当输入金额实时超过 \`5,000\` 元时，表单需立即展示红色风控提示条；
   - 发起人需补充立项依据后提交；
   - 提交后自动路由至「总监风控复核」节点，并在「总监风控」筛选页签下高亮追踪。`,
      },
    ],
    flows: [
      {
        id: 'flow_purchase_tiered_approval',
        name: '采购分级审批：5,000元主管归档与5,001元总监复核',
        description:
          '从初始三条申请开始，分别提交5,000元和5,001元申请，核对提示条、主管审批归档、总监复核追踪和全局统计。',
        source: 'ai',
        createdAt: now,
        updatedAt: now,
        steps: [
          {
            id: 'step_init_1',
            type: 'highlight',
            title: '核对初始统计',
            narration: '首次加载后，主管待审和总监复核各1单，累计14,800元。待处理申请只计主管待审。',
            locator: { ...EMPTY_LOC, css: '.stats', tag: 'div' },
            value: '',
            delayMs: 1300,
          },
          {
            id: 'step_init_2',
            type: 'click',
            title: '新建常规申请',
            narration: '先创建一笔金额恰好达到阈值的采购。',
            locator: { ...EMPTY_LOC, css: '[data-testid="btn-new-order"]', text: '+ 新建采购申请', tag: 'button', testId: 'btn-new-order' },
            value: '',
            delayMs: 800,
          },
          {
            id: 'step_init_3',
            type: 'input',
            title: '填写设备采购事由',
            narration: '填写可在归档列表核对的事由。',
            locator: { ...EMPTY_LOC, css: '[data-testid="input-order-title"]', text: '采购事由', tag: 'input', testId: 'input-order-title', placeholder: '例如：研发团队显示器增补采购' },
            value: '研发组增购两台显示器',
            delayMs: 750,
          },
          {
            id: 'step_init_4',
            type: 'select',
            title: '选择办公设备',
            narration: '显示器归入办公设备。',
            locator: { ...EMPTY_LOC, css: '[data-testid="select-order-category"]', text: '采购类目', tag: 'select', testId: 'select-order-category' },
            value: '办公设备',
            delayMs: 650,
          },
          {
            id: 'step_init_5',
            type: 'input',
            title: '验证5,000元不触发风控',
            narration: '等于5,000元仍属常规采购，金额框下方不应出现红色提示，无需补充立项依据。',
            locator: { ...EMPTY_LOC, css: '[data-testid="input-order-amount"]', text: '预估金额（元）', tag: 'input', testId: 'input-order-amount' },
            value: '5000',
            delayMs: 1500,
          },
          {
            id: 'step_init_6',
            type: 'click',
            title: '提交至主管待审',
            narration: '观察进入主管待审的提示。新单排在首行，主管待审增至2单，累计19,800元。',
            locator: { ...EMPTY_LOC, css: '[data-testid="btn-submit-order"]', text: '提交审批', tag: 'button', testId: 'btn-submit-order' },
            value: '',
            delayMs: 1700,
          },
          {
            id: 'step_init_7',
            type: 'click',
            title: '筛选主管待审申请',
            narration: '列表仅显示主管待审单，确认首行为研发组显示器申请，金额5,000元。',
            locator: { ...EMPTY_LOC, css: '[data-testid="tab-pending"]', text: '主管待审', tag: 'button', testId: 'tab-pending' },
            value: '',
            delayMs: 1100,
          },
          {
            id: 'step_init_8',
            type: 'click',
            title: '主管通过显示器申请',
            narration: '主管直接通过首行新单。该单从待审列表移除，主管待审回到1单，累计金额不变。',
            locator: { ...EMPTY_LOC, css: '#orderTableBody tr:first-child button', text: '审批通过', tag: 'button' },
            value: '',
            delayMs: 1600,
          },
          {
            id: 'step_init_9',
            type: 'click',
            title: '确认常规申请归档',
            narration: '核对显示器申请的绿色“已通过”标签和“已归档”文字，不再显示审批按钮。',
            locator: { ...EMPTY_LOC, css: '[data-testid="tab-approved"]', text: '已通过', tag: 'button', testId: 'tab-approved' },
            value: '',
            delayMs: 1400,
          },
          {
            id: 'step_init_10',
            type: 'click',
            title: '返回全部申请',
            narration: '提交不会自动切换页签，先回到全部申请以便观察新单。',
            locator: { ...EMPTY_LOC, css: '[data-testid="tab-all"]', text: '全部申请', tag: 'button', testId: 'tab-all' },
            value: '',
            delayMs: 700,
          },
          {
            id: 'step_init_11',
            type: 'click',
            title: '新建高额申请',
            narration: '第二笔采购演示超过阈值1元的处理规则。',
            locator: { ...EMPTY_LOC, css: '[data-testid="btn-new-order"]', text: '+ 新建采购申请', tag: 'button', testId: 'btn-new-order' },
            value: '',
            delayMs: 750,
          },
          {
            id: 'step_init_12',
            type: 'input',
            title: '填写云资源采购事由',
            narration: '用独立事由区分已有云服务器订单。',
            locator: { ...EMPTY_LOC, css: '[data-testid="input-order-title"]', text: '采购事由', tag: 'input', testId: 'input-order-title' },
            value: '订单系统压测环境扩容',
            delayMs: 750,
          },
          {
            id: 'step_init_13',
            type: 'select',
            title: '选择云服务资源',
            narration: '切换类目，分级仍由金额决定。',
            locator: { ...EMPTY_LOC, css: '[data-testid="select-order-category"]', text: '采购类目', tag: 'select', testId: 'select-order-category' },
            value: '云服务资源',
            delayMs: 700,
          },
          {
            id: 'step_init_14',
            type: 'input',
            title: '输入5,001元触发预警',
            narration: '金额超过5,000元时，输入过程中就应显示红色提示，无需失焦或提交。',
            locator: { ...EMPTY_LOC, css: '[data-testid="input-order-amount"]', text: '预估金额（元）', tag: 'input', testId: 'input-order-amount' },
            value: '5001',
            delayMs: 1200,
          },
          {
            id: 'step_init_15',
            type: 'highlight',
            title: '核对红色风控提示',
            narration: '提示应同时说明总监复核去向和补充立项依据的要求。',
            locator: { ...EMPTY_LOC, css: '[data-testid="risk-banner"]', tag: 'div', testId: 'risk-banner' },
            value: '',
            delayMs: 1800,
          },
          {
            id: 'step_init_16',
            type: 'input',
            title: '回调至5,000元解除预警',
            narration: '将金额调回阈值，红色提示应立即消失。',
            locator: { ...EMPTY_LOC, css: '[data-testid="input-order-amount"]', text: '预估金额（元）', tag: 'input', testId: 'input-order-amount' },
            value: '5000',
            delayMs: 1200,
          },
          {
            id: 'step_init_17',
            type: 'input',
            title: '恢复5,001元报价',
            narration: '重新越过阈值，确认提示恢复，按最终金额提交。',
            locator: { ...EMPTY_LOC, css: '[data-testid="input-order-amount"]', text: '预估金额（元）', tag: 'input', testId: 'input-order-amount' },
            value: '5001',
            delayMs: 1100,
          },
          {
            id: 'step_init_18',
            type: 'input',
            title: '补充立项编号和用途',
            narration: '按需求补充依据。原型提交逻辑尚未校验或保存该字段，留空也不会被拦截。',
            locator: { ...EMPTY_LOC, css: '[data-testid="input-order-reason"]', text: '补充说明 / 立项依据', tag: 'textarea', testId: 'input-order-reason' },
            value: '立项编号：RD-2026-018。为订单系统上线前峰值压测，按云服务商报价临时扩容两周。',
            delayMs: 1400,
          },
          {
            id: 'step_init_19',
            type: 'click',
            title: '提交高额申请',
            narration: '观察“已提交：触发总监风控复核”提示。新单直接进入总监复核，不经过主管。',
            locator: { ...EMPTY_LOC, css: '[data-testid="btn-submit-order"]', text: '提交审批', tag: 'button', testId: 'btn-submit-order' },
            value: '',
            delayMs: 1700,
          },
          {
            id: 'step_init_20',
            type: 'click',
            title: '筛选总监复核队列',
            narration: '手动切换到总监风控，应显示新增的5,001元申请和原有的8,600元申请。',
            locator: { ...EMPTY_LOC, css: '[data-testid="tab-director"]', text: '总监风控', tag: 'button', testId: 'tab-director' },
            value: '',
            delayMs: 1100,
          },
          {
            id: 'step_init_21',
            type: 'highlight',
            title: '确认新单复核状态',
            narration: '核对压测扩容申请的红色节点标签，保留在复核队列，便于跟踪。',
            locator: { ...EMPTY_LOC, css: '#orderTableBody tr:first-child .badge-director', text: '总监风控复核', tag: 'span' },
            value: '',
            delayMs: 1500,
          },
          {
            id: 'step_init_22',
            type: 'highlight',
            title: '复核两条路径的统计结果',
            narration: '主管待审仍为1单，总监复核由1增至2单，累计24,801元。切换页签只筛选列表，统计始终按全部申请计算。',
            locator: { ...EMPTY_LOC, css: '.stats', tag: 'div' },
            value: '',
            delayMs: 1800,
          },
        ],
      },
    ],
    createdAt: now,
    updatedAt: now,
  }
}

export function buildClientStandaloneHtml(project: Project): string {
  const flowsJson = JSON.stringify(project.flows).replace(/<\//g, '<\\/')
  const script = `<script data-reqflow-standalone="true">
(function(){
  const FLOWS = ${flowsJson};
  if(!Array.isArray(FLOWS) || FLOWS.length === 0) return;
  const host = document.createElement('div');
  host.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:2147483647;';
  document.documentElement.appendChild(host);
  const shadow = host.attachShadow({ mode: 'open' });
  shadow.innerHTML = \`
    <style>
      * { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", sans-serif; }
      .cursor { position:fixed;left:0;top:0;width:24px;height:24px;transform:translate(-100px,-100px);transition:transform 420ms cubic-bezier(0.22,1,0.36,1);pointer-events:none;z-index:30;filter:drop-shadow(0 2px 6px rgba(0,0,0,0.28)); }
      .ring { position:fixed;border:2px solid #1d4ed8;border-radius:6px;background:rgba(29,78,216,0.06);pointer-events:none;transition:opacity 160ms ease;opacity:0;z-index:20; }
      .ring.visible { opacity:1; }
      .callout { position:fixed;max-width:320px;background:#18181b;color:#fafafa;padding:10px 14px;border-radius:8px;box-shadow:0 12px 30px rgba(0,0,0,0.22);pointer-events:none;display:none;z-index:28;font-size:12.5px;line-height:1.5; }
      .callout-head { font-weight:600;margin-bottom:3px;display:flex;gap:6px;align-items:center; }
      .callout-idx { font-family:ui-monospace,monospace;font-size:11px;color:#93c5fd; }
      .callout-body { color:#d4d4d8; }
      .dock { position:fixed;bottom:16px;left:50%;transform:translateX(-50%);pointer-events:auto;display:flex;align-items:center;gap:8px;background:rgba(255,255,255,0.96);border:1px solid #d4d4ce;border-radius:10px;padding:8px 12px;box-shadow:0 10px 28px rgba(0,0,0,0.12);font-size:12.5px; }
      select,button { height:30px;border-radius:6px;border:1px solid #d4d4ce;background:#fff;color:#18181b;padding:0 10px;font-size:12.5px;cursor:pointer; }
      button.primary { background:#18181b;color:#fff;border-color:#18181b; }
    </style>
    <div class="ring" id="rfRing"></div>
    <div class="callout" id="rfCallout"><div class="callout-head"><span class="callout-idx" id="rfIdx"></span><span id="rfTitle"></span></div><div class="callout-body" id="rfNote"></div></div>
    <svg class="cursor" id="rfCursor" viewBox="0 0 24 24" fill="none"><path d="M4.2 3.2L19.4 11.9L12.3 13.7L9.4 20.6L4.2 3.2Z" fill="#1d4ed8" stroke="#ffffff" stroke-width="1.8" stroke-linejoin="round"/></svg>
    <div class="dock"><select id="rfFlowSelect"></select><button id="rfPrev">重置</button><button class="primary" id="rfPlay">播放</button><button id="rfNext">下一步</button><span id="rfStepLabel">0 / 0</span></div>
  \`;
  const cursor = shadow.getElementById('rfCursor');
  const ring = shadow.getElementById('rfRing');
  const callout = shadow.getElementById('rfCallout');
  const rfIdx = shadow.getElementById('rfIdx');
  const rfTitle = shadow.getElementById('rfTitle');
  const rfNote = shadow.getElementById('rfNote');
  const select = shadow.getElementById('rfFlowSelect');
  const stepLabel = shadow.getElementById('rfStepLabel');
  const playBtn = shadow.getElementById('rfPlay');
  FLOWS.forEach((f,i)=>{ const o=document.createElement('option'); o.value=String(i); o.textContent=f.name; select.appendChild(o); });
  let flowIdx=0, stepIdx=-1, playing=false, timer=null;
  function findEl(loc){
    if(!loc) return null;
    if(loc.testId){ const e=document.querySelector('[data-testid="'+CSS.escape(loc.testId)+'"]'); if(e) return e; }
    if(loc.css){ try{ const e=document.querySelector(loc.css); if(e) return e; }catch{} }
    return null;
  }
  function setVal(el,val){
    const proto=el.tagName==='TEXTAREA'?HTMLTextAreaElement.prototype:HTMLInputElement.prototype;
    const setter=Object.getOwnPropertyDescriptor(proto,'value')?.set;
    if(setter) setter.call(el,val); else el.value=val;
    el.dispatchEvent(new Event('input',{bubbles:true})); el.dispatchEvent(new Event('change',{bubbles:true}));
  }
  function upd(){ const steps=FLOWS[flowIdx].steps||[]; stepLabel.textContent=(Math.max(0,stepIdx+1))+' / '+steps.length; playBtn.textContent=playing?'暂停':'播放'; }
  async function run(index){
    const steps=FLOWS[flowIdx].steps||[];
    if(index<0||index>=steps.length){ playing=false; upd(); return; }
    stepIdx=index; upd();
    const step=steps[index], el=findEl(step.locator);
    if(el){
      el.scrollIntoView({behavior:'smooth',block:'center'});
      const rect=el.getBoundingClientRect(), cx=rect.left+rect.width/2, cy=rect.top+rect.height/2;
      ring.style.left=(rect.left-3)+'px'; ring.style.top=(rect.top-3)+'px'; ring.style.width=(rect.width+6)+'px'; ring.style.height=(rect.height+6)+'px'; ring.classList.add('visible');
      cursor.style.transform='translate('+(cx-4)+'px,'+(cy-3)+'px)';
      rfIdx.textContent=String(index+1).padStart(2,'0'); rfTitle.textContent=step.title||step.type; rfNote.textContent=step.narration||'';
      callout.style.display='block';
      callout.style.left=Math.min(window.innerWidth-336,Math.max(12,rect.left))+'px';
      callout.style.top=(rect.bottom+92>window.innerHeight?Math.max(12,rect.top-84):rect.bottom+12)+'px';
      await new Promise(r=>setTimeout(r,390));
      ring.classList.remove('visible');
      await new Promise(r=>setTimeout(r,40));
      if(step.type==='click') el.click();
      else if(step.type==='input'){ el.focus(); setVal(el,step.value||''); }
      else if(step.type==='select'){ el.value=step.value||''; el.dispatchEvent(new Event('change',{bubbles:true})); }
    }
    if(playing){ timer=setTimeout(()=>{ if(stepIdx+1<steps.length) run(stepIdx+1); else { playing=false; upd(); } }, step.delayMs||950); }
  }
  playBtn.onclick=()=>{ if(playing){ playing=false; clearTimeout(timer); upd(); } else { playing=true; const steps=FLOWS[flowIdx].steps||[]; run(stepIdx+1>=steps.length?0:stepIdx+1); } };
  shadow.getElementById('rfNext').onclick=()=>{ playing=false; clearTimeout(timer); run(stepIdx+1); };
  shadow.getElementById('rfPrev').onclick=()=>{ location.reload(); };
  select.onchange=()=>{ playing=false; clearTimeout(timer); flowIdx=Number(select.value); stepIdx=-1; upd(); };
  upd();
})();
<\/script>`
  const html = project.prototypeHtml || '<!DOCTYPE html><html><body></body></html>'
  return html.includes('</body>') ? html.replace('</body>', `${script}\n</body>`) : `${html}\n${script}`
}
