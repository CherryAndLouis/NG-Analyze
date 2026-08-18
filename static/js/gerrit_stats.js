// Gerrit规格补齐统计功能
console.log('Loading Gerrit Stats JS');

let gerritStatsTaskId = null;
let gerritStatsOutputFile = null;

// 显示Gerrit统计对话框
function showGerritStatsDialog() {
    // 设置默认日期
    const today = new Date();
    const startDate = new Date(today.getFullYear(), today.getMonth() - 1, 6); // 上月6号
    
    document.getElementById('gerrit-start-date').value = startDate.toISOString().split('T')[0];
    document.getElementById('gerrit-end-date').value = today.toISOString().split('T')[0];
    document.getElementById('gerrit-commit-keyword').value = '规格补齐';
    
    // 重置状态
    document.getElementById('gerrit-stats-result').style.display = 'none';
    document.getElementById('gerrit-stats-progress').style.display = 'none';
    document.getElementById('gerrit-stats-btn').disabled = false;
    document.getElementById('gerrit-check-btn').style.display = 'none';
    document.getElementById('gerrit-download-btn').style.display = 'none';
    gerritStatsTaskId = null;
    gerritStatsOutputFile = null;
    
    document.getElementById('gerrit-stats-dialog').style.display = 'block';
}

// 关闭Gerrit统计对话框
function closeGerritStatsDialog() {
    document.getElementById('gerrit-stats-dialog').style.display = 'none';
}

// 执行Gerrit统计
function executeGerritStats() {
    const startDate = document.getElementById('gerrit-start-date').value;
    const endDate = document.getElementById('gerrit-end-date').value;
    const commitKeyword = document.getElementById('gerrit-commit-keyword').value;
    
    if (!startDate || !endDate) {
        alert('请选择时间范围');
        return;
    }
    
    if (!commitKeyword) {
        alert('请输入commit关键词');
        return;
    }
    
    // 显示进度
    document.getElementById('gerrit-stats-progress').style.display = 'block';
    document.getElementById('gerrit-progress-text').textContent = '正在启动统计任务...';
    document.getElementById('gerrit-stats-btn').disabled = true;
    
    // 调用API启动任务
    fetch('/api/gerrit-stats/start', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
            start_date: startDate,
            end_date: endDate,
            commit_keyword: commitKeyword
        })
    })
    .then(res => res.json())
    .then(data => {
        if (!data.success) {
            alert('启动失败: ' + data.error);
            document.getElementById('gerrit-stats-btn').disabled = false;
            document.getElementById('gerrit-stats-progress').style.display = 'none';
            return;
        }
        
        gerritStatsTaskId = data.task_id;
        document.getElementById('gerrit-check-btn').style.display = 'inline-block';
        document.getElementById('gerrit-progress-text').textContent = '任务已启动，正在统计...';
        
        // 开始轮询状态
        pollGerritStatsStatus();
    })
    .catch(error => {
        console.error('启动Gerrit统计失败:', error);
        alert('启动失败: ' + error.message);
        document.getElementById('gerrit-stats-btn').disabled = false;
        document.getElementById('gerrit-stats-progress').style.display = 'none';
    });
}

// 轮询Gerrit统计状态
function pollGerritStatsStatus() {
    if (!gerritStatsTaskId) return;
    
    fetch(`/api/gerrit-stats/status/${gerritStatsTaskId}`)
    .then(res => res.json())
    .then(data => {
        if (!data.success) {
            document.getElementById('gerrit-progress-text').textContent = '获取状态失败';
            return;
        }
        
        const task = data.task;
        document.getElementById('gerrit-progress-text').textContent = task.progress || '正在处理...';
        
        if (task.status === 'completed') {
            // 显示结果
            showGerritStatsResult(task.result);
            document.getElementById('gerrit-stats-progress').style.display = 'none';
            document.getElementById('gerrit-stats-btn').disabled = false;
            document.getElementById('gerrit-download-btn').style.display = 'inline-block';
            gerritStatsOutputFile = task.result.output_file;
        } else if (task.status === 'failed') {
            document.getElementById('gerrit-progress-text').textContent = '统计失败: ' + task.error;
            document.getElementById('gerrit-stats-btn').disabled = false;
        } else if (task.status === 'running') {
            // 继续轮询
            setTimeout(pollGerritStatsStatus, 3000);
        }
    })
    .catch(error => {
        console.error('获取状态失败:', error);
        document.getElementById('gerrit-progress-text').textContent = '获取状态失败';
    });
}

// 手动刷新状态
function checkGerritStatsStatus() {
    pollGerritStatsStatus();
}

// 显示Gerrit统计结果
function showGerritStatsResult(result) {
    document.getElementById('gerrit-stats-result').style.display = 'block';
    
    document.getElementById('gerrit-total-scripts').textContent = result.total_scripts;
    document.getElementById('gerrit-merged-count').textContent = result.merged_count;
    document.getElementById('gerrit-abandoned-count').textContent = result.abandoned_count;
    document.getElementById('gerrit-merge-rate').textContent = result.merge_rate + '%';
    
    // 显示提交人统计表格
    const tbody = document.getElementById('gerrit-owner-stats-tbody');
    tbody.innerHTML = ''; // 清空之前的数据
    
    if (result.owner_stats && result.owner_stats.length > 0) {
        result.owner_stats.forEach(item => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td style="padding: 8px; border: 1px solid #ddd;">${item.submitter}</td>
                <td style="padding: 8px; border: 1px solid #ddd; text-align: center;">${item.total_scripts}</td>
                <td style="padding: 8px; border: 1px solid #ddd; text-align: center;">${item.merged_count}</td>
                <td style="padding: 8px; border: 1px solid #ddd; text-align: center;">${item.merge_rate}%</td>
            `;
            tbody.appendChild(tr);
        });
    }
}

// 下载Gerrit统计结果
function downloadGerritStatsResult() {
    if (!gerritStatsOutputFile) {
        alert('没有可下载的文件');
        return;
    }
    
    const downloadUrl = `/api/gerrit-stats/download?file=${encodeURIComponent(gerritStatsOutputFile)}`;
    window.open(downloadUrl, '_blank');
}