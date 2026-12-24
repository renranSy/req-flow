from __future__ import annotations

from app.models import ElementLocator, Flow, FlowStep, Project, RequirementDoc

SAMPLE_PROTOTYPE_HTML = """<!DOCTYPE html>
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
    .shell {
      max-width: 980px;
      margin: 0 auto;
      background: #ffffff;
      border: 1px solid #e4e4e0;
      border-radius: 10px;
      overflow: hidden;
    }
    .topbar {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 16px 22px;
      border-bottom: 1px solid #ecece8;
      background: #fafaf8;
    }
    .topbar h1 { font-size: 16px; font-weight: 600; letter-spacing: -0.01em; }
    .topbar .sub { font-size: 12px; color: #71717a; margin-top: 2px; }
    .btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      height: 34px;
      padding: 0 14px;
      border-radius: 6px;
      border: 1px solid #d4d4ce;
      background: #ffffff;
      color: #18181b;
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
    }
    .btn:hover { background: #f4f4f0; }
    .btn-primary {
      background: #18181b;
      color: #ffffff;
      border-color: #18181b;
    }
    .btn-primary:hover { background: #27272a; }
    .btn-danger {
      color: #b91c1c;
      border-color: #fecaca;
      background: #fef2f2;
    }
    .stats {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      border-bottom: 1px solid #ecece8;
    }
    .stat {
      padding: 14px 22px;
      border-right: 1px solid #ecece8;
    }
    .stat:last-child { border-right: none; }
    .stat-label { font-size: 12px; color: #71717a; }
    .stat-val { font-size: 20px; font-weight: 600; margin-top: 4px; font-variant-numeric: tabular-nums; }
    .toolbar {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding: 14px 22px;
      border-bottom: 1px solid #ecece8;
    }
    .tabs { display: flex; gap: 6px; }
    .tab {
      padding: 5px 11px;
      font-size: 13px;
      border-radius: 6px;
      border: 1px solid transparent;
      background: transparent;
      color: #52525b;
      cursor: pointer;
    }
    .tab.active {
      background: #f0f0ec;
      color: #18181b;
      font-weight: 500;
      border-color: #e4e4de;
    }
    .search-input {
      height: 32px;
      width: 220px;
      padding: 0 10px;
      border: 1px solid #d4d4ce;
      border-radius: 6px;
      font-size: 13px;
    }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th {
      text-align: left;
      padding: 10px 22px;
      font-size: 12px;
      font-weight: 500;
      color: #71717a;
      background: #fafaf8;
      border-bottom: 1px solid #ecece8;
    }
    td {
      padding: 12px 22px;
      border-bottom: 1px solid #f0f0ec;
      vertical-align: middle;
    }
    .badge {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 4px;
      font-size: 12px;
      font-weight: 500;
    }
    .badge-pending { background: #fef3c7; color: #92400e; }
    .badge-director { background: #fee2e2; color: #991b1b; }
    .badge-approved { background: #dcfce7; color: #166534; }
    .overlay {
      position: fixed;
      inset: 0;
      background: rgba(24, 24, 27, 0.36);
      display: none;
      align-items: center;
      justify-content: center;
      z-index: 50;
    }
    .overlay.open { display: flex; }
    .modal {
      width: 460px;
      background: #ffffff;
      border: 1px solid #e4e4e0;
      border-radius: 10px;
      overflow: hidden;
      box-shadow: 0 18px 40px rgba(0, 0, 0, 0.14);
    }
    .modal-head {
      padding: 15px 20px;
      border-bottom: 1px solid #ecece8;
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-weight: 600;
      font-size: 15px;
    }
    .modal-body { padding: 18px 20px; display: flex; flex-direction: column; gap: 14px; }
    .field label { display: block; font-size: 12px; font-weight: 500; color: #3f3f46; margin-bottom: 5px; }
    .field input, .field select, .field textarea {
      width: 100%;
      padding: 8px 10px;
      border: 1px solid #d4d4ce;
      border-radius: 6px;
      font-size: 13px;
      font-family: inherit;
    }
    .risk-banner {
      display: none;
      padding: 10px 12px;
      border-radius: 6px;
      background: #fef2f2;
      border: 1px solid #fecaca;
      color: #991b1b;
      font-size: 12px;
    }
    .risk-banner.show { display: block; }
    .modal-foot {
      padding: 12px 20px;
      background: #fafaf8;
      border-top: 1px solid #ecece8;
      display: flex;
      justify-content: flex-end;
      gap: 8px;
    }
    .toast {
      position: fixed;
      top: 18px;
      right: 18px;
      background: #18181b;
      color: #fff;
      padding: 10px 14px;
      border-radius: 6px;
      font-size: 13px;
      display: none;
      z-index: 80;
    }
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
      <div class="stat">
        <div class="stat-label">待处理申请</div>
        <div class="stat-val" id="statPending">2</div>
      </div>
      <div class="stat">
        <div class="stat-label">触发总监复核</div>
        <div class="stat-val" id="statDirector">1</div>
      </div>
      <div class="stat">
        <div class="stat-label">本月累计金额</div>
        <div class="stat-val" id="statTotal">¥14,800</div>
      </div>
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
        <tr>
          <th>申请单号</th>
          <th>采购事由</th>
          <th>采购类目</th>
          <th>申请金额</th>
          <th>当前节点</th>
          <th>操作</th>
        </tr>
      </thead>
      <tbody id="orderTableBody"></tbody>
    </table>
  </div>

  <!-- 新建采购申请弹窗 -->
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
      tbody.innerHTML = filtered.map(o => `
        <tr>
          <td style="font-family:monospace;color:#52525b">${o.id}</td>
          <td style="font-weight:500">${o.title}</td>
          <td>${o.category}</td>
          <td style="font-variant-numeric:tabular-nums">¥${o.amount.toLocaleString()}</td>
          <td>${statusBadge(o.status)}</td>
          <td>
            ${o.status !== 'approved'
              ? `<button class="btn" style="height:28px;padding:0 10px" data-testid="btn-approve-${o.id}" onclick="approveOrder('${o.id}')">审批通过</button>`
              : '<span style="color:#71717a;font-size:12px">已归档</span>'}
          </td>
        </tr>
      `).join('');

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

    document.getElementById('btnNewOrder').addEventListener('click', () => {
      modal.classList.add('open');
    });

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
      const val = Number(amountInput.value || 0);
      if (val > 5000) {
        riskBanner.classList.add('show');
      } else {
        riskBanner.classList.remove('show');
      }
    });

    document.getElementById('btnSubmitOrder').addEventListener('click', () => {
      const title = document.getElementById('orderTitle').value.trim() || '未命名采购申请';
      const category = document.getElementById('orderCategory').value;
      const amount = Number(amountInput.value || 0);
      const status = amount > 5000 ? 'director' : 'pending';
      const nextNum = String(orders.length + 1).padStart(3, '0');
      orders.unshift({
        id: 'PO-2026-' + nextNum,
        title,
        category,
        amount,
        status
      });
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
</html>
"""

