/* ═══════════════════════════════════════════
   瞭望与问数 — 用户侧 JavaScript
   ChatGPT 风格对话 · SSE流式 · @Agent · 任务历史
   ═══════════════════════════════════════════ */

(function() {
    'use strict';

    // ── 状态 ──
    var state = {
        username: document.body.dataset.username || '',
        models: [],
        agents: [],
        currentModelId: null,
        currentModelName: '',
        currentTaskId: null,
        tasks: [],
        conversations: {},   // taskId -> messages[]
        isStreaming: false,
        abortController: null,
        cmdMode: null,       // '/' or '@'
        cmdIndex: 0,
        cmdItems: [],
    };

    // 从 localStorage 恢复
    function loadState() {
        try {
            var saved = localStorage.getItem('chat_tasks');
            if (saved) state.tasks = JSON.parse(saved);
            var conv = localStorage.getItem('chat_conversations');
            if (conv) state.conversations = JSON.parse(conv);
        } catch(e) {}
    }

    function saveState() {
        try {
            localStorage.setItem('chat_tasks', JSON.stringify(state.tasks));
            localStorage.setItem('chat_conversations', JSON.stringify(state.conversations));
        } catch(e) {}
    }

    // ── 工具 ──
    function escHtml(s) {
        if (!s) return '';
        return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
            .replace(/"/g,'&quot;');
    }

    function now() {
        return new Date().toLocaleString('zh-CN', { hour:'2-digit', minute:'2-digit' });
    }

    function nowISO() {
        return new Date().toISOString();
    }

    function genId() {
        return Date.now().toString(36) + Math.random().toString(36).slice(2,6);
    }

    // ── 初始化 ──
    function init() {
        loadState();
        renderTasks();
        loadModels();
        loadAgents();
        bindEvents();
        // 如果有未完成的任务，选中它
        if (state.tasks.length > 0) {
            selectTask(state.tasks[0].id);
        }
    }

    // ── 加载模型列表 ──
    function loadModels() {
        fetch('/admin/api/models?page_size=99')
            .then(function(r) { return r.json(); })
            .then(function(res) {
                if (res.code === 0) {
                    state.models = res.data.rows || [];
                    renderModelSelect();
                }
            })
            .catch(function(e) { console.warn('加载模型失败:', e); });
    }

    function renderModelSelect() {
        var sel = document.getElementById('modelSelect');
        if (!sel) return;
        var html = '';
        var defaultSet = false;
        state.models.forEach(function(m) {
            var selected = '';
            if (m.is_default) { selected = 'selected'; defaultSet = true; }
            html += '<option value="' + m.id + '" ' + selected + '>' + escHtml(m.name) + '</option>';
        });
        if (!defaultSet && state.models.length > 0) {
            // 选第一个
            html = html.replace('<option', '<option selected');
        }
        sel.innerHTML = html || '<option value="">暂无可用模型</option>';
        // 触发 change 以设置 currentModel
        if (sel.options[sel.selectedIndex]) {
            state.currentModelId = sel.value;
            state.currentModelName = sel.options[sel.selectedIndex].text;
        }
    }

    // ── 加载数字员工列表 ──
    function loadAgents() {
        fetch('/admin/api/agents?page_size=99')
            .then(function(r) { return r.json(); })
            .then(function(res) {
                if (res.code === 0) {
                    state.agents = res.data.rows || [];
                }
            })
            .catch(function(e) { console.warn('加载Agent失败:', e); });
    }

    // ── 任务列表 ──
    function renderTasks() {
        var list = document.getElementById('taskList');
        if (!list) return;
        if (state.tasks.length === 0) {
            list.innerHTML = '<div style="text-align:center;padding:40px 16px;color:var(--text-muted);font-size:13px;">暂无对话记录<br>开始一段新对话吧</div>';
            return;
        }
        var html = '';
        state.tasks.forEach(function(t) {
            var active = t.id === state.currentTaskId ? ' active' : '';
            html += '<div class="task-item' + active + '" data-task-id="' + t.id + '" onclick="window._selectTask(\'' + t.id + '\')">';
            html += '<div class="task-title">' + escHtml(t.title || '新对话') + '</div>';
            html += '<div class="task-meta"><span>' + t.time + '</span><span>' + (t.count || 0) + '条消息</span></div>';
            html += '<button class="task-del" onclick="event.stopPropagation();window._delTask(\'' + t.id + '\')">✕</button>';
            html += '</div>';
        });
        list.innerHTML = html;
    }

    window._selectTask = function(id) { selectTask(id); };
    window._delTask = function(id) { deleteTask(id); };

    function selectTask(id) {
        if (state.isStreaming) return;
        state.currentTaskId = id;
        renderTasks();
        renderMessages();
    }

    function newTask() {
        if (state.isStreaming) return;
        var id = genId();
        state.tasks.unshift({
            id: id,
            title: '新对话',
            time: now(),
            count: 0
        });
        state.conversations[id] = [];
        state.currentTaskId = id;
        saveState();
        renderTasks();
        renderMessages();
        document.getElementById('chatScrollContainer').innerHTML =
            '<div class="welcome-screen" id="welcomeScreen">' +
            '<div class="welcome-icon">💬</div>' +
            '<h2>有什么我可以帮助您的？</h2>' +
            '<p>输入消息开始对话，或使用 <b>/</b> 唤出快捷功能，<b>@</b> 唤出数字员工</p>' +
            '<div class="welcome-hints">' +
            '<div class="welcome-hint" onclick="document.getElementById(\'chatInput\').value=\'你好，请介绍一下你自己\';document.getElementById(\'sendBtn\').click()">' +
            '<div class="hint-title">🤖 自我介绍</div><div class="hint-desc">让AI介绍自己</div></div>' +
            '<div class="welcome-hint" onclick="document.getElementById(\'chatInput\').value=\'帮我写一份简单的项目计划\';document.getElementById(\'sendBtn\').click()">' +
            '<div class="hint-title">📋 项目计划</div><div class="hint-desc">AI辅助撰写</div></div>' +
            '<div class="welcome-hint" onclick="document.getElementById(\'chatInput\').value=\'@collector 帮我采集和分析最近的科技新闻\';document.getElementById(\'sendBtn\').click()">' +
            '<div class="hint-title">🔍 数据采集</div><div class="hint-desc">@采集专员 执行任务</div></div>' +
            '</div></div>';
    }

    function deleteTask(id) {
        if (state.isStreaming) return;
        state.tasks = state.tasks.filter(function(t) { return t.id !== id; });
        delete state.conversations[id];
        if (state.currentTaskId === id) {
            state.currentTaskId = state.tasks.length > 0 ? state.tasks[0].id : null;
        }
        saveState();
        renderTasks();
        renderMessages();
    }

    function updateTaskTitle(id, title) {
        state.tasks.forEach(function(t) {
            if (t.id === id) { t.title = title; }
        });
        saveState();
        renderTasks();
    }

    // ── 消息渲染 ──
    function renderMessages() {
        var container = document.getElementById('chatScrollContainer');
        if (!container) return;
        var msgs = state.conversations[state.currentTaskId];
        if (!msgs || msgs.length === 0) {
            container.innerHTML =
                '<div class="welcome-screen" id="welcomeScreen">' +
                '<div class="welcome-icon">💬</div>' +
                '<h2>有什么我可以帮助您的？</h2>' +
                '<p>输入消息开始对话，或使用 <b>/</b> 唤出快捷功能，<b>@</b> 唤出数字员工</p>' +
                '<div class="welcome-hints">' +
                '<div class="welcome-hint" onclick="document.getElementById(\'chatInput\').value=\'你好，请介绍一下你自己\';document.getElementById(\'sendBtn\').click()">' +
                '<div class="hint-title">🤖 自我介绍</div><div class="hint-desc">让AI介绍自己</div></div>' +
                '<div class="welcome-hint" onclick="document.getElementById(\'chatInput\').value=\'帮我写一份简单的项目计划\';document.getElementById(\'sendBtn\').click()">' +
                '<div class="hint-title">📋 项目计划</div><div class="hint-desc">AI辅助撰写</div></div>' +
                '<div class="welcome-hint" onclick="document.getElementById(\'chatInput\').value=\'@collector 帮我采集和分析最近的科技新闻\';document.getElementById(\'sendBtn\').click()">' +
                '<div class="hint-title">🔍 数据采集</div><div class="hint-desc">@采集专员 执行任务</div></div>' +
                '</div></div>';
            return;
        }
        var html = '';
        msgs.forEach(function(m) {
            html += renderBubble(m);
        });
        container.innerHTML = html;
        scrollToBottom();
    }

    function renderBubble(msg) {
        var isUser = msg.role === 'user';
        var avatar = isUser ? '👤' : (msg.agentName ? '🤖' : '🤖');
        var cls = isUser ? 'user' : 'ai';
        var agentTag = '';
        if (msg.agentName) {
            agentTag = '<div class="bubble-agent-tag">🤖 ' + escHtml(msg.agentName) + '</div>';
        }
        var content = escHtml(msg.content || '').replace(/\n/g, '<br>');
        return '<div class="chat-bubble ' + cls + '">' +
            '<div class="bubble-avatar">' + avatar + '</div>' +
            '<div style="max-width:70%;">' +
            agentTag +
            '<div class="bubble-content">' + content + '</div>' +
            '<div class="bubble-time">' + (msg.time || now()) + '</div>' +
            '</div></div>';
    }

    function appendMessage(msg) {
        var taskId = state.currentTaskId;
        if (!taskId) return;
        if (!state.conversations[taskId]) state.conversations[taskId] = [];
        state.conversations[taskId].push(msg);
        // 更新任务计数
        state.tasks.forEach(function(t) {
            if (t.id === taskId) t.count = (t.count || 0) + 1;
        });
        saveState();
        renderTasks();
        var container = document.getElementById('chatScrollContainer');
        if (container) {
            // 移除欢迎页
            var ws = document.getElementById('welcomeScreen');
            if (ws) ws.remove();
            container.innerHTML += renderBubble(msg);
            scrollToBottom();
        }
    }

    function scrollToBottom() {
        setTimeout(function() {
            var el = document.getElementById('chatMessages');
            if (el) el.scrollTop = el.scrollHeight;
        }, 50);
    }

    // ── 发送消息 ──
    function sendMessage(text) {
        if (!text || !text.trim() || state.isStreaming) return;
        text = text.trim();

        // 确保有当前任务
        if (!state.currentTaskId) newTask();
        var taskId = state.currentTaskId;
        // 如果任务无消息，用第一条消息作为标题
        var msgs = state.conversations[taskId] || [];
        var shouldName = msgs.length === 0;

        // 添加用户消息
        appendMessage({ role: 'user', content: text, time: now() });

        // 自动命名对话
        if (shouldName) {
            var name = text.length > 20 ? text.slice(0, 20) + '…' : text;
            updateTaskTitle(taskId, name);
        }

        // 检查是否为 @agent 命令
        var agentMatch = text.match(/^@(\S+)/);
        if (agentMatch) {
            var agentCode = agentMatch[1];
            var actualInput = text.slice(agentMatch[0].length).trim() || '你好';
            sendToAgent(taskId, agentCode, actualInput);
            return;
        }

        // 默认：AI 对话
        sendToAI(taskId, text);
    }

    // ── AI 对话（SSE 流式） ──
    function sendToAI(taskId, text) {
        var engineId = state.currentModelId || (state.models.length > 0 ? state.models[0].id : null);
        if (!engineId) {
            appendMessage({
                role: 'assistant', content: '⚠️ 暂无可用模型，请先在后台管理配置模型引擎。', time: now()
            });
            return;
        }

        state.isStreaming = true;
        var sendBtn = document.getElementById('sendBtn');
        if (sendBtn) sendBtn.disabled = true;

        // 构建历史
        var history = [];
        var conv = state.conversations[taskId] || [];
        for (var i = 0; i < conv.length - 1; i++) {
            var m = conv[i];
            history.push({ role: m.role === 'user' ? 'user' : 'assistant', content: m.content });
        }

        var fullText = '';
        // 添加占位 AI 气泡
        var tempId = 'msg_' + genId();
        var container = document.getElementById('chatScrollContainer');
        var ws = document.getElementById('welcomeScreen');
        if (ws) ws.remove();

        var bubbleHtml = '<div class="chat-bubble ai" id="' + tempId + '">' +
            '<div class="bubble-avatar">🤖</div>' +
            '<div class="bubble-content typing-cursor"></div></div>';
        container.innerHTML += bubbleHtml;
        scrollToBottom();

        state.abortController = new AbortController();

        // SSE 缓冲区 + 逐行解析器
        var sseBuffer = '';

        function processSSEChunk(chunkText) {
            sseBuffer += chunkText;
            // 按 SSE 消息分隔符 `\n\n` 拆分
            var parts = sseBuffer.split('\n\n');
            // 最后一个元素可能是不完整的，留下次处理
            sseBuffer = parts.pop() || '';
            for (var pi = 0; pi < parts.length; pi++) {
                var msg = parts[pi];
                // 查找 data: 行
                var lines = msg.split('\n');
                for (var li = 0; li < lines.length; li++) {
                    var line = lines[li];
                    if (line.startsWith('data: ')) {
                        var data = line.substring(6);
                        if (data === '[DONE]') return;
                        if (data.startsWith('[TOKENS:')) return;
                        if (data.startsWith('[ERROR]')) {
                            fullText += '\n[错误] ' + data.substring(8);
                        } else {
                            fullText += data;
                        }
                    }
                }
            }
            var bubble = el.querySelector('.bubble-content');
            if (bubble) {
                bubble.innerHTML = escHtml(fullText).replace(/\n/g, '<br>');
            }
            scrollToBottom();
        }

        fetch('/admin/api/models/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ engine_id: parseInt(engineId), message: text, history: history }),
            signal: state.abortController.signal
        }).then(function(response) {
            if (!response.ok) {
                fullText = 'HTTP ' + response.status + ': ' + response.statusText;
                var bubble = el.querySelector('.bubble-content');
                if (bubble) bubble.textContent = fullText;
                state.isStreaming = false;
                if (sendBtn) sendBtn.disabled = false;
                return;
            }
            var reader = response.body.getReader();
            var decoder = new TextDecoder();
            var el = document.getElementById(tempId);
            if (!el) return;

            function read() {
                reader.read().then(function(result) {
                    if (result.done) {
                        // 处理缓冲区中残留的数据
                        if (sseBuffer.trim()) processSSEChunk('\n\n');
                        state.isStreaming = false;
                        if (sendBtn) sendBtn.disabled = false;
                        var bubble = el.querySelector('.bubble-content');
                        if (bubble) bubble.classList.remove('typing-cursor');
                        // 保存到对话
                        appendMessage({
                            role: 'assistant', content: fullText, time: now(),
                            modelName: state.currentModelName
                        });
                        // 删除临时气泡
                        el.remove();
                        return;
                    }
                    var chunk = decoder.decode(result.value, { stream: true });
                    processSSEChunk(chunk);
                    read();
                }).catch(function(e) {
                    state.isStreaming = false;
                    if (sendBtn) sendBtn.disabled = false;
                });
            }
            read();
        }).catch(function(e) {
            state.isStreaming = false;
            if (sendBtn) sendBtn.disabled = false;
            if (e.name !== 'AbortError') {
                var el = document.getElementById(tempId);
                if (el) {
                    el.querySelector('.bubble-content').textContent = '请求失败: ' + e.message;
                    el.querySelector('.bubble-content').classList.remove('typing-cursor');
                }
            }
        });
    }

    // ── @Agent 对话 ──
    function sendToAgent(taskId, agentCode, input) {
        state.isStreaming = true;
        var sendBtn = document.getElementById('sendBtn');
        if (sendBtn) sendBtn.disabled = true;

        var tempId = 'msg_' + genId();
        var container = document.getElementById('chatScrollContainer');
        var ws = document.getElementById('welcomeScreen');
        if (ws) ws.remove();

        container.innerHTML += '<div class="chat-bubble ai" id="' + tempId + '">' +
            '<div class="bubble-avatar">🤖</div>' +
            '<div style="max-width:70%;">' +
            '<div class="bubble-agent-tag">🤖 @' + escHtml(agentCode) + '</div>' +
            '<div class="bubble-content typing-cursor">执行中...</div></div></div>';
        scrollToBottom();

        fetch('/admin/api/agents/execute', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ agent_code: agentCode, input: input })
        }).then(function(r) { return r.json(); }).then(function(res) {
            state.isStreaming = false;
            if (sendBtn) sendBtn.disabled = false;
            var el = document.getElementById(tempId);
            if (!el) return;

            var content = '';
            var agentName = '@' + agentCode;
            if (res.code === 0 && res.data) {
                content = res.data.content || '执行完成';
                agentName = res.data.agent_name || agentName;
            } else {
                content = '执行失败: ' + (res.msg || '未知错误');
            }

            el.querySelector('.bubble-content').textContent = content;
            el.querySelector('.bubble-content').classList.remove('typing-cursor');
            if (el.querySelector('.bubble-agent-tag')) {
                el.querySelector('.bubble-agent-tag').textContent = '🤖 ' + agentName;
            }

            // 保存到对话
            appendMessage({
                role: 'assistant', content: content, time: now(),
                agentName: agentName
            });
            el.remove();
        }).catch(function(e) {
            state.isStreaming = false;
            if (sendBtn) sendBtn.disabled = false;
            var el = document.getElementById(tempId);
            if (el) {
                el.querySelector('.bubble-content').textContent = '请求失败: ' + e.message;
                el.querySelector('.bubble-content').classList.remove('typing-cursor');
            }
        });
    }

    // ── 快捷命令菜单 ──
    function showCmdMenu(type) {
        var menu = document.getElementById('cmdMenu');
        if (!menu || !type) return;
        state.cmdMode = type;

        var items = [];
        if (type === '/') {
            items = [
                { icon: '💬', name: '新对话', desc: '开启全新的对话', action: function() { newTask(); } },
                { icon: '📋', name: '项目计划', desc: 'AI辅助撰写项目计划', action: function() { insertText('帮我写一份项目计划'); } },
                { icon: '✍️', name: '文案撰写', desc: 'AI辅助撰写文案', action: function() { insertText('请帮我撰写一篇文案'); } },
                { icon: '📊', name: '数据分析', desc: '分析和总结数据', action: function() { insertText('请分析以下数据'); } },
                { icon: '🌐', name: '网页采集', desc: '抓取并分析网页内容', action: function() { insertText('@collector 请帮我采集和分析'); } },
                { icon: '🧹', name: '清空对话', desc: '清除当前对话记录', action: function() { clearConversation(); } },
            ];
        } else if (type === '@') {
            state.agents.forEach(function(a) {
                items.push({
                    icon: a.agent_type === 'llm' ? '🧠' : '🔌',
                    name: a.name,
                    desc: '@' + a.code + ' — ' + (a.description || '数字员工'),
                    action: function() { insertText('@' + a.code + ' '); }
                });
            });
            if (items.length === 0) {
                items.push({ icon: 'ℹ️', name: '暂无可用员工', desc: '请先在后台管理创建数字员工', action: function() {} });
            }
        }

        state.cmdItems = items;
        state.cmdIndex = 0;
        renderCmdMenu(items, 0);
        menu.classList.add('show');
    }

    function renderCmdMenu(items, activeIdx) {
        var menu = document.getElementById('cmdMenu');
        if (!menu) return;
        var header = state.cmdMode === '/' ? '快捷功能' : '数字员工';
        var html = '<div class="cmd-header">' + header + '</div>';
        items.forEach(function(item, i) {
            var active = i === activeIdx ? ' active' : '';
            html += '<div class="cmd-item' + active + '" data-idx="' + i + '">';
            html += '<span class="cmd-icon">' + item.icon + '</span>';
            html += '<div class="cmd-info"><div class="cmd-name">' + item.name + '</div>';
            html += '<div class="cmd-desc">' + item.desc + '</div></div></div>';
        });
        menu.innerHTML = html;

        // 点击事件
        menu.querySelectorAll('.cmd-item').forEach(function(el) {
            el.addEventListener('click', function() {
                var idx = parseInt(this.dataset.idx);
                state.cmdItems[idx].action();
                hideCmdMenu();
            });
        });
    }

    function hideCmdMenu() {
        var menu = document.getElementById('cmdMenu');
        if (menu) menu.classList.remove('show');
        state.cmdMode = null;
    }

    function insertText(text) {
        var input = document.getElementById('chatInput');
        if (input) {
            input.value = text;
            input.focus();
        }
    }

    function clearConversation() {
        if (!state.currentTaskId) return;
        state.conversations[state.currentTaskId] = [];
        saveState();
        renderMessages();
        hideCmdMenu();
    }

    // ── 绑定事件 ──
    function bindEvents() {
        var input = document.getElementById('chatInput');
        var sendBtn = document.getElementById('sendBtn');
        var newBtn = document.getElementById('newTaskBtn');
        var modelSelect = document.getElementById('modelSelect');

        if (input) {
            input.addEventListener('input', function(e) {
                // 自动调整高度
                this.style.height = 'auto';
                this.style.height = Math.min(this.scrollHeight, 150) + 'px';
            });

            input.addEventListener('keydown', function(e) {
                if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    if (state.cmdMode) {
                        // 选中当前命令
                        if (state.cmdItems[state.cmdIndex]) {
                            state.cmdItems[state.cmdIndex].action();
                            hideCmdMenu();
                        }
                        return;
                    }
                    sendMessage(this.value);
                    this.value = '';
                    this.style.height = 'auto';
                }

                if (e.key === 'Escape') {
                    hideCmdMenu();
                }

                // 命令菜单导航
                if (state.cmdMode) {
                    if (e.key === 'ArrowDown') {
                        e.preventDefault();
                        state.cmdIndex = (state.cmdIndex + 1) % state.cmdItems.length;
                        renderCmdMenu(state.cmdItems, state.cmdIndex);
                    }
                    if (e.key === 'ArrowUp') {
                        e.preventDefault();
                        state.cmdIndex = (state.cmdIndex - 1 + state.cmdItems.length) % state.cmdItems.length;
                        renderCmdMenu(state.cmdItems, state.cmdIndex);
                    }
                }

                // / 和 @ 触发
                if (this.value === '/') {
                    showCmdMenu('/');
                } else if (this.value === '@') {
                    showCmdMenu('@');
                } else if (this.value === '' || this.value.length === 1) {
                    // 当删除到空时隐藏
                    if (state.cmdMode && this.value.indexOf(state.cmdMode) === -1) {
                        hideCmdMenu();
                    }
                }
            });

            input.addEventListener('blur', function() {
                // 延迟隐藏让点击事件能触发
                setTimeout(hideCmdMenu, 200);
            });
        }

        if (sendBtn) {
            sendBtn.addEventListener('click', function() {
                if (state.cmdMode) {
                    if (state.cmdItems[state.cmdIndex]) {
                        state.cmdItems[state.cmdIndex].action();
                        hideCmdMenu();
                    }
                    return;
                }
                if (input) {
                    sendMessage(input.value);
                    input.value = '';
                    input.style.height = 'auto';
                }
            });
        }

        if (newBtn) {
            newBtn.addEventListener('click', function() {
                newTask();
                hideCmdMenu();
            });
        }

        if (modelSelect) {
            modelSelect.addEventListener('change', function() {
                state.currentModelId = this.value;
                state.currentModelName = this.options[this.selectedIndex].text;
            });
        }

        // 侧边栏切换（移动端）
        var toggleBtn = document.getElementById('sidebarToggle');
        if (toggleBtn) {
            toggleBtn.addEventListener('click', function() {
                document.querySelector('.sidebar').classList.toggle('mobile-show');
            });
        }
    }

    // ── 暴露全局 ──
    window.initChat = init;
    window.newTask = newTask;
    window.deleteTask = deleteTask;

    // DOMReady 后初始化
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

})();
