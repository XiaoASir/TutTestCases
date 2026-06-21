# -*- coding: utf-8 -*-
"""
PRD测试用例生成器 - Flask 主入口（SSE进度 + 桌面保存）
PRD测试用例生成器 - Flask 主入口（SSE进度 + 桌面保存）
PRD测试用例生成器 - Flask 主入口（SSE进度 + 桌面保存）
"""

import os
import json
import uuid
import shutil
import logging
import time
from datetime import datetime
from flask import Flask, request, jsonify, render_template, send_file, Response
from flask_cors import CORS

import config
from services.document_parser import DocumentParser
from services.mimo_client import MiMoClient
from services.xmind_generator import XMindGenerator
from services.excel_generator import ExcelGenerator

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['SECRET_KEY'] = config.SECRET_KEY
app.config['MAX_CONTENT_LENGTH'] = config.MAX_CONTENT_LENGTH
CORS(app)

mimo_client = MiMoClient(
    api_key=config.MIMO_API_KEY,
    base_url=config.MIMO_BASE_URL,
    model=config.MIMO_MODEL,
    timeout=config.MIMO_TIMEOUT,
    max_retries=config.MIMO_MAX_RETRIES
)

projects = {}


def get_desktop_path():
    """获取桌面路径（兼容中文Windows）"""
    """获取桌面路径（兼容中文Windows）"""
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders')
        desktop = winreg.QueryValueEx(key, 'Desktop')[0]
        winreg.CloseKey(key)
        if os.path.exists(desktop):
            return desktop
    except Exception:
        pass
    # 备用方案
    for name in ['Desktop', '桌面']:
        path = os.path.join(os.path.expanduser("~"), name)
        if os.path.exists(path):
            return path
    return os.path.join(os.path.expanduser("~"), "Desktop")


def allowed_file(filename):
    if not filename or '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in config.ALLOWED_EXTENSIONS


def safe_filename(filename):
    import re
    import unicodedata
    if '.' in filename:
        name, ext = filename.rsplit('.', 1)
        ext = ext.lower().strip()
    else:
        name, ext = filename, ''
    name = unicodedata.normalize('NFKC', name)
    name = re.sub(r'[/\\:*?"<>|]', '', name)
    name = re.sub(r'\s+', '_', name)
    name = re.sub(r'_+', '_', name).strip('_')
    if not name:
        name = 'document'
    return f"{name}.{ext}" if ext else name


