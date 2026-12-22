
import os
import json
import logging
import requests

from flask import Flask, jsonify, request, send_from_directory, render_template

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    static_folder=None,
    template_folder=BASE_DIR
)

app.config['MAX_CONTENT_LENGTH'] = 32 * 1024

logging.basicConfig(level=logging.INFO)

# Load chapters
with open(
    os.path.join(BASE_DIR, 'chapters.json'),
    encoding='utf-8'
) as f:
    CHAPTERS = json.load(f)


# Static files
@app.get('/static/<path:filename>')
def assets(filename):
    if filename not in {'style.css', 'script.js'}:
        return jsonify({'error': 'فایل پیدا نشد.'}), 404

    return send_from_directory(BASE_DIR, filename)


# Home page
@app.get('/')
def home():
    return render_template('index.html')


# Content API
@app.get('/api/content')
def content():
    return jsonify({
        'chapters': CHAPTERS,
        'stages': [
            {'id': 1, 'name': 'آموزش علمی', 'kind': 'lesson'},
            {'id': 2, 'name': 'تمرین و تثبیت', 'kind': 'practice'},
            {'id': 3, 'name': 'بازی علمی', 'kind': 'game'},
            {'id': 4, 'name': 'آزمایشگاه مجازی', 'kind': 'lab'},
            {'id': 5, 'name': 'آزمون پایانی', 'kind': 'quiz'},
            {'id': 6, 'name': 'مأموریت ویژه', 'kind': 'mission'}
        ]
    })


# Health check
@app.get('/health')
def health():
    return jsonify({
        'status': 'ok',
        'service': 'terra-academy'
    })


# AI Chat
@app.post('/api/chat')
def chat():
    body = request.get_json(silent=True) or {}

    message = str(body.get('message', '')).strip()

    if not message or len(message) > 4000:
        return jsonify({
            'error': 'پیام باید بین ۱ تا ۴۰۰۰ نویسه باشد.'
        }), 400

    api_key = os.environ.get('GROQ_API_KEY')
    model = os.environ.get(
        'GROQ_MODEL',
        'openai/gpt-oss-20b'
    )

    if not api_key:
        return jsonify({
            'reply': 'کلید هوش مصنوعی در سرور تنظیم نشده است.',
            'offline': True
        }), 503

    try:
        response = requests.post(
            'https://api.groq.com/openai/v1/chat/completions',
            headers={
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json'
            },
            json={
                'model': model,
                'messages': [
                    {
                        'role': 'system',
                        'content': (
                            'تو دستیار آموزشی فارسی آکادمی تِرا '
                            'برای دانش‌آموز پایه نهم هستی. '
                            'دقیق، دوستانه، مرحله‌به‌مرحله و ایمن '
                            'پاسخ بده. مفاهیم علوم را ساده توضیح بده.'
                        )
                    },
                    {
                        'role': 'user',
                        'content': message
                    }
                ],
                'temperature': 0.5,
                'max_tokens': 900
            },
            timeout=(8, 35)
        )

        if response.status_code >= 400:
            app.logger.error(
                'Groq HTTP %s: %s',
                response.status_code,
                response.text[:1000]
            )

            return jsonify({
                'reply': 'سرویس هوش مصنوعی موقتاً پاسخ‌گو نیست.',
                'offline': True
            }), 502

        data = response.json()

        reply = data['choices'][0]['message']['content']

        return jsonify({
            'reply': reply,
            'offline': False
        })

    except requests.RequestException:
        app.logger.exception('Groq connection failed')

        return jsonify({
            'reply': 'ارتباط با سرویس هوش مصنوعی برقرار نشد.',
            'offline': True
        }), 503

    except (ValueError, KeyError, IndexError):
        app.logger.exception('Invalid Groq response')

        return jsonify({
            'reply': 'پاسخ دریافتی از هوش مصنوعی معتبر نبود.',
            'offline': True
        }), 502


# 404 handler
@app.errorhandler(404)
def not_found(_):
    return jsonify({
        'error': 'مسیر پیدا نشد.'
    }), 404


# Run server
if __name__ == '__main__':
    app.run(
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5000)),
        debug=False
    )

