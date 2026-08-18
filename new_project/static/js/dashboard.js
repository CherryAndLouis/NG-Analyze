// Dashboard JS v3 - Enhanced Statistics
console.log('Loading Dashboard JS v3 - Enhanced Statistics');

let currentVersion = 'V9';

// 页面加载时初始化
document.addEventListener('DOMContentLoaded', function() {
    loadVersions();
    loadDashboard();
});

// 加载版本列表
function loadVersions() {
    fetch('/api/versions')
        .then(response => response.json())
        .then(versions => {
            const select = document.getElementById('version-select');
            select.innerHTML = versions.map(v => 
                `<option value="${v}" ${v === currentVersion ? 'selected' : ''}>${v}</option>`
            ).join('');
            if (versions.length > 0 && !versions.includes(currentVersion)) {
                currentVersion = versions[0];
            }
        })
        .catch(error => console.error('加载版本失败:', error));
}

// 切换版本
function changeVersion() {
    currentVersion = document.getElementById('version-select').value;
    loadDashboard();
}

// 加载看板数据
function loadDashboard() {
    loadBasicStats();
    loadTodayStats();  // 新增：当天统计
    loadNGAnalysisStats();  // 新增：NG分析统计
    loadExecutionQualityStats();
    loadStabilityStats();
    loadExecutionEfficiency();
    loadTeamStats();
    loadCategoryStats();
    loadTrendData();
}

// 加载基础统计
function loadBasicStats() {
    fetch(`/api/dashboard/basic-stats?version=${currentVersion}`)
        .then(response => response.json())
        .then(data => {
            document.getElementById('total-scripts').textContent = data.total || 0;
            // 5种ITC状态
            document.getElementById('ok-scripts').textContent = data.ok || 0;
            document.getElementById('ng-scripts').textContent = data.ng || 0;
            document.getElementById('error-scripts').textContent = data.error || 0;
            document.getElementById('not-test-scripts').textContent = data.not_test || 0;
            document.getElementById('not-support-scripts').textContent = data.not_support || 0;
            document.getElementById('never-run-scripts').textContent = data.never_run || 0;
            // BUG导致NG的脚本数量
            document.getElementById('bug-ng-scripts').textContent = data.bug_ng_count || 0;
            // 命令行不支持NG的脚本数量
            document.getElementById('cmd-not-support-scripts').textContent = data.cmd_not_support_count || 0;
            // flaky脚本数量
            const flakyEl = document.getElementById('flaky-count');
            if (flakyEl) {
                flakyEl.textContent = data.flaky_count || 0;
            }
        })
        .catch(error => console.error('加载基础统计失败:', error));
}

// 加载当天统计（昨天执行的数据）
function loadTodayStats() {
    fetch(`/api/dashboard/today-stats?version=${currentVersion}`)
        .then(response => response.json())
        .then(data => {
            // 显示日期
            const dateSpan = document.getElementById('today-stats-date');
            if (dateSpan && data.date) {
                dateSpan.textContent = `(${data.date})`;
            }
            
            document.getElementById('today-total').textContent = data.total || 0;
            document.getElementById('today-ok').textContent = data.ok || 0;
            document.getElementById('today-ng').textContent = data.ng || 0;
            document.getElementById('today-error').textContent = data.error || 0;
            document.getElementById('today-not-test').textContent = data.not_test || 0;
            document.getElementById('today-not-support').textContent = data.not_support || 0;
        })
        .catch(error => console.error('加载当天统计失败:', error));
}

// 加载NG分析统计
function loadNGAnalysisStats() {
    fetch(`/api/ng-analysis/stats?version=${currentVersion}`)
        .then(response => response.json())
        .then(data => {
            document.getElementById('ng-total').textContent = data.total_ng || 0;
            document.getElementById('ng-high-priority').textContent = data.high_priority || 0;
            document.getElementById('ng-pending').textContent = data.pending || 0;
            document.getElementById('ng-analyzed').textContent = data.analyzed || 0;
            document.getElementById('ng-fixing').textContent = data.fixing || 0;
            document.getElementById('ng-fixed').textContent = data.fixed || 0;
        })
        .catch(error => console.error('加载NG分析统计失败:', error));
}

