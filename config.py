# -*- coding: utf-8 -*-
"""
配置文件
"""

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
OUTPUT_FOLDER = os.path.join(BASE_DIR, 'output')
ALLOWED_EXTENSIONS = {'doc', 'docx', 'txt', 'pdf'}
MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB

# MiMo API
MIMO_API_KEY = "tp-cxz4mmzt2vtayww29vqzhzc9fl8is8g8ozqjpdwwnj88wwfv"
MIMO_BASE_URL = "https://token-plan-cn.xiaomimimo.com/anthropic"
MIMO_MODEL = "mimo-v2.5-pro"
MIMO_TIMEOUT = 3000
MIMO_MAX_RETRIES = 3

# Flask
FLASK_HOST = "0.0.0.0"
FLASK_PORT = 5000
SECRET_KEY = "tut-test-cases-secret-key"
