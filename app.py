import os, json
from flask import Flask, jsonify, request, send_from_directory, render_template
from werkzeug.exceptions import BadRequest

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder=None, template_folder=BASE_DIR)
app.config['MAX_CONTENT_LENGTH'] = 32 * 1024

with open(os.path.join(BASE_DIR,'chapters.json'), encoding='utf-8') as f:
    CHAPTERS = json.load(f)

@app.get('/static/<path:filename>')
def assets(filename):
    if filename not in {'style.css', 'script.js'}:
        return jsonify({'error':'فایل پیدا نشد.'}), 404
    return send_from_directory(BASE_DIR, filename)

@app.get('/')
def home():
    return render_template('index.html')

@app.get('/api/content')
def content():
    return jsonify({'chapters': CHAPTERS, 'stages': [
        {'id':1,'name':'آموزش علمی','kind':'lesson'}, {'id':2,'name':'تمرین و تثبیت','kind':'practice'},
        {'id':3,'name':'بازی علمی','kind':'game'}, {'id':4,'name':'آزمایشگاه مجازی','kind':'lab'},
        {'id':5,'name':'آزمون پایانی','kind':'quiz'}, {'id':6,'name':'مأموریت ویژه','kind':'mission'}
    ]})

@app.get('/health')
def health():
    return jsonify({'status':'ok','service':'terra-academy'})

@app.post('/api/chat')
def chat():
    body = request.get_json(silent=True) or {}
    message = str(body.get('message','')).strip()
    if not message or len(message) > 4000:
        return jsonify({'error':'پیام باید بین ۱ تا ۴۰۰۰ نویسه باشد.'}), 400
    key = os.environ.get('GROQ_API_KEY')
    if not key:
        return jsonify({'reply':'دستیار آفلاین تِرا: برای فعال شدن پاسخ‌گویی هوشمند، مدیر سامانه باید متغیر GROQ_API_KEY را در محیط سرور تنظیم کند. فعلاً می‌توانی سؤال را در درس‌نامه‌ها جست‌وجو کنی یا از راهنمای فصل استفاده کنی.','offline':True})
    try:
        import requests
        r = requests.post('https://api.groq.com/openai/v1/chat/completions',
            headers={'Authorization':f'Bearer {key}','Content-Type':'application/json'},
            json={'model':'llama-3.3-70b-versatile','messages':[
                {'role':'system','content':'تو دستیار آموزشی فارسی آکادمی تِرا برای دانش‌آموز پایه نهم هستی. دقیق، دوستانه، مرحله‌به‌مرحله و ایمن پاسخ بده.'},
                {'role':'user','content':message}], 'temperature':0.5}, timeout=25)
        r.raise_for_status()
        return jsonify({'reply':r.json()['choices'][0]['message']['content']})
    except Exception:
        app.logger.exception('AI request failed')
        return jsonify({'reply':'ارتباط با دستیار هوشمند موقتاً برقرار نشد. کمی بعد دوباره تلاش کن.','offline':True}), 503

@app.errorhandler(404)
def not_found(_): return jsonify({'error':'مسیر پیدا نشد.'}), 404

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT',5000)), debug=False)