// 加载执行质量统计
function loadExecutionQualityStats() {
    fetch(`/api/dashboard/execution-quality?version=${currentVersion}`)
        .then(response => response.json())
        .then(data => {
            // 添加空值检查，避免元素不存在时报错
            const alwaysPassEl = document.getElementById('always-pass-scripts');
            if (alwaysPassEl) alwaysPassEl.textContent = data.always_pass || 0;
            
            const alwaysFailEl = document.getElementById('always-fail-scripts');
            if (alwaysFailEl) alwaysFailEl.textContent = data.always_fail || 0;
            
            const highFailRateEl = document.getElementById('high-fail-rate-scripts');
            if (highFailRateEl) highFailRateEl.textContent = data.high_fail_rate || 0;
            
            const avgPassRateEl = document.getElementById('avg-pass-rate');
            if (avgPassRateEl) avgPassRateEl.textContent = (data.avg_pass_rate || 0).toFixed(1) + '%';
            
            // 显示最近三次都失败的脚本数
            const tripleFailEl = document.getElementById('triple-fail-scripts');
            if (tripleFailEl) {
                tripleFailEl.textContent = data.triple_fail || 0;
            }
        })
        .catch(error => console.error('加载执行质量统计失败:', error));
}

// 加载稳定性统计
function loadStabilityStats() {
    fetch(`/api/dashboard/stability-stats?version=${currentVersion}`)
        .then(response => response.json())
        .then(data => {
            // 添加空值检查，避免元素不存在时报错
            const stableEl = document.getElementById('stable-scripts');
            if (stableEl) stableEl.textContent = data.stable || 0;
            
            const frequentFailEl = document.getElementById('frequent-fail-scripts');
            if (frequentFailEl) frequentFailEl.textContent = data.frequent_fail || 0;
            
            const aiCoverageEl = document.getElementById('ai-coverage-rate');
            if (aiCoverageEl) aiCoverageEl.textContent = (data.ai_coverage_rate || 0).toFixed(1) + '%';
            
            const unassignedEl = document.getElementById('unassigned-scripts');
            if (unassignedEl) unassignedEl.textContent = data.unassigned || 0;
        })
        .catch(error => console.error('加载稳定性统计失败:', error));
}

// 加载执行效率统计
function loadExecutionEfficiency() {
    fetch(`/api/dashboard/execution-efficiency?version=${currentVersion}`)
        .then(response => response.json())
        .then(data => {
            // 添加空值检查，避免元素不存在时报错
            const avgTimeEl = document.getElementById('avg-execution-time');
            if (avgTimeEl) avgTimeEl.textContent = (data.avg_time || 0).toFixed(1) + 's';
            
            const fastestEl = document.getElementById('fastest-script-time');
            if (fastestEl) fastestEl.textContent = (data.fastest_time || 0).toFixed(1) + 's';
            
            const slowestEl = document.getElementById('slowest-script-time');
            if (slowestEl) slowestEl.textContent = (data.slowest_time || 0).toFixed(1) + 's';
            
            const totalEl = document.getElementById('total-executions');
            if (totalEl) totalEl.textContent = data.total_executions || 0;
        })
        .catch(error => console.error('加载执行效率统计失败:', error));
}