def ensure_directories():
    os.makedirs(config.UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(config.OUTPUT_FOLDER, exist_ok=True)


def sse_event(event_type, data):
    """格式化 SSE 事件"""
    return f"event: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


# ==================== 路由 ====================

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/upload', methods=['POST'])
def upload_file():
    try:
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "没有上传文件"}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({"success": False, "error": "未选择文件"}), 400

        if not allowed_file(file.filename):
            ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else '未知'
            return jsonify({"success": False, "error": f"不支持 '.{ext}'，仅支持: docx/txt/pdf"}), 400

        original_filename = file.filename
        safe_name = safe_filename(original_filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        saved_filename = f"{timestamp}_{safe_name}"
        file_path = os.path.join(config.UPLOAD_FOLDER, saved_filename)
        file.save(file_path)

        parse_result = DocumentParser.parse(file_path)
        project_name = os.path.splitext(original_filename)[0]
        project_id = str(uuid.uuid4())[:8]

        projects[project_id] = {
            'id': project_id,
            'project_name': project_name,
            'original_filename': original_filename,
            'file_size': parse_result['file_size'],
            'file_type': parse_result['file_type'],
            'prd_content': parse_result['content'],
            'status': 'uploaded',
            'test_points': [],
            'test_cases': [],
            'xmind_path': '',
            'excel_path': '',
            'desktop_xmind': '',
            'desktop_excel': '',
            'created_at': datetime.now().isoformat()
        }

        return jsonify({
            "success": True,
            "project_id": project_id,
            "project_name": project_name,
            "file_info": {
                "filename": original_filename,
                "file_type": parse_result['file_type'],
                "file_size": parse_result['file_size'],
                "file_size_str": DocumentParser.get_file_size_str(parse_result['file_size']),
                "content_length": parse_result['content_length']
            },
            "preview": parse_result['preview'],
            "full_content": parse_result['content']
        })

    except Exception as e:
        logger.error(f"上传失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/generate', methods=['POST'])
def generate():
    """SSE 流式生成，实时推送进度"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "error": "请求数据为空"}), 400

        project_id = data.get('project_id')
        if not project_id or project_id not in projects:
            return jsonify({"success": False, "error": "项目不存在，请重新上传"}), 404

        project = projects[project_id]
        prd_content = project['prd_content']
        if not prd_content:
            return jsonify({"success": False, "error": "PRD 内容为空"}), 400

        project['status'] = 'generating'

        def generate_stream():
            try:
                # 步骤1: 解析文档 (5%)
                yield sse_event('progress', {'percent': 5, 'step': 'parsing', 'message': '文档解析完成'})

                # 步骤2: 生成测试点 (10-30%)
                yield sse_event('progress', {'percent': 10, 'step': 'test_points', 'message': '正在生成测试点...'})

                test_points = mimo_client.generate_test_points(prd_content)
                tp_count = len(test_points)
                project['test_points'] = test_points

                yield sse_event('progress', {
                    'percent': 30,
                    'step': 'test_points_done',
                    'message': f'测试点生成完成: {tp_count} 个',
                    'tp_count': tp_count
                })

                # 步骤3: 分批生成测试用例 (30-85%)
                yield sse_event('progress', {
                    'percent': 35,
                    'step': 'test_cases',
                    'message': f'开始生成测试用例（{tp_count}个测试点，分批处理）...'
                })

                test_cases, batch_progress = mimo_client.generate_test_cases_batch(
                    prd_content, test_points, batch_size=15
                )
                tc_count = len(test_cases)
                project['test_cases'] = test_cases

                # 推送每批的进度
                for bp in batch_progress:
                    yield sse_event('progress', bp)

                yield sse_event('progress', {
                    'percent': 85,
                    'step': 'test_cases_done',
                    'message': f'测试用例生成完成: {tc_count} 条',
                    'tc_count': tc_count
                })

                # 步骤4: 生成文件 (85-95%)
                yield sse_event('progress', {'percent': 90, 'step': 'files', 'message': '正在生成文件...'})

                project_name = project.get('project_name', 'PRD测试')
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                output_path = os.path.join(config.OUTPUT_FOLDER, project_id)
                os.makedirs(output_path, exist_ok=True)

                # 生成 XMind
                xmind_path = XMindGenerator.generate(test_points, project_name, output_path)
                project['xmind_path'] = xmind_path

                # 生成 Excel
                excel_path = ExcelGenerator.generate(test_cases, project_name, output_path)
                project['excel_path'] = excel_path

                # 复制到桌面
                desktop = get_desktop_path()
                desktop_xmind = os.path.join(desktop, f"{project_name}_{timestamp}.xmind")
                desktop_excel = os.path.join(desktop, f"{project_name}_{timestamp}.xlsx")

                try:
                    shutil.copy2(xmind_path, desktop_xmind)
                    project['desktop_xmind'] = desktop_xmind
                    logger.info(f"XMind 已保存到桌面: {desktop_xmind}")
                except Exception as e:
                    logger.warning(f"复制 XMind 到桌面失败: {e}")
                    desktop_xmind = ''

                try:
                    shutil.copy2(excel_path, desktop_excel)
                    project['desktop_excel'] = desktop_excel
                    logger.info(f"Excel 已保存到桌面: {desktop_excel}")
                except Exception as e:
                    logger.warning(f"复制 Excel 到桌面失败: {e}")
                    desktop_excel = ''

                # 完成 (100%)
                project['status'] = 'completed'
                modules = list(set(tp.get('module', '') for tp in test_points))

                yield sse_event('progress', {'percent': 100, 'step': 'done', 'message': '生成完成！'})
                yield sse_event('complete', {
                    'success': True,
                    'project_id': project_id,
                    'tp_count': tp_count,
                    'tc_count': tc_count,
                    'modules': modules,
                    'desktop_xmind': desktop_xmind,
                    'desktop_excel': desktop_excel
                })

            except Exception as e:
                logger.error(f"生成失败: {e}")
                project['status'] = 'failed'
                yield sse_event('error', {'success': False, 'error': str(e)})

        return Response(
            generate_stream(),
            mimetype='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'X-Accel-Buffering': 'no',
                'Connection': 'keep-alive'
            }
        )

    except Exception as e:
        logger.error(f"生成失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/generate/details', methods=['POST'])
def get_generate_details():
    """获取生成结果详情"""
    try:
        data = request.get_json()
        project_id = data.get('project_id')
        if not project_id or project_id not in projects:
            return jsonify({"success": False, "error": "项目不存在"}), 404

        project = projects[project_id]
        return jsonify({
            "success": True,
            "test_points": project.get('test_points', []),
            "test_cases": project.get('test_cases', [])
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/download/xmind/<project_id>')
def download_xmind(project_id):
    try:
        if project_id not in projects:
            return jsonify({"success": False, "error": "项目不存在"}), 404

        project = projects[project_id]
        file_path = project.get('xmind_path') or os.path.join(config.OUTPUT_FOLDER, project_id, 'test_points.xmind')

        if not os.path.exists(file_path):
            return jsonify({"success": False, "error": "XMind 文件不存在，请先生成"}), 404

        filename = f"{project.get('project_name', 'test_points')}_测试点.xmind"
        return send_file(file_path, as_attachment=True, download_name=filename, mimetype='application/octet-stream')

    except Exception as e:
        logger.error(f"下载 XMind 失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/download/excel/<project_id>')
def download_excel(project_id):
    try:
        if project_id not in projects:
            return jsonify({"success": False, "error": "项目不存在"}), 404

        project = projects[project_id]
        file_path = project.get('excel_path') or os.path.join(config.OUTPUT_FOLDER, project_id, 'test_cases.xlsx')

        if not os.path.exists(file_path):
            return jsonify({"success": False, "error": "Excel 文件不存在，请先生成"}), 404

        filename = f"{project.get('project_name', 'test_cases')}_测试用例.xlsx"
        return send_file(file_path, as_attachment=True, download_name=filename,
                         mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

    except Exception as e:
        logger.error(f"下载 Excel 失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


if __name__ == '__main__':
    ensure_directories()
    logger.info("=" * 50)
    logger.info("PRD测试用例生成器 启动中...")
    logger.info(f"访问地址: http://localhost:{config.FLASK_PORT}")
    logger.info(f"桌面路径: {get_desktop_path()}")
    logger.info("=" * 50)
    app.run(host=config.FLASK_HOST, port=config.FLASK_PORT, debug=False)
