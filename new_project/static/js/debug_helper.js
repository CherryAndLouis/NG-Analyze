/**
 * 脚本调试辅助函数
 * 提供统一的调试功能，包括文件获取、上传和错误处理
 */

/**
 * 调试脚本 - 主函数
 * @param {number} scriptId - 脚本ID
 * @param {number} executionId - 执行ID
 */
async function debugScript(scriptId, executionId) {
    // 弹出输入框让用户输入工作台地址
    const workbenchUrl = prompt('请输入工作台地址\n例如: https://topo-scriptgen--wyq0303--z11187.coder-open.h3c.com');
    
    if (!workbenchUrl) {
        return; // 用户取消
    }
    
    // 验证URL格式
    if (!workbenchUrl.startsWith('http://') && !workbenchUrl.startsWith('https://')) {
        alert('请输入有效的URL地址（需要以http://或https://开头）');
        return;
    }
    
    let loadingMsg = null;
    
    try {
        // 显示加载提示
        loadingMsg = showLoadingMessage('正在准备调试环境...', '步骤1/3: 获取脚本文件');
        
        console.log('=== 开始调试流程 ===');
        console.log('Script ID:', scriptId);
        console.log('Execution ID:', executionId);
        console.log('工作台地址:', workbenchUrl);
        
        // 步骤1: 获取脚本和topo内容
        const debugApiUrl = `/api/scripts/${scriptId}/executions/${executionId}/debug-files`;
        console.log('步骤1: 调用API获取文件:', debugApiUrl);
        
        const response = await fetch(debugApiUrl);
        console.log('步骤1: API响应状态:', response.status);
        
        if (!response.ok) {
            const errorText = await response.text();
            console.error('步骤1: API失败:', errorText);
            throw new Error(`获取文件失败 (${response.status}): ${errorText}`);
        }
        
        const data = await response.json();
        console.log('步骤1: 获取到的数据:', {
            success: data.success,
            script_file: data.script_file,
            script_content_length: data.script_content ? data.script_content.length : 0,
            topo_file: data.topo_file,
            topo_content_length: data.topo_content ? data.topo_content.length : 0
        });
        
        if (!data.success) {
            throw new Error(data.error || '获取脚本文件失败');
        }
        
        // 步骤2: 上传文件到工作台
        updateLoadingMessage(loadingMsg, '正在上传文件到工作台...', '步骤2/3: 上传文件');
        console.log('步骤2: 开始上传文件');
        
        const uploadResults = [];
        
        // 上传topo文件
        if (data.topo_content) {
            const topoPath = data.topo_file || 'default.topox';
            console.log('步骤2a: 上传Topo文件:', topoPath);
            try {
                const result = await uploadFileToWorkbench(workbenchUrl, data.topo_content, topoPath);
                uploadResults.push({file: topoPath, success: true});
                console.log('步骤2a: Topo文件上传成功');
            } catch (error) {
                console.error('步骤2a: Topo文件上传失败:', error);
                uploadResults.push({file: topoPath, success: false, error: error.message});
            }
        }
        
        // 上传脚本文件
        if (data.script_content) {
            const scriptPath = data.script_file || 'test_script.py';
            console.log('步骤2b: 上传脚本文件:', scriptPath);
            try {
                const result = await uploadFileToWorkbench(workbenchUrl, data.script_content, scriptPath);
                uploadResults.push({file: scriptPath, success: true});
                console.log('步骤2b: 脚本文件上传成功');
            } catch (error) {
                console.error('步骤2b: 脚本文件上传失败:', error);
                uploadResults.push({file: scriptPath, success: false, error: error.message});
            }
        }
        
        // 移除加载提示
        hideLoadingMessage(loadingMsg);
        
        // 检查上传结果
        const failedUploads = uploadResults.filter(r => !r.success);
        if (failedUploads.length > 0) {
            const errorMsg = failedUploads.map(r => `${r.file}: ${r.error}`).join('\n');
            throw new Error(`部分文件上传失败:\n${errorMsg}`);
        }
        
        // 步骤3: 打开工作台页面
        console.log('步骤3: 打开工作台页面');
        window.open(workbenchUrl, '_blank');
        
        const successFiles = uploadResults.filter(r => r.success).map(r => r.file).join('\n');
        console.log('=== 调试流程完成 ===');
        alert('文件已成功上传到工作台！\n\n已上传文件:\n' + successFiles);
        
    } catch (error) {
        // 移除加载提示
        if (loadingMsg) {
            hideLoadingMessage(loadingMsg);
        }
        
        console.error('=== 调试流程失败 ===');
        console.error('错误类型:', error.name);
        console.error('错误信息:', error.message);
        console.error('错误堆栈:', error.stack);
        
        // 显示详细错误信息
        showDebugError(error);
    }
}