// 加载小组统计
function loadTeamStats() {
    fetch(`/api/dashboard/team-stats?version=${currentVersion}`)
        .then(response => response.json())
        .then(data => {
            const container = document.getElementById('team-stats-container');
            
            if (data.length === 0) {
                container.innerHTML = '<p style="color: #999; text-align: center; padding: 20px;">暂无小组数据</p>';
                return;
            }
            
            container.innerHTML = `
                <table class="team-stats-table">
                    <thead>
                        <tr>
                            <th>小组名称</th>
                            <th>总数</th>
                            <th>OK</th>
                            <th>NG</th>
                            <th>ERROR</th>
                            <th>BUG导致NG</th>
                            <th>NOT TEST</th>
                            <th>NOT SUPPORT</th>
                            <th>从未执行</th>
                            <th>通过率</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${data.map(team => {
                            // 通过率 = (OK + BUG导致NG) / 总数（BUG导致NG按通过计算）
                            const bugNg = team.bug_ng_count || 0;
                            const passRate = team.total > 0 ? (((team.ok + bugNg) / team.total) * 100).toFixed(1) : 0;
                            
                            return `
                                <tr onclick="viewScriptsByTeam('${team.team_name || 'N/A'}')">
                                    <td><strong>${team.team_name || '未分组'}</strong></td>
                                    <td>${team.total}</td>
                                    <td style="color: #28a745;">${team.ok}</td>
                                    <td style="color: #dc3545;">${team.ng}</td>
                                    <td style="color: #c82333;">${team.error}</td>
                                    <td style="color: #ff6b6b; cursor: pointer;" onclick="event.stopPropagation(); viewBugNGScriptsByTeam('${team.team_name || ''}')">${bugNg}</td>
                                    <td style="color: #17a2b8;">${team.not_test}</td>
                                    <td style="color: #6c757d;">${team.not_support}</td>
                                    <td style="color: #adb5bd;">${team.never_run}</td>
                                    <td style="font-weight: bold; color: ${passRate >= 80 ? '#28a745' : passRate >= 50 ? '#ffc107' : '#dc3545'};">${passRate}%</td>
                                </tr>
                            `;
                        }).join('')}
                    </tbody>
                </table>
            `;
        })
        .catch(error => console.error('加载小组统计失败:', error));
}

// 加载失败原因分类统计
function loadCategoryStats() {
    fetch(`/api/dashboard/category-stats?version=${currentVersion}`)
        .then(response => response.json())
        .then(data => {
            const container = document.getElementById('category-stats-container');
            
            // 元素不存在时直接返回
            if (!container) {
                console.log('category-stats-container 元素不存在，跳过分类统计渲染');
                return;
            }
            
            if (data.length === 0) {
                container.innerHTML = '<p style="color: #999; text-align: center; padding: 20px;">暂无失败分类数据</p>';
                return;
            }
            
            const categoryNames = {
                'assertion_error': '断言失败',
                'timeout': '超时',
                'connection_error': '连接错误',
                'environment_error': '环境问题',
                'data_error': '数据问题',
                'script_error': '脚本错误',
                'unknown': '未知错误'
            };
            
            container.innerHTML = `
                <div class="category-stats-grid">
                    ${data.map(cat => `
                        <div class="category-stat-item" onclick="viewScriptsByCategory('${cat.category}')">
                            <div class="category-stat-name">${categoryNames[cat.category] || cat.category}</div>
                            <div class="category-stat-count">${cat.count}</div>
                        </div>
                    `).join('')}
                </div>
            `;
        })
        .catch(error => console.error('加载分类统计失败:', error));
}

