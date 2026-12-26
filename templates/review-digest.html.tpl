<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>审阅看板 — {{TASK_TITLE}}</title>
  <style>
    :root {
      --bg: #f8fafc;
      --surface: #ffffff;
      --surface-2: #f1f5f9;
      --border: #e2e8f0;
      --text: #0f172a;
      --muted: #475569;
      --accent: #2563eb;
      --accent-bg: rgba(37, 99, 235, 0.1);
      --red: #dc2626;
      --red-bg: rgba(220, 38, 38, 0.1);
      --amber: #d97706;
      --amber-bg: rgba(217, 119, 6, 0.12);
      --green: #16a34a;
      --green-bg: rgba(22, 163, 74, 0.1);
      --radius: 10px;
      --font: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
    }

    [data-theme="dark"] {
      --bg: #0b0f17;
      --surface: #111827;
      --surface-2: #1e293b;
      --border: #243047;
      --text: #e5ecf6;
      --muted: #94a3b8;
      --accent: #60a5fa;
      --accent-bg: rgba(96, 165, 250, 0.15);
      --red: #f87171;
      --red-bg: rgba(248, 113, 113, 0.15);
      --amber: #fbbf24;
      --amber-bg: rgba(251, 191, 36, 0.15);
      --green: #4ade80;
      --green-bg: rgba(74, 222, 128, 0.15);
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: var(--font);
      background: var(--bg);
      color: var(--text);
      line-height: 1.6;
      padding: 24px 20px 64px;
    }
    .container { max-width: 1120px; margin: 0 auto; }

    .banner {
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 12px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 16px 20px;
      margin-bottom: 16px;
    }
    .banner h1 { font-size: 20px; font-weight: 700; }
    .banner .meta { font-size: 13px; color: var(--muted); margin-top: 4px; }

    .summary-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 12px;
      margin-bottom: 16px;
    }
    .stat-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 14px 16px;
    }
    .stat-label { font-size: 12px; color: var(--muted); }
    .stat-value { font-size: 20px; font-weight: 700; margin-top: 4px; }
    .stat-sub { font-size: 13px; color: var(--muted); margin-top: 2px; }

    .toolbar {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 16px;
    }
    .filters { display: flex; flex-wrap: wrap; gap: 6px; }
    .pill, .btn {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 13px;
      cursor: pointer;
    }
    .pill.active {
      background: var(--accent);
      color: #ffffff;
      border-color: var(--accent);
    }
    .actions { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    .search {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      padding: 6px 12px;
      border-radius: 8px;
      font-size: 13px;
      min-width: 200px;
    }

    .items { display: flex; flex-direction: column; gap: 10px; }
    details.item {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 12px 16px;
    }
    details.item[data-category="risk"] { border-left: 4px solid var(--red); }
    details.item[data-category="decision"] { border-left: 4px solid var(--amber); }
    details.item[data-category="change"] { border-left: 4px solid var(--accent); }
    details.item[data-category="passed"] { border-left: 4px solid var(--green); }

    summary {
      cursor: pointer;
      font-weight: 600;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      list-style: none;
    }
    summary::-webkit-details-marker { display: none; }
    .badge {
      font-size: 12px;
      padding: 2px 8px;
      border-radius: 999px;
      font-weight: 600;
      white-space: nowrap;
    }
    .badge-risk { background: var(--red-bg); color: var(--red); }
    .badge-decision { background: var(--amber-bg); color: var(--amber); }
    .badge-change { background: var(--accent-bg); color: var(--accent); }
    .badge-passed { background: var(--green-bg); color: var(--green); }

    .item-body {
      margin-top: 10px;
      padding-top: 10px;
      border-top: 1px solid var(--border);
      font-size: 14px;
    }
    .source-ref {
      margin-top: 8px;
      font-size: 12px;
      color: var(--muted);
    }
    .hidden { display: none !important; }
  </style>
</head>
<body>
  <div class="container">
    <header class="banner">
      <div>
        <h1>{{TASK_TITLE}} — 交付审阅看板</h1>
        <p class="meta">只读聚合视图，完整事实以对应 Markdown 源文档为准 · 更新时间：{{UPDATED_AT}}</p>
      </div>
      <button type="button" class="btn" id="themeToggle">切换浅/深色</button>
    </header>

    <section class="summary-grid" aria-label="30 秒决策摘要">
      <div class="stat-card">
        <div class="stat-label">核心结论</div>
        <div class="stat-value">{{OVERALL_STATUS}}</div>
        <div class="stat-sub">{{ONE_LINE_SUMMARY}}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">异常与风险</div>
        <div class="stat-value">{{RISK_COUNT}} 项</div>
        <div class="stat-sub">默认置顶展开，优先处理</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">待你拍板</div>
        <div class="stat-value">{{DECISION_COUNT}} 项</div>
        <div class="stat-sub">需人工确认后推进</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">已通过验证</div>
        <div class="stat-value">{{PASSED_SUMMARY}}</div>
        <div class="stat-sub">默认折叠，点击可下钻</div>
      </div>
    </section>

    <div class="toolbar">
      <div class="filters" role="group" aria-label="按类型筛选">
        <button type="button" class="pill active" data-filter="all">全部</button>
        <button type="button" class="pill" data-filter="risk">异常与风险</button>
        <button type="button" class="pill" data-filter="decision">待拍板</button>
        <button type="button" class="pill" data-filter="change">变更清单</button>
        <button type="button" class="pill" data-filter="passed">已通过</button>
      </div>
      <div class="actions">
        <input type="search" class="search" id="searchInput" placeholder="输入关键词过滤..." />
        <button type="button" class="btn" id="expandAll">全部展开</button>
        <button type="button" class="btn" id="collapseAll">全部折叠</button>
      </div>
    </div>

    <main class="items" id="itemList">
      <!-- 异常与待拍板项默认带 open 属性；已通过项默认省略 open -->
      <details class="item" data-category="risk" open>
        <summary>
          <span>❌ 示例：连点提交按钮会产生重复订单流水</span>
          <span class="badge badge-risk">高风险</span>
        </summary>
        <div class="item-body">
          <p>快速连续点击提交 2 次，后端未做幂等拦截，生成了 2 条待支付流水。</p>
          <p class="source-ref">来源：04-测试报告/集成测试报告.md（DEF-01）</p>
        </div>
      </details>

      <details class="item" data-category="decision" open>
        <summary>
          <span>⏳ 示例：是否允许旧版 App 在 24 小时内读到旧缓存？</span>
          <span class="badge badge-decision">待拍板</span>
        </summary>
        <div class="item-body">
          <p>推荐允许（改动最小，24 小时后自动失效）；若不允许，需同步修改公共网关。</p>
          <p class="source-ref">来源：02-技术方案/技术方案.md · 关键取舍</p>
        </div>
      </details>

      <details class="item" data-category="change">
        <summary>
          <span>📝 示例：账号换绑频次限制改为终身 1 次</span>
          <span class="badge badge-change">变更</span>
        </summary>
        <div class="item-body">
          <p>Before：每月限 1 次 → After：终身限 1 次，超限返回错误码 4009。</p>
          <p class="source-ref">来源：01-需求澄清/需求澄清.md（R3 终身限一次）</p>
        </div>
      </details>

      <details class="item" data-category="passed">
        <summary>
          <span>✅ 示例：常规换绑与权限校验用例（49/52 通过）</span>
          <span class="badge badge-passed">已通过</span>
        </summary>
        <div class="item-body">
          <p>正向换绑、未登录拦截、错误验证码拦截均已通过自动化与浏览器实测。</p>
          <p class="source-ref">来源：04-测试报告/集成测试用例.md</p>
        </div>
      </details>
    </main>
  </div>

  <script>
    (function () {
      const pills = document.querySelectorAll('.pill');
      const items = document.querySelectorAll('details.item');
      const searchInput = document.getElementById('searchInput');
      const themeToggle = document.getElementById('themeToggle');
      let currentFilter = 'all';

      function applyFilters() {
        const keyword = searchInput.value.trim().toLowerCase();
        items.forEach((item) => {
          const cat = item.dataset.category || '';
          const matchCat = currentFilter === 'all' || cat === currentFilter;
          const matchText = !keyword || item.textContent.toLowerCase().includes(keyword);
          item.classList.toggle('hidden', !(matchCat && matchText));
        });
      }

      pills.forEach((pill) => {
        pill.addEventListener('click', () => {
          pills.forEach((p) => p.classList.remove('active'));
          pill.classList.add('active');
          currentFilter = pill.dataset.filter;
          applyFilters();
        });
      });

      searchInput.addEventListener('input', applyFilters);

      document.getElementById('expandAll').addEventListener('click', () => {
        items.forEach((item) => {
          if (!item.classList.contains('hidden')) item.open = true;
        });
      });

      document.getElementById('collapseAll').addEventListener('click', () => {
        items.forEach((item) => {
          if (!item.classList.contains('hidden')) item.open = false;
        });
      });

      themeToggle.addEventListener('click', () => {
        const root = document.documentElement;
        root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
      });
    })();
  </script>
</body>
</html>
