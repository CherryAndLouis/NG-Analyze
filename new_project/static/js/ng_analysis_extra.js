// ==================== 执行质量统计加载 ====================

// 加载执行质量统计
function loadExecutionQualityStats() {
    fetch(`/api/dashboard/execution-quality?version=${currentVersion}`)
        .then(response => response.json())
        .then(data => {
            const alwaysPassEl = document.getElementById('always-pass-scripts');
            if (alwaysPassEl) alwaysPassEl.textContent = data.always_pass || 0;
            
            const alwaysFailEl = document.getElementById('always-fail-scripts');
            if (alwaysFailEl) alwaysFailEl.textContent = data.always_fail || 0;
            
            const highFailRateEl = document.getElementById('high-fail-rate-scripts');
            if (highFailRateEl) highFailRateEl.textContent = data.high_fail_rate || 0;
            
            const avgPassRateEl = document.getElementById('avg-pass-rate');
            if (avgPassRateEl) avgPassRateEl.textContent = (data.avg_pass_rate || 0).toFixed(1) + '%';
            
            const tripleFailEl = document.getElementById('triple-fail-scripts');
            if (tripleFailEl) tripleFailEl.textContent = data.triple_fail || 0;
        })
        .catch(error => console.error('加载执行质量统计失败:', error));
}

// 加载稳定性统计
function loadStabilityStats() {
    fetch(`/api/dashboard/stability-stats?version=${currentVersion}`)
        .then(response => response.json())
        .then(data => {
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

// 注意：函数调用在 ng_analysis.js 的初始化部分统一处理