SAMPLE_REQUIREMENT_MD = """# 企业采购审批流 v1.2 需求说明

## 1. 业务背景
为控制部门预算风险，在采购审批工作台中引入 **金额分级风控机制**，明确普通主管审批与总监风控复核的流转边界。

## 2. 核心规则
1. **常规采购流（金额 ≤ 5,000 元）**
   - 发起人点击「新建采购申请」填写采购事由、类目与预估金额；
   - 提交后自动进入「主管待审」节点；
   - 部门主管在列表中可直接点击「审批通过」归档。
2. **高额风控流（金额 > 5,000 元）**
   - 当输入金额实时超过 `5,000` 元时，表单需立即展示红色风控提示条；
   - 发起人需补充立项依据后提交；
   - 提交后自动路由至「总监风控复核」节点，并在「总监风控」筛选页签下高亮追踪。

## 3. 评审演示重点
- 向研发确认金额阈值触发的实时前端反馈与提交后的状态路由；
- 展示筛选页签切换与统计指标联动更新。
"""


def build_default_project() -> Project:
    return Project(
        id="proj_sample_purchase",
        name="企业采购审批工作台 v1.2",
        description="内置示例项目：展示常规审批流与超额风控拦截流程，可直接体验播放、步进、暂停接管与录制。",
        prototypeName="purchase-approval-v1.2.html",
        prototypeHtml=SAMPLE_PROTOTYPE_HTML,
        requirements=[
            RequirementDoc(
                id="doc_sample_prd",
                title="采购审批分级风控 PRD v1.2",
                content=SAMPLE_REQUIREMENT_MD,
                sourceType="markdown",
            )
        ],
        flows=[
            Flow(
                id="flow_purchase_tiered_approval",
                name="采购分级审批：5,000元主管归档与5,001元总监复核",
                description="从初始三条申请开始，分别提交5,000元和5,001元申请，核对提示条、主管审批归档、总监复核追踪和全局统计。用主管待审列表首行定位新单，避免依赖动态单号。",
                source="ai",
                steps=[
                    FlowStep(
                        id="step_init_1",
                        type="highlight",
                        title="核对初始统计",
                        narration="首次加载后，主管待审和总监复核各1单，累计14,800元。待处理申请只计主管待审。",
                        locator=ElementLocator(css=".stats", tag="div"),
                        delayMs=1300,
                    ),
                    FlowStep(
                        id="step_init_2",
                        type="click",
                        title="新建常规申请",
                        narration="先创建一笔金额恰好达到阈值的采购。",
                        locator=ElementLocator(
                            css='[data-testid="btn-new-order"]',
                            text="+ 新建采购申请",
                            tag="button",
                            testId="btn-new-order",
                        ),
                        delayMs=800,
                    ),
                    FlowStep(
                        id="step_init_3",
                        type="input",
                        title="填写设备采购事由",
                        narration="填写可在归档列表核对的事由。",
                        locator=ElementLocator(
                            css='[data-testid="input-order-title"]',
                            text="采购事由",
                            tag="input",
                            testId="input-order-title",
                            placeholder="例如：研发团队显示器增补采购",
                        ),
                        value="研发组增购两台显示器",
                        delayMs=750,
                    ),
                    FlowStep(
                        id="step_init_4",
                        type="select",
                        title="选择办公设备",
                        narration="显示器归入办公设备。",
                        locator=ElementLocator(
                            css='[data-testid="select-order-category"]',
                            text="采购类目",
                            tag="select",
                            testId="select-order-category",
                        ),
                        value="办公设备",
                        delayMs=650,
                    ),
                    FlowStep(
                        id="step_init_5",
                        type="input",
                        title="验证5,000元不触发风控",
                        narration="等于5,000元仍属常规采购，金额框下方不应出现红色提示，无需补充立项依据。",
                        locator=ElementLocator(
                            css='[data-testid="input-order-amount"]',
                            text="预估金额（元）",
                            tag="input",
                            testId="input-order-amount",
                            placeholder="输入金额，超过 5000 将自动触发总监审批",
                        ),
                        value="5000",
                        delayMs=1500,
                    ),
                    FlowStep(
                        id="step_init_6",
                        type="click",
                        title="提交至主管待审",
                        narration="观察进入主管待审的提示。新单排在首行，主管待审增至2单，累计19,800元。",
                        locator=ElementLocator(
                            css='[data-testid="btn-submit-order"]',
                            text="提交审批",
                            tag="button",
                            testId="btn-submit-order",
                        ),
                        delayMs=1700,
                    ),
                    FlowStep(
                        id="step_init_7",
                        type="click",
                        title="筛选主管待审申请",
                        narration="列表仅显示主管待审单，确认首行为研发组显示器申请，金额5,000元。",
                        locator=ElementLocator(
                            css='[data-testid="tab-pending"]',
                            text="主管待审",
                            tag="button",
                            testId="tab-pending",
                        ),
                        delayMs=1100,
                    ),
                    FlowStep(
                        id="step_init_8",
                        type="click",
                        title="主管通过显示器申请",
                        narration="主管直接通过首行新单。该单从待审列表移除，主管待审回到1单，累计金额不变。",
                        locator=ElementLocator(
                            css="#orderTableBody tr:first-child button",
                            text="审批通过",
                            tag="button",
                        ),
                        delayMs=1600,
                    ),
                    FlowStep(
                        id="step_init_9",
                        type="click",
                        title="确认常规申请归档",
                        narration="核对显示器申请的绿色“已通过”标签和“已归档”文字，不再显示审批按钮。",
                        locator=ElementLocator(
                            css='[data-testid="tab-approved"]',
                            text="已通过",
                            tag="button",
                            testId="tab-approved",
                        ),
                        delayMs=1400,
                    ),
                    FlowStep(
                        id="step_init_10",
                        type="click",
                        title="返回全部申请",
                        narration="提交不会自动切换页签，先回到全部申请以便观察新单。",
                        locator=ElementLocator(
                            css='[data-testid="tab-all"]',
                            text="全部申请",
                            tag="button",
                            testId="tab-all",
                        ),
                        delayMs=700,
                    ),
                    FlowStep(
                        id="step_init_11",
                        type="click",
                        title="新建高额申请",
                        narration="第二笔采购演示超过阈值1元的处理规则。",
                        locator=ElementLocator(
                            css='[data-testid="btn-new-order"]',
                            text="+ 新建采购申请",
                            tag="button",
                            testId="btn-new-order",
                        ),
                        delayMs=750,
                    ),
                    FlowStep(
                        id="step_init_12",
                        type="input",
                        title="填写云资源采购事由",
                        narration="用独立事由区分已有云服务器订单。",
                        locator=ElementLocator(
                            css='[data-testid="input-order-title"]',
                            text="采购事由",
                            tag="input",
                            testId="input-order-title",
                            placeholder="例如：研发团队显示器增补采购",
                        ),
                        value="订单系统压测环境扩容",
                        delayMs=750,
                    ),
                    FlowStep(
                        id="step_init_13",
                        type="select",
                        title="选择云服务资源",
                        narration="切换类目，分级仍由金额决定。",
                        locator=ElementLocator(
                            css='[data-testid="select-order-category"]',
                            text="采购类目",
                            tag="select",
                            testId="select-order-category",
                        ),
                        value="云服务资源",
                        delayMs=700,
                    ),
                    FlowStep(
                        id="step_init_14",
                        type="input",
                        title="输入5,001元触发预警",
                        narration="金额超过5,000元时，输入过程中就应显示红色提示，无需失焦或提交。",
                        locator=ElementLocator(
                            css='[data-testid="input-order-amount"]',
                            text="预估金额（元）",
                            tag="input",
                            testId="input-order-amount",
                            placeholder="输入金额，超过 5000 将自动触发总监审批",
                        ),
                        value="5001",
                        delayMs=1200,
                    ),
                    FlowStep(
                        id="step_init_15",
                        type="highlight",
                        title="核对红色风控提示",
                        narration="提示应同时说明总监复核去向和补充立项依据的要求。",
                        locator=ElementLocator(
                            css='[data-testid="risk-banner"]',
                            text="风控提示：当前申请金额已超过 5,000 元阈值，提交后将自动进入「总监复核」节点，并需补充采购立项依据。",
                            tag="div",
                            testId="risk-banner",
                        ),
                        delayMs=1800,
                    ),
                    FlowStep(
                        id="step_init_16",
                        type="input",
                        title="回调至5,000元解除预警",
                        narration="将金额调回阈值，红色提示应立即消失。",
                        locator=ElementLocator(
                            css='[data-testid="input-order-amount"]',
                            text="预估金额（元）",
                            tag="input",
                            testId="input-order-amount",
                            placeholder="输入金额，超过 5000 将自动触发总监审批",
                        ),
                        value="5000",
                        delayMs=1200,
                    ),
                    FlowStep(
                        id="step_init_17",
                        type="input",
                        title="恢复5,001元报价",
                        narration="重新越过阈值，确认提示恢复，按最终金额提交。",
                        locator=ElementLocator(
                            css='[data-testid="input-order-amount"]',
                            text="预估金额（元）",
                            tag="input",
                            testId="input-order-amount",
                            placeholder="输入金额，超过 5000 将自动触发总监审批",
                        ),
                        value="5001",
                        delayMs=1100,
                    ),
                    FlowStep(
                        id="step_init_18",
                        type="input",
                        title="补充立项编号和用途",
                        narration="按需求补充依据。原型提交逻辑尚未校验或保存该字段，留空也不会被拦截。",
                        locator=ElementLocator(
                            css='[data-testid="input-order-reason"]',
                            text="补充说明 / 立项依据",
                            tag="textarea",
                            testId="input-order-reason",
                            placeholder="填写业务背景或立项编号...",
                        ),
                        value="立项编号：RD-2026-018。为订单系统上线前峰值压测，按云服务商报价临时扩容两周。",
                        delayMs=1400,
                    ),
                    FlowStep(
                        id="step_init_19",
                        type="click",
                        title="提交高额申请",
                        narration="观察“已提交：触发总监风控复核”提示。新单直接进入总监复核，不经过主管。",
                        locator=ElementLocator(
                            css='[data-testid="btn-submit-order"]',
                            text="提交审批",
                            tag="button",
                            testId="btn-submit-order",
                        ),
                        delayMs=1700,
                    ),
                    FlowStep(
                        id="step_init_20",
                        type="click",
                        title="筛选总监复核队列",
                        narration="手动切换到总监风控，应显示新增的5,001元申请和原有的8,600元申请。",
                        locator=ElementLocator(
                            css='[data-testid="tab-director"]',
                            text="总监风控",
                            tag="button",
                            testId="tab-director",
                        ),
                        delayMs=1100,
                    ),
                    FlowStep(
                        id="step_init_21",
                        type="highlight",
                        title="确认新单复核状态",
                        narration="核对压测扩容申请的红色节点标签，保留在复核队列，便于跟踪。",
                        locator=ElementLocator(
                            css="#orderTableBody tr:first-child .badge-director",
                            text="总监风控复核",
                            tag="span",
                        ),
                        delayMs=1500,
                    ),
                    FlowStep(
                        id="step_init_22",
                        type="highlight",
                        title="复核两条路径的统计结果",
                        narration="主管待审仍为1单，总监复核由1增至2单，累计24,801元。切换页签只筛选列表，统计始终按全部申请计算。",
                        locator=ElementLocator(css=".stats", tag="div"),
                        delayMs=1800,
                    ),
                ],
            ),
        ],
    )