// 加载趋势数据
function loadTrendData() {
    fetch(`/api/dashboard/trend-data?version=${currentVersion}&days=7`)
        .then(response => response.json())
        .then(data => {
            const container = document.getElementById('trend-chart-container');

            if (!data || data.length === 0) {
                container.innerHTML = '<p style="color:#999;text-align:center;padding:40px;">暂无趋势数据</p>';
                return;
            }

            // 按日期排序（升序）
            data.sort((a, b) => new Date(a.date) - new Date(b.date));

            const totalOK      = data.reduce((s, d) => s + d.ok_scripts, 0);
            const totalNG      = data.reduce((s, d) => s + d.ng_scripts, 0);
            const totalError   = data.reduce((s, d) => s + d.error_scripts, 0);
            const totalNotTest = data.reduce((s, d) => s + d.not_test_scripts, 0);
            const totalNever   = data.reduce((s, d) => s + d.never_executed_scripts || 0, 0);
            const totalAll     = data.reduce((s, d) => s + d.total_scripts, 0);

            // 计算平均OK率
            const avgOKRate = totalAll > 0 ? ((totalOK / totalAll) * 100).toFixed(1) : '0.0';
            
            // ========= SVG 参数 =========
            const W = 800, H = 280;
            const pL = 60, pR = 55, pT = 20, pB = 55;  // 右边留给%刻度
            const cW = W - pL - pR, cH = H - pT - pB;
            const n = data.length;
            const gap = cW / n;
            const bW  = Math.min(50, gap * 0.6);
            
            // 左轴（脚本数）
            const maxVal = Math.max(...data.map(d => d.total_scripts), 1);
            const yStep  = Math.ceil(maxVal / 5 / 100) * 100 || 100;  // 改为100步进
            const yMax   = yStep * 5;
            const toY  = v => pT + cH - (v / yMax * cH);
            const toX  = i => pL + gap * i + gap / 2;
            
            // ========= 堆叠柱 =========
            let bars = '', okLine = '', okDots = '', prevX = null, prevY = null;

            data.forEach((d, i) => {
                const x  = toX(i);
                const bx = x - bW / 2;

                // 堆叠：从未执行 + NOT SUPPORT + NOT TEST + ERROR + NG + OK
                const segs = [
                    { v: d.never_executed_scripts || 0, c: '#9e9e9e', label: '从未执行' },
                    { v: d.not_support_scripts || 0,    c: '#7e57c2', label: 'NOT SUPPORT' },
                    { v: d.not_test_scripts,             c: '#b0bec5', label: 'NOT TEST' },
                    { v: d.error_scripts,                c: '#ffa726', label: 'ERROR' },
                    { v: d.ng_scripts,                   c: '#ef5350', label: 'NG' },
                    { v: d.ok_scripts,                   c: '#66bb6a', label: 'OK' },
                ];

                let yBase = pT + cH;
                segs.forEach(({ v, c }) => {
                    if (v <= 0) return;
                    const h = v / yMax * cH;
                    bars += `<rect x="${bx.toFixed(1)}" y="${(yBase - h).toFixed(1)}" width="${bW}" height="${h.toFixed(1)}" fill="${c}" rx="2"/>`;
                    yBase -= h;
                });

                // 柱顶数字（总脚本数）
                if (d.total_scripts > 0) {
                    const topY = toY(d.total_scripts);
                    bars += `<text x="${x.toFixed(1)}" y="${(topY - 4).toFixed(1)}" text-anchor="middle" font-size="11" fill="#444" font-weight="bold">${d.total_scripts}</text>`;
                }

                // OK率折线（显示OK率趋势，按右轴刻度）
                const okRate = d.total_scripts > 0 ? (d.ok_scripts / d.total_scripts * 100) : 0;
                const okY = pT + cH - (okRate / 100 * cH);  // 按右轴（百分比）计算Y坐标
                if (prevX !== null) {
                    okLine += `<line x1="${prevX.toFixed(1)}" y1="${prevY.toFixed(1)}" x2="${x.toFixed(1)}" y2="${okY.toFixed(1)}" stroke="#1976d2" stroke-width="2.5"/>`;
                }
                okDots += `<circle cx="${x.toFixed(1)}" cy="${okY.toFixed(1)}" r="5" fill="#fff" stroke="#1976d2" stroke-width="2.5"/>`;
                // OK率数字：显示在折线点正上方
                okDots += `<text x="${x.toFixed(1)}" y="${(okY - 10).toFixed(1)}" text-anchor="middle" font-size="11" fill="#1565c0" font-weight="bold">${okRate.toFixed(1)}%</text>`;
                prevX = x; prevY = okY;
            });

            // ========= 左轴刻度 =========
            let yAxis = '';
            for (let t = 0; t <= 5; t++) {
                const v = yStep * t, y = toY(v);
                yAxis += `<line x1="${pL}" y1="${y.toFixed(1)}" x2="${W - pR}" y2="${y.toFixed(1)}" stroke="${t === 0 ? '#ccc' : '#f0f0f0'}" stroke-width="1"/>`;
                yAxis += `<text x="${(pL - 6).toFixed(1)}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-size="11" fill="#999">${v}</text>`;
            }

            // ========= 右轴刻度（通过率） =========
            let rAxis = '';
            [0, 25, 50, 75, 100].forEach(pct => {
                const y = pT + cH - (pct / 100 * cH);
                rAxis += `<text x="${(W - pR + 6).toFixed(1)}" y="${(y + 4).toFixed(1)}" text-anchor="start" font-size="11" fill="#1976d2">${pct}%</text>`;
            });
            rAxis += `<line x1="${W - pR}" y1="${pT}" x2="${W - pR}" y2="${pT + cH}" stroke="#1976d2" stroke-width="1" stroke-dasharray="3,3"/>`;

            // ========= X 轴标签 =========
            let xLabels = '';
            data.forEach((d, i) => {
                xLabels += `<text x="${toX(i).toFixed(1)}" y="${(H - pB + 18).toFixed(1)}" text-anchor="middle" font-size="12" fill="#555">${d.date}</text>`;
            });

            // ========= 轴线 =========
            const axes = `
                <line x1="${pL}" y1="${pT + cH}" x2="${W - pR}" y2="${pT + cH}" stroke="#ccc" stroke-width="1.5"/>
                <line x1="${pL}" y1="${pT}" x2="${pL}" y2="${pT + cH}" stroke="#ccc" stroke-width="1.5"/>`;

            // ========= 轴标题 =========
            const axisLabels = `
                <text x="${(pL - 40).toFixed(1)}" y="${(pT + cH / 2).toFixed(1)}" text-anchor="middle" font-size="11" fill="#999" transform="rotate(-90,${pL - 40},${pT + cH / 2})">脚本数</text>
                <text x="${(W - pR + 40).toFixed(1)}" y="${(pT + cH / 2).toFixed(1)}" text-anchor="middle" font-size="11" fill="#1976d2" transform="rotate(90,${W - pR + 40},${pT + cH / 2})">OK率</text>`;

            const svg = `<svg width="100%" viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg" style="display:block;max-width:100%;">
                ${yAxis}${axes}${bars}${okLine}${okDots}${rAxis}${xLabels}${axisLabels}
            </svg>`;

            // ========= 图例（图表下方） =========
            const legendHtml = `
                <div style="display:flex;gap:18px;justify-content:center;margin-top:6px;flex-wrap:wrap;font-size:13px;">
                    <span><span style="display:inline-block;width:12px;height:12px;background:#66bb6a;border-radius:2px;vertical-align:middle;margin-right:4px;"></span>OK</span>
                    <span><span style="display:inline-block;width:12px;height:12px;background:#ef5350;border-radius:2px;vertical-align:middle;margin-right:4px;"></span>NG</span>
                    <span><span style="display:inline-block;width:12px;height:12px;background:#ffa726;border-radius:2px;vertical-align:middle;margin-right:4px;"></span>ERROR</span>
                    <span><span style="display:inline-block;width:12px;height:12px;background:#b0bec5;border-radius:2px;vertical-align:middle;margin-right:4px;"></span>NOT TEST</span>
                    <span><svg width="24" height="12" style="vertical-align:middle;margin-right:4px;"><line x1="0" y1="6" x2="24" y2="6" stroke="#1976d2" stroke-width="2.5"/><circle cx="12" cy="6" r="4" fill="#fff" stroke="#1976d2" stroke-width="2"/></svg>OK率</span>
                </div>`;

            // ========= 汇总卡片 =========
            const totalNGScripts = data.reduce((s, d) => s + d.ng_scripts, 0);
            const totalErrorScripts = data.reduce((s, d) => s + d.error_scripts, 0);
            const summaryHtml = `
                <div style="display:flex;gap:12px;margin-bottom:16px;flex-wrap:wrap;">
                    <div style="flex:1;min-width:110px;text-align:center;padding:10px;background:#f0fdf4;border-radius:8px;border-top:3px solid #66bb6a;">
                        <div style="font-size:1.5em;font-weight:bold;color:#388e3c;">${totalOK.toLocaleString()}</div>
                        <div style="font-size:0.82em;color:#666;margin-top:3px;">OK脚本数</div>
                    </div>
                    <div style="flex:1;min-width:110px;text-align:center;padding:10px;background:#fff5f5;border-radius:8px;border-top:3px solid #ef5350;">
                        <div style="font-size:1.5em;font-weight:bold;color:#c62828;">${totalNGScripts.toLocaleString()}</div>
                        <div style="font-size:0.82em;color:#666;margin-top:3px;">NG脚本数</div>
                    </div>
                    <div style="flex:1;min-width:110px;text-align:center;padding:10px;background:#fff8f0;border-radius:8px;border-top:3px solid #ffa726;">
                        <div style="font-size:1.5em;font-weight:bold;color:#e65100;">${totalErrorScripts.toLocaleString()}</div>
                        <div style="font-size:0.82em;color:#666;margin-top:3px;">ERROR脚本数</div>
                    </div>
                    <div style="flex:1;min-width:110px;text-align:center;padding:10px;background:#e3f2fd;border-radius:8px;border-top:3px solid #1976d2;">
                        <div style="font-size:1.5em;font-weight:bold;color:#1565c0;">${avgOKRate}%</div>
                        <div style="font-size:0.82em;color:#666;margin-top:3px;">7天平均OK率</div>
                    </div>
                    <div style="flex:1;min-width:110px;text-align:center;padding:10px;background:#f5f5f5;border-radius:8px;border-top:3px solid #9e9e9e;">
                        <div style="font-size:1.5em;font-weight:bold;color:#424242;">${totalAll.toLocaleString()}</div>
                        <div style="font-size:0.82em;color:#666;margin-top:3px;">总执行脚本数</div>
                    </div>
                </div>`;

            container.innerHTML = summaryHtml + `<div style="overflow-x:auto;">${svg}${legendHtml}</div>`;
        })
        .catch(error => console.error('加载趋势数据失败:', error));
}

