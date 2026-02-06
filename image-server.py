#!/usr/bin/env python3
"""
最简单的局域网图床服务器
功能：上传图片 -> 返回局域网可访问URL -> 查询所有图片
"""
import os
import json
import socket
import uuid
import hashlib
import logging
import time

from datetime import datetime
import httpx
import uvicorn
from flask import Flask, request, jsonify, send_from_directory
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.wsgi import WSGIMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

flask_app = Flask(__name__)

logger = logging.getLogger(__name__)
if not logging.getLogger().handlers:
    logging.basicConfig(level=logging.INFO)

# 获取本机局域网IP
def get_local_ip():
    """获取本机局域网IP地址"""
    try:
        # 创建一个socket连接到一个外部地址，但不发送数据
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0)
        s.connect(('8.8.8.8', 1))  # 连接到Google DNS
        local_ip = s.getsockname()[0]
        s.close()
        return local_ip
    except:
        return '127.0.0.1'

# 配置
UPLOAD_FOLDER = 'uploads'  # 图片存储目录
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp'}
PORT = 5000  # 端口号
LOCAL_IP = get_local_ip()  # 自动获取本机IP
BASE_URL = f"http://{LOCAL_IP}:{PORT}"
SIGN_KEY_PATH = os.path.join(os.path.dirname(__file__), "key.txt")

def load_sign_key() -> str | None:
    if not os.path.exists(SIGN_KEY_PATH):
        return None
    try:
        with open(SIGN_KEY_PATH, "r", encoding="utf-8") as f:
            value = f.read().strip()
            return value if value else None
    except OSError:
        return None

def build_sign(session_id: str) -> str | None:
    key = load_sign_key()
    if not key:
        return None
    raw = f"{session_id}ChatCoach{key}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()

def _sanitize_chat_analysis_payload(data: dict) -> dict:
    safe = dict(data)
    if "sign" in safe and safe["sign"]:
        safe["sign"] = "***"

    content = safe.get("content")
    if isinstance(content, list):
        max_items = 6
        max_chars = 200
        preview_items: list[str] = []
        for item in content[:max_items]:
            if isinstance(item, str) and len(item) > max_chars:
                preview_items.append(item[:max_chars] + "...")
            else:
                preview_items.append(str(item))
        safe["content"] = {
            "count": len(content),
            "preview": preview_items,
        }

    other_properties = safe.get("other_properties")
    if isinstance(other_properties, str) and len(other_properties) > 500:
        safe["other_properties"] = other_properties[:500] + "..."

    return safe