/**
 * 上传文件到工作台（通过后端代理）
 * @param {string} workbenchUrl - 工作台URL
 * @param {string} content - 文件内容
 * @param {string} path - 文件路径
 */
async function uploadFileToWorkbench(workbenchUrl, content, path) {
    // 使用后端代理接口上传，避免CORS问题
    const proxyUrl = '/api/workbench/upload';
    
    const payload = {
        workbench_url: workbenchUrl,
        files: [{
            content: content,
            path: path,
            encoding: 'utf-8'  // 使用 utf-8 而不是 utf8
        }]
    };
    
    console.log('通过代理上传文件:', {url: proxyUrl, path: path, contentLength: content.length});
    
    try {
        const response = await fetch(proxyUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            },
            body: JSON.stringify(payload)
        });
        
        console.log('代理响应状态:', response.status);
        
        if (!response.ok) {
            const errorText = await response.text();
            console.error('代理失败响应:', errorText);
            throw new Error(`HTTP ${response.status}: ${errorText}`);
        }
        
        const result = await response.json();
        console.log('代理成功响应:', result);
        
        if (!result.success) {
            const errorMsg = result.results && result.results[0] ? result.results[0].error : result.error;
            throw new Error(errorMsg || '上传失败');
        }
        
        return result;
        
    } catch (error) {
        console.error('上传请求异常:', error);
        throw error;
    }
}

/**
 * 显示加载消息
 * @param {string} title - 标题
 * @param {string} subtitle - 副标题
 * @returns {HTMLElement} 加载消息元素
 */
function showLoadingMessage(title, subtitle) {
    const loadingMsg = document.createElement('div');
    loadingMsg.id = 'debug-loading';
    loadingMsg.style.cssText = 'position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%); background: white; padding: 30px; border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.3); z-index: 10000; text-align: center;';
    loadingMsg.innerHTML = `<p style="margin: 0; font-size: 16px;">${title}</p><p style="margin: 10px 0 0 0; color: #666; font-size: 14px;">${subtitle}</p>`;
    document.body.appendChild(loadingMsg);
    return loadingMsg;
}

/**
 * 更新加载消息
 * @param {HTMLElement} loadingMsg - 加载消息元素
 * @param {string} title - 标题
 * @param {string} subtitle - 副标题
 */
function updateLoadingMessage(loadingMsg, title, subtitle) {
    if (loadingMsg) {
        loadingMsg.innerHTML = `<p style="margin: 0; font-size: 16px;">${title}</p><p style="margin: 10px 0 0 0; color: #666; font-size: 14px;">${subtitle}</p>`;
    }
}

/**
 * 隐藏加载消息
 * @param {HTMLElement} loadingMsg - 加载消息元素
 */
function hideLoadingMessage(loadingMsg) {
    if (loadingMsg && loadingMsg.parentNode) {
        loadingMsg.parentNode.removeChild(loadingMsg);
    }
}

/**
 * 显示调试错误信息
 * @param {Error} error - 错误对象
 */
function showDebugError(error) {
    let errorMessage = '调试失败: ' + error.message;
    
    // 如果是CORS错误，提供解决方案
    if (error.message.includes('Failed to fetch') || error.message.includes('CORS') || error.message.includes('无法连接')) {
        errorMessage += '\n\n可能的原因:\n' +
            '1. 工作台地址不正确\n' +
            '2. 工作台不允许跨域访问（CORS限制）\n' +
            '3. 工作台未启动或无法访问\n' +
            '4. 网络连接问题\n\n' +
            '建议解决方案:\n' +
            '- 检查工作台地址是否正确\n' +
            '- 确保工作台已启动并可访问\n' +
            '- 在浏览器中访问工作台的 /docs 页面测试连接\n' +
            '- 检查浏览器控制台的详细错误信息';
    }
    
    alert(errorMessage);
}