// 查看指定状态的脚本
function viewScriptsByStatus(status) {
    window.location.href = `/scripts?version=${currentVersion}&status=${status}`;
}

// 查看指定执行质量的脚本
function viewScriptsByExecution(type) {
    window.location.href = `/scripts?version=${currentVersion}&execution_type=${type}`;
}

// 查看指定小组的脚本
function viewScriptsByTeam(teamName) {
    window.location.href = `/scripts?version=${currentVersion}&team=${encodeURIComponent(teamName)}`;
}

// 查看指定分类的脚本
function viewScriptsByCategory(category) {
    window.location.href = `/ng-analysis?version=${currentVersion}&category=${category}`;
}

// 查看指定NG分析状态的脚本
function viewScriptsByNGStatus(status) {
    // status: pending, analyzed, fixing, fixed, unassigned, high_priority
    if (status === 'unassigned') {
        window.location.href = `/ng-analysis?version=${currentVersion}&assignment_status=unassigned`;
    } else if (status === 'high_priority') {
        window.location.href = `/ng-analysis?version=${currentVersion}&ng_status=high_priority`;
    } else {
        window.location.href = `/ng-analysis?version=${currentVersion}&ng_status=${status}`;
    }
}

// 查看BUG导致NG的脚本（跳转到独立页面）
function viewBugNGScripts() {
    window.location.href = `/bug-ng-scripts?version=${currentVersion}`;
}

// 查看指定小组的BUG导致NG脚本
function viewBugNGScriptsByTeam(teamName) {
    if (teamName) {
        window.location.href = `/bug-ng-scripts?version=${currentVersion}&team=${encodeURIComponent(teamName)}`;
    } else {
        viewBugNGScripts();
    }
}

// 查看命令行不支持导致的NG脚本
function viewCmdNotSupportScripts() {
    window.location.href = `/ng-analysis?version=${currentVersion}&category_id=10`;
}