JS_CODE = r"""
            const contentItems = [];
            const personaOptionsData = [
                { id: 1, code: 'GENTLE', name: '温柔', category: 'PERSONALITY' },
                { id: 2, code: 'DELICATE', name: '细腻', category: 'PERSONALITY' },
                { id: 3, code: 'HUMOROUS', name: '幽默', category: 'PERSONALITY' },
                { id: 4, code: 'PURE', name: '纯情', category: 'PERSONALITY' },
                { id: 5, code: 'ROMANTIC', name: '浪漫', category: 'PERSONALITY' },
                { id: 6, code: 'MATURE', name: '成熟', category: 'PERSONALITY' },
                { id: 7, code: 'WISE', name: '睿智', category: 'PERSONALITY' },
                { id: 8, code: 'WITTY', name: '风趣', category: 'PERSONALITY' },
                { id: 9, code: 'CUTE', name: '可爱', category: 'PERSONALITY' },
                { id: 10, code: 'PLAYFUL', name: '俏皮', category: 'PERSONALITY' },
                { id: 11, code: 'COLD', name: '高冷', category: 'PERSONALITY' },
                { id: 12, code: 'SHY', name: '害羞', category: 'PERSONALITY' },
                { id: 13, code: 'INTROVERTED', name: '内向', category: 'PERSONALITY' },
                { id: 14, code: 'BRAVE', name: '勇敢', category: 'PERSONALITY' },
                { id: 15, code: 'OPEN_MINDED', name: '思想开放', category: 'PERSONALITY' },
                { id: 16, code: 'BALANCED', name: '平衡', category: 'PERSONALITY' },
                { id: 17, code: 'TOLERANT', name: '包容', category: 'PERSONALITY' },
                { id: 18, code: 'RESILIENT', name: '坚韧', category: 'PERSONALITY' },
                { id: 19, code: 'HIGH_IQ', name: '高智商', category: 'ABILITY' },
                { id: 20, code: 'HIGH_EQ', name: '高情商', category: 'ABILITY' },
                { id: 21, code: 'INTELLIGENT', name: '聪慧', category: 'ABILITY' },
                { id: 22, code: 'LEARNED', name: '博学', category: 'ABILITY' },
                { id: 23, code: 'TALENTED', name: '才华横溢', category: 'ABILITY' },
                { id: 24, code: 'ELEGANT', name: '优雅', category: 'TEMPERAMENT' },
                { id: 25, code: 'GENTLEMAN', name: '绅士', category: 'TEMPERAMENT' },
                { id: 26, code: 'DOMINEERING', name: '霸气', category: 'TEMPERAMENT' },
                { id: 27, code: 'SUNNY', name: '阳光', category: 'TEMPERAMENT' },
                { id: 28, code: 'REFINED', name: '斯文', category: 'TEMPERAMENT' },
                { id: 29, code: 'ROGUE_HANDSOME', name: '痞帅', category: 'TEMPERAMENT' },
                { id: 30, code: 'DEMONIC', name: '妖孽', category: 'TEMPERAMENT' },
                { id: 31, code: 'ASCETIC', name: '禁欲', category: 'TEMPERAMENT' },
                { id: 32, code: 'SEDUCTIVE', name: '邪魅', category: 'TEMPERAMENT' },
                { id: 33, code: 'DISSOLUTE', name: '风流', category: 'TEMPERAMENT' },
                { id: 34, code: 'SICKLY_CUTE', name: '病娇', category: 'TEMPERAMENT' },
                { id: 35, code: 'UNIQUE', name: '独特', category: 'TEMPERAMENT' },
                { id: 36, code: 'WARM_MAN', name: '暖男', category: 'RELATION' },
                { id: 37, code: 'LOYAL_DOG', name: '忠犬', category: 'RELATION' },
                { id: 38, code: 'OVERBEARING', name: '霸道', category: 'RELATION' },
                { id: 39, code: 'STRONG', name: '强势', category: 'RELATION' },
                { id: 40, code: 'ACTIVE', name: '主动', category: 'RELATION' },
                { id: 41, code: 'CONSIDERATE', name: '体贴', category: 'RELATION' },
                { id: 42, code: 'UNDERSTANDING', name: '善解人意', category: 'RELATION' }
            ];

            function escapeHtml(s) {
                return String(s)
                    .replaceAll('&', '&amp;')
                    .replaceAll('<', '&lt;')
                    .replaceAll('>', '&gt;')
                    .replaceAll('"', '&quot;')
                    .replaceAll("'", '&#39;');
            }

            function showUploadResult(html) {
                const box = document.getElementById('uploadResult');
                if (!box) return;
                box.style.display = 'block';
                box.innerHTML = html;
            }

            function initUploadForm() {
                const form = document.getElementById('uploadForm');
                const fileInput = document.getElementById('uploadFile');
                if (!form || !fileInput) return;

                form.addEventListener('submit', async (e) => {
                    e.preventDefault();
                    if (!fileInput.files || !fileInput.files.length) return;

                    const fd = new FormData();
                    fd.append('file', fileInput.files[0]);

                    showUploadResult('上传中...');

                    let data;
                    try {
                        const resp = await fetch('/upload', { method: 'POST', body: fd });
                        data = await resp.json();
                    } catch (err) {
                        showUploadResult('上传失败：' + escapeHtml(String(err)));
                        return;
                    }

                    if (data && data.success) {
                        const url = data.url || '';
                        const original = data.original_filename || '';
                        showUploadResult(
                            (original ? ('原始文件名：' + escapeHtml(original) + '<br>') : '') +
                            '上传成功：<a href="' + escapeHtml(url) + '" target="_blank" rel="noopener noreferrer">' + escapeHtml(url) + '</a>'
                        );
                        fileInput.value = '';
                        await loadImages();
                    } else {
                        showUploadResult('上传失败：' + escapeHtml(JSON.stringify(data)));
                    }
                });
            }

            async function loadImages() {
                const grid = document.getElementById('imageGrid');
                const output = document.getElementById('selectedOutput');
                grid.innerHTML = '加载中...';

                let data;
                try {
                    const resp = await fetch('/list');
                    data = await resp.json();
                } catch (e) {
                    grid.innerHTML = '加载失败：' + String(e);
                    return;
                }

                const images = (data && data.images) ? data.images : [];
                if (!images.length) {
                    grid.innerHTML = '暂无图片，请先上传。';
                    return;
                }

                grid.innerHTML = '';
                for (const img of images) {
                    const item = document.createElement('div');
                    item.className = 'image-item';

                    const checkbox = document.createElement('input');
                    checkbox.type = 'checkbox';
                    checkbox.className = 'img-check';
                    checkbox.dataset.url = img.url;
                    checkbox.checked = hasUrlInContent(img.url);
                    checkbox.addEventListener('change', () => {
                        handleUrlToggle(checkbox.dataset.url, checkbox.checked);
                        updateSelectedOutput();
                    });

                    const preview = document.createElement('img');
                    preview.src = img.local_url || ('/images/' + img.filename);
                    preview.alt = img.filename;
                    preview.loading = 'lazy';

                    const meta = document.createElement('div');
                    meta.className = 'image-meta';

                    const filename = document.createElement('div');
                    filename.className = 'filename';
                    const displayName = img.original_filename || img.filename;
                    filename.textContent = displayName;

                    let stored = null;
                    if (img.original_filename && img.filename && img.original_filename !== img.filename) {
                        stored = document.createElement('div');
                        stored.className = 'stored';
                        stored.textContent = img.filename;
                    }

                    const link = document.createElement('a');
                    link.className = 'url';
                    link.href = img.url;
                    link.target = '_blank';
                    link.rel = 'noopener noreferrer';
                    link.textContent = img.url;

                    meta.appendChild(filename);
                    if (stored) meta.appendChild(stored);
                    meta.appendChild(link);

                    item.appendChild(checkbox);
                    item.appendChild(preview);
                    item.appendChild(meta);
                    grid.appendChild(item);
                }

                updateSelectedOutput();
            }

            function hasUrlInContent(url) {
                return contentItems.some((it) => it.kind === 'url' && it.value === url);
            }

            function handleUrlToggle(url, checked) {
                if (!url) return;
                for (let i = contentItems.length - 1; i >= 0; i--) {
                    const it = contentItems[i];
                    if (it.kind === 'url' && it.value === url) contentItems.splice(i, 1);
                }
                if (checked) {
                    contentItems.push({ kind: 'url', value: url });
                }
            }

            function getContentValues() {
                return contentItems.map((it) => it.value);
            }

            function insertTextToContent() {
                const input = document.getElementById('insertTextInput');
                if (!input) return;
                const text = (input.value || '').trim();
                if (!text) return;
                contentItems.push({ kind: 'text', value: text });
                input.value = '';
                updateSelectedOutput();
            }

            function updatePersonaCount() {
                const countBox = document.getElementById('personaCount');
                const selected = getSelectedPersonaCodes();
                if (countBox) countBox.textContent = `已选 ${selected.length}/3`;
                const checks = document.querySelectorAll('#personaOptions input[type="checkbox"]');
                const disable = selected.length >= 3;
                for (const c of checks) {
                    if (!c.checked) c.disabled = disable;
                }
            }

            function getSelectedPersonaCodes() {
                const checks = document.querySelectorAll('#personaOptions input[type="checkbox"]:checked');
                const codes = [];
                for (const c of checks) {
                    if (c.dataset && c.dataset.code) codes.push(c.dataset.code);
                }
                return codes;
            }

            function initPersonaOptions() {
                const box = document.getElementById('personaOptions');
                if (!box) return;
                box.innerHTML = '';
                for (const item of personaOptionsData) {
                    const label = document.createElement('label');
                    label.className = 'persona-item';

                    const checkbox = document.createElement('input');
                    checkbox.type = 'checkbox';
                    checkbox.dataset.code = item.code;
                    checkbox.addEventListener('change', () => {
                        updatePersonaCount();
                        updateFinalOutput();
                    });

                    const text = document.createElement('span');
                    text.textContent = item.name;

                    label.appendChild(checkbox);
                    label.appendChild(text);
                    box.appendChild(label);
                }
                updatePersonaCount();
            }

            function _getValue(id) {
                const el = document.getElementById(id);
                return el ? el.value : '';
            }

            function _getChecked(id) {
                const el = document.getElementById(id);
                return !!(el && el.checked);
            }

            function genSessionId() {
                const el = document.getElementById('sessionIdInput');
                if (!el) return;
                if (typeof crypto !== 'undefined' && crypto.randomUUID) {
                    el.value = crypto.randomUUID();
                } else {
                    el.value = String(Date.now());
                }
                updateFinalOutput();
            }

            function getOtherPropertiesString() {
                const gender = _getValue('genderInput');
                const ageRaw = _getValue('ageInput');
                const age = ageRaw === '' ? null : Number(ageRaw);
                const persona = getSelectedPersonaCodes();
                const obj = { gender, age, persona };
                return JSON.stringify(obj);
            }

            function getPredictRequest() {
                const content = getContentValues();
                const language = _getValue('languageInput') || 'en';
                const sceneRaw = _getValue('sceneInput') || '1';
                const user_id = _getValue('userIdInput') || '';
                const session_id = _getValue('sessionIdInput') || '';
                const request_id_raw = _getValue('requestIdInput');
                const conf_threshold_raw = _getValue('confThresholdInput');
                const reply = _getChecked('replyInput');
                const scene_analysis = _getChecked('sceneAnalysisInput');

                const scene = Number(sceneRaw);
                const request_id = request_id_raw === '' ? null : request_id_raw;
                const conf_threshold = conf_threshold_raw === '' ? null : Number(conf_threshold_raw);
                const other_properties = getOtherPropertiesString();

                return {
                    content,
                    language,
                    scene,
                    user_id,
                    other_properties,
                    session_id,
                    request_id,
                    conf_threshold,
                    reply,
                    scene_analysis,
                };
            }

            function updateFinalOutput() {
                const otherBox = document.getElementById('otherPropertiesOutput');
                if (otherBox) otherBox.value = getOtherPropertiesString();

                const finalBox = document.getElementById('finalOutput');
                if (!finalBox) return;
                const obj = getPredictRequest();
                finalBox.value = JSON.stringify(obj, null, 2);
            }

            function showPredictResponse(text) {
                const box = document.getElementById('predictResponseOutput');
                if (!box) return;
                box.value = String(text || '');
            }

            function showSuggestedReplies(value) {
                const box = document.getElementById('suggestedRepliesOutput');
                if (!box) return;
                box.innerHTML = '';
                if (!value) return;

                if (Array.isArray(value)) {
                    const pre = document.createElement('pre');
                    pre.style.margin = '0';
                    pre.style.whiteSpace = 'pre-wrap';
                    pre.textContent = value.map((x) => String(x)).join('\\n');
                    box.appendChild(pre);
                    return;
                }

                if (typeof value === 'object') {
                    const overall = value.overall_advice;
                    if (overall !== undefined && overall !== null && String(overall).trim() !== '') {
                        const overallWrap = document.createElement('div');
                        overallWrap.className = 'reply-overall';

                        const title = document.createElement('div');
                        title.className = 'reply-overall-title';
                        title.textContent = 'overall_advice';

                        const text = document.createElement('div');
                        text.className = 'reply-overall-text';
                        text.textContent = String(overall);

                        overallWrap.appendChild(title);
                        overallWrap.appendChild(text);
                        box.appendChild(overallWrap);
                    }

                    const replies = value.replies;
                    if (Array.isArray(replies) && replies.length) {
                        const table = document.createElement('table');
                        table.className = 'reply-table';

                        const thead = document.createElement('thead');
                        const hr = document.createElement('tr');
                        const h1 = document.createElement('th');
                        h1.textContent = '#';
                        const h2 = document.createElement('th');
                        h2.textContent = 'text';
                        const h3 = document.createElement('th');
                        h3.textContent = 'reasoning';
                        hr.appendChild(h1);
                        hr.appendChild(h2);
                        hr.appendChild(h3);
                        thead.appendChild(hr);
                        table.appendChild(thead);

                        const tbody = document.createElement('tbody');
                        for (let i = 0; i < replies.length; i++) {
                            const r = replies[i] || {};
                            const tr = document.createElement('tr');

                            const td1 = document.createElement('td');
                            td1.textContent = String(i + 1);

                            const td2 = document.createElement('td');
                            td2.textContent = r.text === undefined || r.text === null ? '' : String(r.text);

                            const td3 = document.createElement('td');
                            td3.textContent = r.reasoning === undefined || r.reasoning === null ? '' : String(r.reasoning);

                            tr.appendChild(td1);
                            tr.appendChild(td2);
                            tr.appendChild(td3);
                            tbody.appendChild(tr);
                        }
                        table.appendChild(tbody);
                        box.appendChild(table);
                        return;
                    }

                    const pre = document.createElement('pre');
                    pre.style.margin = '0';
                    pre.style.whiteSpace = 'pre-wrap';
                    try {
                        pre.textContent = JSON.stringify(value, null, 2);
                    } catch (e) {
                        pre.textContent = String(value);
                    }
                    box.appendChild(pre);
                    return;
                }

                const pre = document.createElement('pre');
                pre.style.margin = '0';
                pre.style.whiteSpace = 'pre-wrap';
                pre.textContent = String(value);
                box.appendChild(pre);
            }

            async function sendPredictRequest() {
                const payload = getPredictRequest();
                if (!payload.content || !payload.content.length) {
                    showPredictResponse('content 不能为空');
                    return;
                }

                const btn = document.getElementById('sendPredictBtn');
                if (btn) btn.disabled = true;
                showPredictResponse('请求中...');
                showSuggestedReplies('');

                let resp;
                try {
                    resp = await fetch('/api/v1/ChatAnalysis/predict', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(payload),
                    });
                } catch (err) {
                    showPredictResponse('请求失败：' + String(err));
                    if (btn) btn.disabled = false;
                    return;
                }

                let raw = '';
                try {
                    raw = await resp.text();
                } catch (err) {
                    raw = String(err);
                }

                let parsed = null;
                try {
                    parsed = JSON.parse(raw);
                } catch (e) {
                }

                let bodyText = raw;
                if (parsed !== null) {
                    try {
                        bodyText = JSON.stringify(parsed, null, 2);
                    } catch (e) {
                        bodyText = raw;
                    }
                }

                showPredictResponse('HTTP ' + String(resp.status) + '\\n' + bodyText);
                if (parsed && typeof parsed === 'object' && 'suggested_replies' in parsed) {
                    showSuggestedReplies(parsed.suggested_replies);
                } else {
                    showSuggestedReplies('');
                }
                if (btn) btn.disabled = false;
            }

            function updateSelectedOutput() {
                const output = document.getElementById('selectedOutput');
                output.value = getContentValues().join('\\n');
                updateFinalOutput();
            }

            function selectAll(checked) {
                const checks = document.querySelectorAll('.img-check');
                for (const c of checks) {
                    c.checked = checked;
                    handleUrlToggle(c.dataset ? c.dataset.url : '', checked);
                }
                updateSelectedOutput();
            }

            window.addEventListener('load', () => {
                initUploadForm();
                loadImages();
                initPersonaOptions();

                const insertTextInput = document.getElementById('insertTextInput');
                if (insertTextInput) {
                    insertTextInput.addEventListener('keydown', (e) => {
                        if (e.key === 'Enter') {
                            e.preventDefault();
                            insertTextToContent();
                        }
                    });
                }

                const ids = [
                    'languageInput',
                    'sceneInput',
                    'userIdInput',
                    'sessionIdInput',
                    'requestIdInput',
                    'confThresholdInput',
                    'replyInput',
                    'sceneAnalysisInput',
                    'genderInput',
                    'ageInput',
                ];
                for (const id of ids) {
                    const el = document.getElementById(id);
                    if (!el) continue;
                    const ev = el.type === 'checkbox' || el.tagName === 'SELECT' ? 'change' : 'input';
                    el.addEventListener(ev, updateFinalOutput);
                }

                const userIdInput = document.getElementById('userIdInput');
                if (userIdInput && !userIdInput.value) userIdInput.value = 'user123';
                const sessionIdInput = document.getElementById('sessionIdInput');
                if (sessionIdInput && !sessionIdInput.value) genSessionId();

                updateFinalOutput();
            });
"""

# 确保上传目录存在
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

META_FILE = os.path.join(UPLOAD_FOLDER, "_meta.json")

flask_app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
flask_app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB限制

def _load_meta():
    try:
        with open(META_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except Exception:
        return {}

def _save_meta(data: dict):
    tmp = META_FILE + ".tmp"
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, META_FILE)

def allowed_file(filename):
    """检查文件类型"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# CHAT_ANALYSIS_UPSTREAM_URL = "http://190.92.215.197:80/api/v1/ChatAnalysis/predict"
CHAT_ANALYSIS_UPSTREAM_URL = "http://192.168.0.96:8000/api/v1/ChatAnalysis/predict"

class ChatAnalysisPredictRequest(BaseModel):
    model_config = ConfigDict(extra="allow")

    content: list[str]
    language: str
    user_id: str
    other_properties: str | None = ""
    session_id: str
    reply: bool = True
    scene: int = 1
    scene_analysis: bool = False
    sign: str | None = None

fastapi_app = FastAPI()

@fastapi_app.post("/api/v1/ChatAnalysis/predict")
async def chat_analysis_predict(payload: ChatAnalysisPredictRequest, request: Request):
    request_id = uuid.uuid4().hex
    start_time = time.perf_counter()
    try:
        if not payload.sign:
            payload.sign = build_sign(payload.session_id)
        if not payload.sign:
            raise HTTPException(status_code=400, detail="sign key missing: add key.txt")
        # payload.other_properties = json.dumps({"gender":1,"age":19,"persona":["UNIQUE"]})
        data = payload.model_dump()
        client_host = request.client.host if request and request.client else None
        logger.info(
            "ChatAnalysis/predict request_id=%s client=%s payload=%s",
            request_id,
            client_host,
            _sanitize_chat_analysis_payload(data),
        )
        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=5.0)) as client:
            upstream_resp = await client.post(
                CHAT_ANALYSIS_UPSTREAM_URL,
                json=data,
            )
    except (httpx.TimeoutException, httpx.RequestError) as e:
        raise HTTPException(status_code=502, detail=f"Upstream request failed (request_id={request_id}): {str(e)}")

    try:
        data = upstream_resp.json()
    except ValueError as e:
        raise HTTPException(status_code=502, detail=f"Upstream returned non-JSON response (request_id={request_id}): {str(e)}")

    duration_ms = (time.perf_counter() - start_time) * 1000
    logger.info(
        "ChatAnalysis/predict response request_id=%s status=%s duration_ms=%.2f",
        request_id,
        upstream_resp.status_code,
        duration_ms,
    )

    return JSONResponse(status_code=upstream_resp.status_code, content=data)

fastapi_app.mount("", WSGIMiddleware(flask_app))

@flask_app.route('/upload', methods=['POST'])
def upload_file():
    """上传图片接口"""
    if 'file' not in request.files:
        return jsonify({'error': '没有文件'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': '没有选择文件'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': '不支持的文件类型'}), 400
    
    # 生成唯一文件名
    ext = file.filename.rsplit('.', 1)[1].lower()
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    original_filename = os.path.basename(file.filename)
    
    # 保存文件
    filepath = os.path.join(flask_app.config['UPLOAD_FOLDER'], unique_name)
    file.save(filepath)
    
    # 生成访问URL
    image_url = f"{BASE_URL}/images/{unique_name}"

    meta = _load_meta()
    meta[unique_name] = {
        "original_filename": original_filename,
        "uploaded_at": datetime.now().isoformat(timespec="seconds"),
    }
    try:
        _save_meta(meta)
    except Exception:
        pass
    
    return jsonify({
        'success': True,
        'message': '上传成功',
        'filename': unique_name,
        'original_filename': original_filename,
        'url': image_url,
        'local_path': f"/images/{unique_name}",
        'size': os.path.getsize(filepath),
        'time': datetime.now().strftime('%H:%M:%S')
    })

@flask_app.route('/images/<filename>')
def get_image(filename):
    """获取图片 - 局域网内任何设备可访问"""
    return send_from_directory(flask_app.config['UPLOAD_FOLDER'], filename)

@flask_app.route('/list', methods=['GET'])
def list_images():
    """查询所有图片的URL地址"""
    images = []

    meta = _load_meta()
    
    # 遍历上传目录中的所有文件
    for filename in os.listdir(flask_app.config['UPLOAD_FOLDER']):
        filepath = os.path.join(flask_app.config['UPLOAD_FOLDER'], filename)
        
        # 只处理文件，跳过目录
        if os.path.isfile(filepath):
            # 检查文件扩展名
            if '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS:
                # 获取文件信息
                stat = os.stat(filepath)
                file_info = {
                    'filename': filename,
                    'original_filename': (meta.get(filename) or {}).get('original_filename', ''),
                    'url': f"{BASE_URL}/images/{filename}",
                    'local_url': f"/images/{filename}",
                    'size': stat.st_size,
                    'size_kb': round(stat.st_size / 1024, 2),
                    'created': datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d %H:%M:%S'),
                    'modified': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
                }
                images.append(file_info)
    
    return jsonify({
        'success': True,
        'count': len(images),
        'server_ip': LOCAL_IP,
        'base_url': BASE_URL,
        'upload_folder': UPLOAD_FOLDER,
        'images': images
    })

@flask_app.route('/delete/<filename>', methods=['DELETE'])
def delete_image(filename):
    """删除指定图片"""
    filepath = os.path.join(flask_app.config['UPLOAD_FOLDER'], filename)
    
    if not os.path.exists(filepath):
        return jsonify({'error': '文件不存在'}), 404
    
    try:
        os.remove(filepath)
        return jsonify({
            'success': True,
            'message': f'已删除: {filename}'
        })
    except Exception as e:
        return jsonify({'error': f'删除失败: {str(e)}'}), 500

@flask_app.route('/')
def index():
    """首页显示使用说明"""
    return f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>局域网图床服务器</title>
        <meta charset="utf-8">
        <style>
            body {{ font-family: Arial, sans-serif; margin: 40px; line-height: 1.6; }}
            .container {{ max-width: 800px; margin: 0 auto; }}
            h1 {{ color: #333; border-bottom: 2px solid #eee; padding-bottom: 10px; }}
            h2 {{ color: #666; margin-top: 30px; }}
            .info {{ background: #e7f3ff; padding: 15px; border-radius: 5px; margin: 20px 0; }}
            code {{ background: #f5f5f5; padding: 2px 5px; border-radius: 3px; }}
            pre {{ background: #f5f5f5; padding: 15px; border-radius: 5px; overflow: auto; }}
            form {{ margin: 20px 0; }}
            .links a {{ display: inline-block; margin: 10px 15px 10px 0; color: #0066cc; }}
            .upload-result {{ margin: 10px 0; padding: 10px; border: 1px solid #eee; border-radius: 8px; background: #fafafa; }}
            .upload-result a {{ color: #0066cc; text-decoration: none; }}
            .toolbar {{ display: flex; gap: 10px; flex-wrap: wrap; margin: 10px 0; }}
            .toolbar button {{ padding: 8px 12px; border: 1px solid #ddd; background: #fff; border-radius: 6px; cursor: pointer; }}
            .toolbar button:hover {{ background: #f7f7f7; }}
            .image-grid {{ display: grid; grid-template-columns: 1fr; gap: 10px; margin-top: 10px; }}
            .image-item {{ display: grid; grid-template-columns: 24px 80px 1fr; gap: 10px; align-items: center; padding: 10px; border: 1px solid #eee; border-radius: 8px; }}
            .image-item img {{ width: 80px; height: 80px; object-fit: cover; border-radius: 6px; border: 1px solid #eee; }}
            .image-meta {{ overflow: hidden; }}
            .image-meta .filename {{ font-weight: 600; color: #333; }}
            .image-meta .stored {{ color: #777; font-size: 12px; margin-top: 2px; }}
            .image-meta .url {{ display: block; color: #0066cc; text-decoration: none; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
            .selected-output {{ width: 100%; min-height: 80px; padding: 10px; border: 1px solid #eee; border-radius: 8px; font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace; }}
            .profile-form {{ margin-top: 12px; padding: 12px; border: 1px solid #eee; border-radius: 8px; background: #fafafa; }}
            .profile-row {{ display: grid; grid-template-columns: 120px 1fr; gap: 10px; align-items: center; margin: 8px 0; }}
            .profile-row label {{ color: #333; font-weight: 600; }}
            .profile-row input, .profile-row select, .profile-row textarea {{ padding: 8px 10px; border: 1px solid #ddd; border-radius: 6px; width: 100%; box-sizing: border-box; }}
            .profile-row textarea {{ min-height: 90px; resize: vertical; }}
            .profile-inline {{ display: flex; gap: 10px; align-items: center; }}
            .profile-inline input[type="checkbox"] {{ width: auto; }}
            .reply-table {{ width: 100%; border-collapse: collapse; }}
            .reply-table th, .reply-table td {{ border: 1px solid #e5e5e5; padding: 8px; vertical-align: top; }}
            .reply-table th {{ background: #f7f7f7; text-align: left; }}
            .reply-overall {{ margin-bottom: 10px; }}
            .reply-overall-title {{ font-weight: 600; margin-bottom: 6px; }}
            .reply-overall-text {{ white-space: pre-wrap; }}
            .persona-grid {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }}
            .persona-item {{ display: flex; gap: 6px; align-items: center; padding: 6px 8px; border: 1px solid #e5e5e5; border-radius: 6px; background: #fff; }}
            .persona-item span {{ font-size: 13px; color: #333; }}
            .persona-meta {{ font-size: 12px; color: #777; }}
            .persona-header {{ display: flex; gap: 8px; align-items: center; justify-content: space-between; }}
            .persona-count {{ font-size: 12px; color: #555; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>局域网图床服务器</h1>

            <div class="info">
                <strong>服务器信息：</strong><br>
                IP地址: {LOCAL_IP}<br>
                端口: {PORT}<br>
                上传目录: {UPLOAD_FOLDER}<br>
                支持格式: {', '.join(ALLOWED_EXTENSIONS)}
            </div>
             
              <h2>📤 上传图片</h2>
             <form id="uploadForm" action="/upload" method="post" enctype="multipart/form-data">
                 <input id="uploadFile" type="file" name="file" accept="image/*" required>
                 <input type="submit" value="上传图片">
             </form>
             <div id="uploadResult" class="upload-result" style="display:none;"></div>

             <h2>🖼️ 已上传图片（可勾选）</h2>
             <div class="toolbar">
                 <button type="button" onclick="loadImages()">刷新列表</button>
                 <button type="button" onclick="selectAll(true)">全选</button>
                 <button type="button" onclick="selectAll(false)">全不选</button>
             </div>
             <div id="imageGrid" class="image-grid"></div>
             <div class="profile-form" style="margin-top: 10px;">
                 <div class="profile-row">
                     <label for="insertTextInput">插入文字</label>
                     <div class="profile-inline">
                         <input id="insertTextInput" type="text" placeholder="输入要插入到 content 的文字" />
                         <button type="button" onclick="insertTextToContent()">插入文字</button>
                     </div>
                 </div>
             </div>
             <textarea id="selectedOutput" class="selected-output" readonly placeholder="选中图片的URL会显示在这里（也可点击复制）"></textarea>

             <div class="profile-form">
                 <div class="profile-row">
                     <label for="languageInput">language</label>
                     <select id="languageInput">
                         <option value="en">en</option>
                         <option value="zh">zh</option>
                     </select>
                 </div>
                 <div class="profile-row">
                     <label for="sceneInput">scene</label>
                     <select id="sceneInput">
                         <option value="1">1</option>
                         <option value="2">2</option>
                         <option value="3">3</option>
                     </select>
                 </div>
                 <div class="profile-row">
                     <label for="userIdInput">user_id</label>
                     <input id="userIdInput" type="text" placeholder="例如：user123" />
                 </div>
                 <div class="profile-row">
                     <label for="sessionIdInput">session_id</label>
                     <div class="profile-inline">
                         <input id="sessionIdInput" type="text" placeholder="例如：123" />
                         <button type="button" onclick="genSessionId()">生成</button>
                     </div>
                 </div>
                 <div class="profile-row">
                     <label for="requestIdInput">request_id</label>
                     <input id="requestIdInput" type="text" placeholder="可选" />
                 </div>
                 <div class="profile-row">
                     <label for="confThresholdInput">conf_threshold</label>
                     <input id="confThresholdInput" type="number" min="0" max="1" step="0.01" placeholder="可选：0.0 - 1.0" />
                 </div>
                 <div class="profile-row">
                     <label>开关</label>
                     <div class="profile-inline">
                         <label><input id="replyInput" type="checkbox" /> reply</label>
                         <label><input id="sceneAnalysisInput" type="checkbox" /> scene_analysis</label>
                     </div>
                 </div>

                 <div class="profile-row">
                     <label for="genderInput">性别</label>
                     <select id="genderInput">
                         <option value="">未填写</option>
                         <option value="male">男</option>
                         <option value="female">女</option>
                         <option value="other">其他</option>
                     </select>
                 </div>
                 <div class="profile-row">
                     <label for="ageInput">年龄</label>
                     <input id="ageInput" type="number" min="0" max="120" step="1" placeholder="例如：28" />
                 </div>
                 <div class="profile-row">
                    <label>人设信息</label>
                    <div>
                        <div class="persona-header">
                            <div class="persona-meta">最多选择 3 个</div>
                            <div id="personaCount" class="persona-count">已选 0/3</div>
                        </div>
                        <div id="personaOptions" class="persona-grid"></div>
                    </div>
                </div>

                 <div class="profile-row">
                     <label for="otherPropertiesOutput">other_properties</label>
                     <textarea id="otherPropertiesOutput" class="selected-output" readonly placeholder="会自动生成 JSON 字符串"></textarea>
                 </div>
                 <div class="profile-row">
                     <label for="finalOutput">输出(JSON)</label>
                     <textarea id="finalOutput" class="selected-output" readonly placeholder="这里会生成 PredictRequest 完整请求 JSON"></textarea>
                 </div>
                 <div class="profile-row">
                     <label>发送请求</label>
                     <div class="profile-inline">
                         <button id="sendPredictBtn" type="button" onclick="sendPredictRequest()">发送请求</button>
                     </div>
                 </div>
                 <div class="profile-row">
                     <label for="predictResponseOutput">返回内容</label>
                     <textarea id="predictResponseOutput" class="selected-output" readonly placeholder="这里显示服务端返回内容"></textarea>
                 </div>
                 <div class="profile-row">
                     <label>建议回复</label>
                     <div id="suggestedRepliesOutput" class="selected-output" style="white-space: normal; overflow: auto;"></div>
                 </div>
             </div>

             <h2>🔗 快速链接</h2>
             <div class="links">
                 <a href="/list" target="_blank">查看所有图片</a> |
                 <a href="{BASE_URL}/list" target="_blank">查看所有图片(带IP)</a>
             </div>

            
            <h2>📋 API接口</h2>
            
            <h3>1. 上传图片</h3>
            <pre>
方法: POST
地址: {BASE_URL}/upload
参数: file (图片文件)
返回: JSON格式，包含图片URL
            </pre>
            
            <h3>2. 获取所有图片列表</h3>
            <pre>
方法: GET
地址: {BASE_URL}/list
返回: 所有图片的详细信息
            </pre>
            
            <h3>3. 获取单张图片</h3>
            <pre>
方法: GET
地址: {BASE_URL}/images/文件名
示例: {BASE_URL}/images/abc123.jpg
            </pre>
            
            <h3>4. 删除图片</h3>
            <pre>
方法: DELETE
地址: {BASE_URL}/delete/文件名
示例: {BASE_URL}/delete/abc123.jpg
            </pre>
            
            <h2>💻 使用示例</h2>
            
            <h3>Python上传</h3>
            <pre>
import requests
url = "{BASE_URL}/upload"
files = {{"file": open("test.jpg", "rb")}}
response = requests.post(url, files=files)
print(response.json())
            </pre>
            
            <h3>curl上传</h3>
            <pre>
curl -X POST -F "file=@test.jpg" {BASE_URL}/upload
            </pre>
            
            <h3>获取所有图片</h3>
            <pre>
curl {BASE_URL}/list
            </pre>
        </div>

        <script>
{JS_CODE}
        </script>

    </body>
    </html>
    '''

if __name__ == '__main__':
    print("=" * 60)
    print("局域网图床服务器启动成功！")
    print("=" * 60)
    print(f"📱 本机访问: http://localhost:{PORT}")
    print(f"🌐 局域网访问: {BASE_URL}")
    print(f"📁 上传目录: {os.path.abspath(UPLOAD_FOLDER)}")
    print("=" * 60)
    print("📤 上传接口: POST /upload")
    print("📋 列表接口: GET /list")
    print("🖼️ 图片地址: GET /images/文件名")
    print("🗑️ 删除接口: DELETE /delete/文件名")
    print("=" * 60)
    
    # 运行服务器，允许局域网访问
    uvicorn.run(fastapi_app, host='0.0.0.0', port=PORT)