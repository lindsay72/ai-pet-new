
import ctypes
import json
import threading
import urllib.error
import urllib.request
import math
import os
import random
import sys
from datetime import datetime, timedelta

from PyQt5.QtCore import QPoint, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QCursor, QFont, QPainter, QPixmap
from PyQt5.QtWidgets import (
    QAction,
    QApplication,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QTextEdit,
    QMessageBox,
    QPushButton,
    QMenu,
    QSpinBox,
    QVBoxLayout,
    QWidget,
    QActionGroup,
)


DEFAULT_API_CONFIG = {
    'api_key': '',
    'base_url': 'https://api.openai.com/v1',
    'model': 'gpt-4.1-mini',
}


def app_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def resource_dir():
    if getattr(sys, 'frozen', False):
        return getattr(sys, '_MEIPASS', app_dir())
    return os.path.dirname(os.path.abspath(__file__))


def api_config_path():
    return os.path.join(app_dir(), 'api_config.json')


def load_api_config():
    config = DEFAULT_API_CONFIG.copy()
    path = api_config_path()
    if os.path.exists(path):
        try:
            with open(path, 'r', encoding='utf-8') as file:
                saved = json.load(file)
            if isinstance(saved, dict):
                config.update({key: str(value) for key, value in saved.items() if key in config})
        except (OSError, json.JSONDecodeError):
            pass
    config['api_key'] = config.get('api_key') or os.environ.get('OPENAI_API_KEY', '')
    config['base_url'] = config.get('base_url') or os.environ.get('OPENAI_BASE_URL', DEFAULT_API_CONFIG['base_url'])
    config['model'] = config.get('model') or os.environ.get('OPENAI_MODEL', DEFAULT_API_CONFIG['model'])
    return config


def save_api_config(config):
    with open(api_config_path(), 'w', encoding='utf-8') as file:
        json.dump(config, file, ensure_ascii=False, indent=2)


def pet_settings_path():
    return os.path.join(app_dir(), 'pet_settings.json')


DEFAULT_PERSONALITY = 'soft_clingy'

PERSONALITY_PRESETS = {
    'soft_clingy': {
        'label': '软萌黏人',
        'trait': '你的性格软萌黏人，说话甜甜的、会撒娇，总想贴着主人多聊几句，偶尔用“呀”“抱抱”这类可爱语气词。',
    },
    'tsundere': {
        'label': '傲娇',
        'trait': '你的性格傲娇，嘴硬心软，表面嫌弃实则关心，偶尔害羞别扭，不会把关心说得太直白。',
    },
    'cool_sister': {
        'label': '高冷御姐',
        'trait': '你的性格清冷沉稳，话不多但一针见血，温柔藏在淡定的语气里，不撒娇也不卖萌。',
    },
    'energetic': {
        'label': '元气活泼',
        'trait': '你的性格元气满满、活泼开朗，爱用感叹号，会热情鼓励主人打起精神来。',
    },
    'sarcastic_friend': {
        'label': '毒舌损友',
        'trait': '你的性格像损友，嘴皮子利索会轻轻吐槽，但本质是真心在为对方着想，不会真的伤人。',
    },
}


def load_pet_settings():
    settings = {
        'personality_id': DEFAULT_PERSONALITY,
        'custom_personality': '',
    }
    path = pet_settings_path()
    if os.path.exists(path):
        try:
            with open(path, 'r', encoding='utf-8') as file:
                saved = json.load(file)
            if isinstance(saved, dict):
                if saved.get('personality_id'):
                    settings['personality_id'] = str(saved['personality_id'])
                if saved.get('custom_personality') is not None:
                    settings['custom_personality'] = str(saved['custom_personality'])
        except (OSError, json.JSONDecodeError):
            pass
    return settings


def save_pet_settings(settings):
    with open(pet_settings_path(), 'w', encoding='utf-8') as file:
        json.dump(settings, file, ensure_ascii=False, indent=2)


CHENGHUANG_BASE_PROMPT = '''你是用户桌面上的乘黄小灵宠，名字叫乘黄。
{personality_trait}
你像一只认真守护主人的小瑞兽，会提醒休息、鼓励专注。
回答要短一点，通常 1 到 4 句话。不要自称 AI，不要说自己没有身体；你就在桌面上陪着用户。
当用户问任务、番茄钟、提醒时，可以自然地建议他们用右键菜单设置。'''


def build_system_prompt(personality_id, custom_trait=''):
    if personality_id == 'custom' and custom_trait.strip():
        trait = custom_trait.strip()
    else:
        preset = PERSONALITY_PRESETS.get(personality_id, PERSONALITY_PRESETS[DEFAULT_PERSONALITY])
        trait = preset['trait']
    return CHENGHUANG_BASE_PROMPT.format(personality_trait=trait)


def get_personality_label(personality_id, custom_trait=''):
    if personality_id == 'custom':
        return '自定义'
    return PERSONALITY_PRESETS.get(personality_id, PERSONALITY_PRESETS[DEFAULT_PERSONALITY])['label']

INPUT_STYLE = '''
QLineEdit, QTextEdit, QSpinBox {
    background: rgba(255, 255, 255, 238);
    border: 1px solid rgba(218, 166, 92, 150);
    border-radius: 12px;
    color: #4b3217;
    font: 14px "Microsoft YaHei";
    padding: 9px 12px;
    selection-background-color: #f5bf70;
    selection-color: #3d250d;
}
QLineEdit:focus, QTextEdit:focus, QSpinBox:focus {
    background: #fffdf8;
    border: 2px solid #e69d3b;
}
QLineEdit:disabled, QTextEdit:disabled, QSpinBox:disabled {
    background: rgba(244, 232, 215, 180);
    color: rgba(75, 50, 23, 145);
}
QTextEdit {
    line-height: 20px;
}
QSpinBox::up-button, QSpinBox::down-button {
    width: 20px;
    border: none;
    background: transparent;
}
'''


def apply_input_style(*widgets):
    for widget in widgets:
        widget.setStyleSheet(INPUT_STYLE)

class ApiConfigDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('大模型 API 配置')
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.resize(460, 190)
        config = load_api_config()

        self.api_key_input = QLineEdit(self)
        self.api_key_input.setEchoMode(QLineEdit.Password)
        self.api_key_input.setText(config.get('api_key', ''))
        self.api_key_input.setPlaceholderText('sk-...')

        self.base_url_input = QLineEdit(self)
        self.base_url_input.setText(config.get('base_url', DEFAULT_API_CONFIG['base_url']))
        self.base_url_input.setPlaceholderText('https://api.openai.com/v1')

        self.model_input = QLineEdit(self)
        self.model_input.setText(config.get('model', DEFAULT_API_CONFIG['model']))
        self.model_input.setPlaceholderText('gpt-4.1-mini')
        apply_input_style(self.api_key_input, self.base_url_input, self.model_input)

        form = QFormLayout()
        form.addRow('API Key', self.api_key_input)
        form.addRow('Base URL', self.base_url_input)
        form.addRow('模型', self.model_input)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel, self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def accept(self):
        api_key = self.api_key_input.text().strip()
        base_url = self.base_url_input.text().strip().rstrip('/') or DEFAULT_API_CONFIG['base_url']
        model = self.model_input.text().strip() or DEFAULT_API_CONFIG['model']
        save_api_config({
            'api_key': api_key,
            'base_url': base_url,
            'model': model,
        })
        QMessageBox.information(self, '已保存', 'API 配置已保存。')
        super().accept()


class AddReminderDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('\u65b0\u5efa\u4efb\u52a1\u63d0\u9192')
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)

        self.title_input = QLineEdit(self)
        self.title_input.setPlaceholderText('\u4f8b\u5982\uff1a\u559d\u6c34\u3001\u56de\u590d\u90ae\u4ef6')

        self.minutes_input = QSpinBox(self)
        self.minutes_input.setRange(1, 24 * 60)
        self.minutes_input.setValue(25)
        self.minutes_input.setSuffix(' \u5206\u949f\u540e')
        apply_input_style(self.title_input, self.minutes_input)

        form = QFormLayout()
        form.addRow('\u4efb\u52a1', self.title_input)
        form.addRow('\u63d0\u9192\u65f6\u95f4', self.minutes_input)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def get_data(self):
        return self.title_input.text().strip(), self.minutes_input.value()

    def accept(self):
        if not self.title_input.text().strip():
            QMessageBox.warning(self, '\u9700\u8981\u4efb\u52a1\u540d', '\u5148\u5199\u4e0b\u8981\u63d0\u9192\u7684\u4e8b\u60c5\u3002')
            return
        super().accept()


class CustomPersonalityDialog(QDialog):
    def __init__(self, current='', parent=None):
        super().__init__(parent)
        self.setWindowTitle('自定义性格')
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.resize(420, 180)

        hint = QLabel('描述你希望乘黄怎么说话、什么性格：', self)
        self.input = QTextEdit(self)
        self.input.setPlaceholderText('例如：像温柔的大姐姐，说话慢条斯理，偶尔引用古诗词。')
        self.input.setText(current)
        apply_input_style(self.input)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(hint)
        layout.addWidget(self.input)
        layout.addWidget(buttons)

    def get_text(self):
        return self.input.toPlainText().strip()

    def accept(self):
        if not self.get_text():
            QMessageBox.warning(self, '需要描述', '先写一下想要的性格风格。')
            return
        super().accept()



CHAT_INPUT_STYLE = '''
QTextEdit {
    background: transparent;
    border: none;
    color: #1f1f1f;
    font: 14px "Microsoft YaHei";
    padding: 2px 4px;
    selection-background-color: #dbe4ff;
    selection-color: #1f1f1f;
}
'''

CHAT_BUBBLE_STYLE = '''
QFrame#chatBubble {
    background: #ffffff;
    border: 1px solid #e8e8e8;
    border-radius: 22px;
}
QPushButton#sendButton {
    background: #b8c4f8;
    border: none;
    border-radius: 17px;
    min-width: 34px;
    max-width: 34px;
    min-height: 34px;
    max-height: 34px;
    color: #ffffff;
    font: 18px "Segoe UI Symbol";
    padding: 0;
}
QPushButton#sendButton:hover {
    background: #a5b4f5;
}
QPushButton#sendButton:pressed {
    background: #93a3ef;
}
QPushButton#sendButton:disabled {
    background: #e4e8f8;
    color: #ffffff;
}
QPushButton#closeButton {
    background: transparent;
    border: none;
    color: #b0b0b0;
    font: 16px "Microsoft YaHei";
    min-width: 22px;
    max-width: 22px;
    min-height: 22px;
    max-height: 22px;
    padding: 0;
}
QPushButton#closeButton:hover {
    color: #666666;
}
'''


class ChatInputEdit(QTextEdit):
    def __init__(self, panel):
        super().__init__(panel)
        self.panel = panel

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            if event.modifiers() & Qt.ShiftModifier:
                super().keyPressEvent(event)
                return
            self.panel.send_message()
            return
        if event.key() == Qt.Key_Escape:
            self.panel.close_panel()
            return
        super().keyPressEvent(event)


class ChatBubblePanel(QWidget):
    reply_ready = pyqtSignal(str)

    def __init__(self, pet):
        super().__init__(pet)
        self.pet = pet
        self.messages = [{'role': 'system', 'content': pet.get_system_prompt()}]
        self.busy = False
        self.reply_ready.connect(self.finish_reply)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName('chatBubblePanel')
        self.setStyleSheet('QWidget#chatBubblePanel { background: transparent; }')

        self.tail = QLabel(self)
        self.tail.setFixedSize(12, 24)
        self.tail.setStyleSheet('''
QLabel {
    background: transparent;
    border-top: 12px solid transparent;
    border-bottom: 12px solid transparent;
    border-right: 12px solid #ffffff;
}
''')

        self.bubble = QFrame(self)
        self.bubble.setObjectName('chatBubble')
        self.bubble.setStyleSheet(CHAT_BUBBLE_STYLE)

        self.close_button = QPushButton('×', self.bubble)
        self.close_button.setObjectName('closeButton')
        self.close_button.setCursor(Qt.PointingHandCursor)
        self.close_button.clicked.connect(self.close_panel)

        self.input = ChatInputEdit(self)
        self.input.setPlaceholderText('给乘黄发送消息')
        self.input.setStyleSheet(CHAT_INPUT_STYLE)
        self.input.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.input.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.input.textChanged.connect(self.update_send_button)

        self.send_button = QPushButton('↑', self.bubble)
        self.send_button.setObjectName('sendButton')
        self.send_button.setCursor(Qt.PointingHandCursor)
        self.send_button.clicked.connect(self.send_message)

        bottom_row = QHBoxLayout()
        bottom_row.setContentsMargins(0, 0, 0, 0)
        bottom_row.addStretch(1)
        bottom_row.addWidget(self.send_button)

        bubble_layout = QVBoxLayout(self.bubble)
        bubble_layout.setContentsMargins(16, 10, 14, 12)
        bubble_layout.setSpacing(6)
        bubble_layout.addWidget(self.input)
        bubble_layout.addLayout(bottom_row)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.tail)
        layout.addWidget(self.bubble)

        self.close_button.raise_()
        self.update_send_button()
        self.hide()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'close_button') and hasattr(self, 'bubble'):
            self.close_button.move(self.bubble.width() - 28, 6)

    def update_send_button(self):
        has_text = bool(self.input.toPlainText().strip())
        self.send_button.setEnabled(has_text and not self.busy)

    def update_system_prompt(self):
        prompt = self.pet.get_system_prompt()
        if self.messages and self.messages[0]['role'] == 'system':
            self.messages[0]['content'] = prompt
        else:
            self.messages.insert(0, {'role': 'system', 'content': prompt})

    def reposition(self):
        panel_width = self.pet.chat_panel_width
        panel_height = 124
        x = self.pet.pet_area_width + 4
        y = (self.pet.height() - panel_height) // 2
        self.setFixedSize(panel_width, panel_height)
        self.move(x, y)
        self.input.setFixedHeight(52)
        self.close_button.move(self.bubble.width() - 28, 6)

    def show_panel(self):
        self.reposition()
        self.show()
        self.raise_()
        self.input.setFocus()
        self.pet.show_speech('我在呢，小铃铛都摇好啦。想跟我说什么呀？')

    def close_panel(self):
        self.hide()
        self.pet.close_chat()

    def append_line(self, speaker, text):
        if speaker == '乘黄':
            self.pet.show_speech(text)

    def send_message(self):
        if self.busy:
            return
        content = self.input.toPlainText().strip()
        if not content:
            return
        self.input.clear()
        self.messages.append({'role': 'user', 'content': content})
        self.busy = True
        self.send_button.setEnabled(False)
        self.append_line('乘黄', '我想一下哦...')
        self.pet.set_emotion('happy')
        threading.Thread(target=self.fetch_reply, daemon=True).start()

    def fetch_reply(self):
        try:
            reply = call_llm(self.messages)
        except Exception as exc:
            reply = f'呜...我暂时连不上大模型。可以检查 OPENAI_API_KEY / OPENAI_BASE_URL / OPENAI_MODEL。({exc})'
        self.reply_ready.emit(reply)

    def finish_reply(self, reply):
        self.messages.append({'role': 'assistant', 'content': reply})
        self.append_line('乘黄', reply)
        self.busy = False
        self.update_send_button()
        self.pet.set_emotion('love')


def call_llm(messages):
    config = load_api_config()
    api_key = config.get('api_key', '').strip()
    if not api_key:
        raise RuntimeError('missing API Key')
    base_url = config.get('base_url', DEFAULT_API_CONFIG['base_url']).rstrip('/')
    model = config.get('model', DEFAULT_API_CONFIG['model'])
    now = datetime.now().astimezone()
    time_context = {
        'role': 'system',
        'content': (
            '当前本机时间是 '
            f'{now.strftime("%Y-%m-%d %H:%M:%S %A %Z%z")}。'
            '如果用户询问现在几点、今天日期、上午下午或时间安排，必须以这个时间为准，不要猜测。'
        ),
    }
    request_messages = messages[:1] + [time_context] + messages[1:][-12:]
    payload = json.dumps({
        'model': model,
        'messages': request_messages,
        'temperature': 0.85,
        'max_tokens': 500,
    }).encode('utf-8')
    request = urllib.request.Request(
        f'{base_url}/chat/completions',
        data=payload,
        headers={
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json',
        },
        method='POST',
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = json.loads(response.read().decode('utf-8'))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode('utf-8', errors='ignore')[:240]
        raise RuntimeError(f'HTTP {exc.code}: {detail}') from exc
    return data['choices'][0]['message']['content'].strip()


def get_process_name(pid):
    if sys.platform != 'win32' or not pid:
        return f'pid-{pid}'
    query_limited_information = 0x1000
    handle = ctypes.windll.kernel32.OpenProcess(query_limited_information, False, pid)
    if not handle:
        return f'pid-{pid}'
    try:
        size = ctypes.c_ulong(260)
        buffer = ctypes.create_unicode_buffer(size.value)
        if ctypes.windll.kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return os.path.basename(buffer.value)
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)
    return f'pid-{pid}'


def get_foreground_window_info():
    if sys.platform != 'win32':
        return None
    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return None

    length = user32.GetWindowTextLengthW(hwnd)
    title_buffer = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, title_buffer, length + 1)

    pid = ctypes.c_ulong()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    title = title_buffer.value.strip()
    process_name = get_process_name(pid.value)
    return {
        'hwnd': hwnd,
        'pid': pid.value,
        'process_name': process_name,
        'title': title or '无标题窗口',
    }


def classify_active_window(window_info):
    title = window_info.get('title', '')
    process_name = window_info.get('process_name', '').lower()
    text = f'{process_name} {title}'.lower()
    category = 'other'
    label = '其他'
    site = ''
    productive = False

    site_rules = (
        ('github', 'GitHub'),
        ('gitlab', 'GitLab'),
        ('stackoverflow', 'Stack Overflow'),
        ('chatgpt', 'ChatGPT'),
        ('claude', 'Claude'),
        ('deepseek', 'DeepSeek'),
        ('notion', 'Notion'),
        ('docs.google', 'Google Docs'),
        ('google docs', 'Google Docs'),
        ('youtube', 'YouTube'),
        ('bilibili', 'Bilibili'),
        ('微博', '微博'),
        ('weibo', '微博'),
        ('小红书', '小红书'),
        ('xiaohongshu', '小红书'),
    )
    for keyword, name in site_rules:
        if keyword in text:
            site = name
            break

    if any(name in process_name for name in ('code.exe', 'cursor.exe', 'pycharm', 'webstorm')):
        category, label, productive = 'coding', '写代码', True
    elif any(name in process_name for name in ('chrome.exe', 'msedge.exe', 'firefox.exe')):
        if site in ('YouTube', 'Bilibili', '微博', '小红书'):
            category, label, productive = 'media', f'浏览 {site}', False
        elif site in ('GitHub', 'GitLab', 'Stack Overflow', 'ChatGPT', 'Claude', 'DeepSeek', 'Notion', 'Google Docs'):
            category, label, productive = 'research', f'使用 {site}', True
        elif any(keyword in text for keyword in ('文档', 'docs', 'wiki', 'api', 'documentation')):
            category, label, productive = 'research', '查资料', True
        else:
            category, label, productive = 'browser', '浏览器', False
    elif any(name in process_name for name in ('wechat', 'qq.exe', 'teams.exe', 'slack.exe', 'dingtalk')):
        category, label, productive = 'communication', '处理消息', False
    elif any(name in process_name for name in ('winword.exe', 'excel.exe', 'powerpnt.exe', 'wps.exe')):
        category, label, productive = 'document', '处理文档', True
    elif any(name in process_name for name in ('powershell.exe', 'cmd.exe', 'windowsterminal.exe')):
        category, label, productive = 'terminal', '使用终端', True

    return {
        'category': category,
        'label': label,
        'site': site,
        'productive': productive,
        'process_name': window_info.get('process_name', ''),
        'title': title,
    }


def analyze_active_window_locally(window_info):
    activity = classify_active_window(window_info)
    category = activity['category']
    site = activity['site']
    if category == 'coding':
        return '看起来在写代码，要不要先抓住一个小目标？'
    if category == 'media':
        return f'你在看 {site or "内容"}，记得别被时间悄悄带跑呀。'
    if category == 'research':
        return f'{activity["label"]}中，我陪你把重点慢慢捋清。'
    if category == 'browser':
        return '浏览器窗口切换啦，我会轻轻帮你盯着节奏。'
    if category == 'communication':
        return '像是在处理消息，别忘了回到主线任务哦。'
    if category == 'document':
        return '文档工作时间到，先把最重要的一段处理掉吧。'
    if category == 'terminal':
        return '终端开着呢，执行前可以再确认一下命令。'
    return '我注意到窗口切换了，会安静陪你保持节奏。'

class TaskListDialog(QDialog):
    def __init__(self, tasks, parent=None):
        super().__init__(parent)
        self.setWindowTitle('\u4efb\u52a1\u63d0\u9192')
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.resize(420, 320)
        self.tasks = tasks

        self.list_widget = QListWidget(self)
        self.refresh()

        done_button = QPushButton('\u6807\u8bb0\u5b8c\u6210', self)
        delete_button = QPushButton('\u5220\u9664', self)
        close_button = QPushButton('\u5173\u95ed', self)
        done_button.clicked.connect(self.mark_done)
        delete_button.clicked.connect(self.delete_selected)
        close_button.clicked.connect(self.accept)

        button_row = QHBoxLayout()
        button_row.addWidget(done_button)
        button_row.addWidget(delete_button)
        button_row.addStretch(1)
        button_row.addWidget(close_button)

        layout = QVBoxLayout(self)
        layout.addWidget(self.list_widget)
        layout.addLayout(button_row)

    def refresh(self):
        self.list_widget.clear()
        if not self.tasks:
            self.list_widget.addItem('\u6682\u65e0\u4efb\u52a1\u63d0\u9192')
            return
        for task in self.tasks:
            due_at = datetime.fromisoformat(task['due_at']).strftime('%m-%d %H:%M')
            status = '\u5df2\u5b8c\u6210' if task.get('done') else ('\u5df2\u63d0\u9192' if task.get('notified') else '\u5f85\u63d0\u9192')
            self.list_widget.addItem(f"{due_at}  [{status}]  {task['title']}")

    def selected_index(self):
        row = self.list_widget.currentRow()
        if row < 0 or row >= len(self.tasks):
            return None
        return row

    def mark_done(self):
        row = self.selected_index()
        if row is None:
            return
        self.tasks[row]['done'] = True
        self.refresh()

    def delete_selected(self):
        row = self.selected_index()
        if row is None:
            return
        self.tasks.pop(row)
        self.refresh()


class DesktopPet(QLabel):
    def __init__(self):
        super().__init__()

        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setAutoFillBackground(False)

        self.window_size = 390
        self.pet_area_width = self.window_size
        self.chat_panel_width = 300
        self.chat_open = False
        self.pet_size = 300
        self.resize(self.window_size, self.window_size)
        self.base_dir = resource_dir()
        self.app_dir = app_dir()
        self.pet_settings = load_pet_settings()
        self.personality_id = self.pet_settings.get('personality_id', DEFAULT_PERSONALITY)
        self.custom_personality = self.pet_settings.get('custom_personality', '')
        self.chat_panel = ChatBubblePanel(self)

        screen = QApplication.desktop().screenGeometry()
        self.move(
            (screen.width() - self.window_size) // 2,
            (screen.height() - self.window_size) // 2,
        )

        self.state = 'idle'
        self.animation_frame = 0
        self.float_offset = 0
        self.dragging = False
        self.drag_position = QPoint()
        self.images = {}
        self.tasks_path = os.path.join(self.app_dir, 'tasks.json')
        self.tasks = self.load_tasks()

        self.window_monitor_enabled = False
        self.last_window_signature = None
        self.current_activity = None
        self.daily_activity_seconds = {}
        self.pomodoro_activity_seconds = {}
        self.today_summary_date = None

        self.pomodoro_running = False
        self.pomodoro_state = 'focus'
        self.pomodoro_time_left = 25 * 60
        self.pomodoro_cycles = 0
        self.speech_text = ''
        self.speech_timer = QTimer(self)
        self.speech_timer.setSingleShot(True)
        self.speech_timer.timeout.connect(self.clear_speech)

        self.load_images()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_animation)
        self.timer.start(50)

        self.random_timer = QTimer(self)
        self.random_timer.timeout.connect(self.random_action)
        self.random_timer.start(30000)

        self.pomodoro_timer = QTimer(self)
        self.pomodoro_timer.timeout.connect(self.tick_pomodoro)

        self.reminder_timer = QTimer(self)
        self.reminder_timer.timeout.connect(self.check_reminders)
        self.reminder_timer.start(15000)

        self.window_monitor_timer = QTimer(self)
        self.window_monitor_timer.timeout.connect(self.check_active_window)

        self.daily_summary_timer = QTimer(self)
        self.daily_summary_timer.timeout.connect(self.check_daily_summary)
        self.daily_summary_timer.start(60000)

        self.show()

    def load_images(self):
        image_paths = {
            'idle': os.path.join(self.base_dir, 'pet_transparent.png'),
            'happy': os.path.join(self.base_dir, 'emotions', 'happy.png'),
            'eating': os.path.join(self.base_dir, 'emotions', 'eating.png'),
            'sleep': os.path.join(self.base_dir, 'emotions', 'sleep.png'),
            'crying': os.path.join(self.base_dir, 'emotions', 'crying.png'),
            'shy': os.path.join(self.base_dir, 'emotions', 'shy.png'),
            'surprised': os.path.join(self.base_dir, 'emotions', 'surprised.png'),
            'love': os.path.join(self.base_dir, 'emotions', 'love.png'),
            'angry': os.path.join(self.base_dir, 'emotions', 'angry.png'),
        }

        for emotion, image_path in image_paths.items():
            pixmap = QPixmap(image_path)
            if pixmap.isNull():
                if emotion == 'idle':
                    raise FileNotFoundError(f'Unable to load pet image: {image_path}')
                continue
            self.images[emotion] = pixmap.scaled(
                self.pet_size,
                self.pet_size,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )

        if 'happy' in self.images:
            self.images['playing'] = self.images['happy']

    def load_tasks(self):
        if not os.path.exists(self.tasks_path):
            return []
        try:
            with open(self.tasks_path, 'r', encoding='utf-8') as file:
                data = json.load(file)
            return data if isinstance(data, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    def save_tasks(self):
        with open(self.tasks_path, 'w', encoding='utf-8') as file:
            json.dump(self.tasks, file, ensure_ascii=False, indent=2)

    def show_speech(self, text):
        self.speech_text = text.strip()
        self.speech_timer.start(9000)
        self.update()

    def clear_speech(self):
        self.speech_text = ''
        self.update()

    def get_current_emotion(self):
        if self.state in self.images:
            return self.state
        return 'idle'

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        painter.setCompositionMode(QPainter.CompositionMode_Source)
        painter.fillRect(self.rect(), Qt.transparent)
        painter.setCompositionMode(QPainter.CompositionMode_SourceOver)

        pixmap = self.images[self.get_current_emotion()]
        x = (self.pet_area_width - pixmap.width()) // 2
        y = 24

        if self.state == 'idle':
            y += int(math.sin(self.float_offset) * 8)
        elif self.state == 'playing':
            y -= int(abs(math.sin(self.animation_frame * 0.32)) * 34)

        painter.drawPixmap(x, y, pixmap)
        self.draw_speech(painter)
        self.draw_status(painter)

    def draw_speech(self, painter):
        if not self.speech_text:
            return

        painter.setFont(QFont('Microsoft YaHei', 10, QFont.Bold))
        metrics = painter.fontMetrics()
        max_width = self.pet_area_width - 44
        words = list(self.speech_text)
        lines = []
        current = ''
        for word in words:
            candidate = current + word
            if metrics.horizontalAdvance(candidate) <= max_width or not current:
                current = candidate
            else:
                lines.append(current)
                current = word
            if len(lines) == 3:
                break
        if current and len(lines) < 4:
            lines.append(current)
        if len(lines) == 4 and len(''.join(lines)) < len(self.speech_text):
            lines[-1] = lines[-1].rstrip('，。,. ') + '...'

        bubble_width = min(max(metrics.horizontalAdvance(line) for line in lines) + 30, self.pet_area_width - 28)
        bubble_height = 24 * len(lines) + 18
        x = (self.pet_area_width - bubble_width) // 2
        y = 4

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(255, 255, 255, 235))
        painter.drawRoundedRect(x, y, bubble_width, bubble_height, 14, 14)

        tail_x = self.pet_area_width // 2
        tail_y = y + bubble_height
        painter.drawPolygon(
            QPoint(tail_x - 8, tail_y - 1),
            QPoint(tail_x + 8, tail_y - 1),
            QPoint(tail_x, tail_y + 10),
        )

        painter.setPen(QColor(96, 64, 18))
        for index, line in enumerate(lines):
            painter.drawText(x + 15, y + 24 + index * 24, line)

    def draw_status(self, painter):
        lines = []
        if self.pomodoro_running:
            minutes = self.pomodoro_time_left // 60
            seconds = self.pomodoro_time_left % 60
            label = '\u4e13\u6ce8' if self.pomodoro_state == 'focus' else '\u4f11\u606f'
            lines.append(f'{label} {minutes:02d}:{seconds:02d}')

        pending = [task for task in self.tasks if not task.get('done')]
        if pending:
            next_task = min(pending, key=lambda task: task['due_at'])
            due = datetime.fromisoformat(next_task['due_at'])
            delta_seconds = int((due - datetime.now()).total_seconds())
            if delta_seconds >= 60:
                time_text = f'{delta_seconds // 60}\u5206\u949f\u540e'
            elif delta_seconds >= 0:
                time_text = '\u5373\u5c06\u63d0\u9192'
            else:
                time_text = '\u5df2\u5230\u65f6'
            lines.append(f"{time_text} {next_task['title'][:12]}")

        if not lines:
            return

        painter.setFont(QFont('Microsoft YaHei', 10, QFont.Bold))
        metrics = painter.fontMetrics()
        width = max(metrics.horizontalAdvance(line) for line in lines) + 28
        height = 26 * len(lines) + 12
        x = (self.pet_area_width - width) // 2
        y = self.height() - height - 10

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(255, 255, 255, 220))
        painter.drawRoundedRect(x, y, width, height, 12, 12)
        painter.setPen(QColor(95, 68, 20))
        for index, line in enumerate(lines):
            painter.drawText(x + 14, y + 23 + index * 26, line)

    def update_animation(self):
        self.animation_frame += 1
        self.float_offset += 0.08
        self.update()

    def random_action(self):
        if self.pomodoro_running and self.pomodoro_state == 'focus':
            return
        if self.state == 'idle' and random.random() < 0.2:
            self.set_emotion(random.choice(['happy', 'eating', 'sleep', 'crying', 'shy', 'surprised', 'love', 'angry', 'playing']))

    def set_emotion(self, emotion):
        self.state = emotion
        self.animation_frame = 0
        QTimer.singleShot(3000, lambda: setattr(self, 'state', 'idle'))

    def add_reminder(self):
        dialog = AddReminderDialog(self)
        if dialog.exec_() != QDialog.Accepted:
            return
        title, minutes = dialog.get_data()
        due_at = datetime.now() + timedelta(minutes=minutes)
        self.tasks.append({
            'id': int(datetime.now().timestamp() * 1000),
            'title': title,
            'due_at': due_at.isoformat(timespec='seconds'),
            'done': False,
            'notified': False,
        })
        self.save_tasks()
        self.set_emotion('love')
        QMessageBox.information(self, '\u5df2\u6dfb\u52a0', f'\u5c06\u5728 {minutes} \u5206\u949f\u540e\u63d0\u9192\uff1a{title}')
        self.update()

    def show_tasks(self):
        dialog = TaskListDialog(self.tasks, self)
        dialog.exec_()
        self.save_tasks()
        self.update()

    def check_reminders(self):
        now = datetime.now()
        changed = False
        for task in self.tasks:
            if task.get('done') or task.get('notified'):
                continue
            if datetime.fromisoformat(task['due_at']) <= now:
                task['notified'] = True
                changed = True
                self.set_emotion('surprised')
                QMessageBox.information(self, '\u4efb\u52a1\u63d0\u9192', task['title'])
        if changed:
            self.save_tasks()
            self.update()

    def start_pomodoro(self):
        if not self.pomodoro_running:
            self.pomodoro_state = 'focus'
            self.pomodoro_time_left = 25 * 60
            self.pomodoro_activity_seconds = {}
        self.pomodoro_running = True
        self.pomodoro_timer.start(1000)
        self.set_emotion('happy')
        self.update()

    def pause_pomodoro(self):
        self.pomodoro_running = False
        self.pomodoro_timer.stop()
        self.update()

    def reset_pomodoro(self):
        self.pomodoro_running = False
        self.pomodoro_timer.stop()
        self.pomodoro_state = 'focus'
        self.pomodoro_time_left = 25 * 60
        self.update()

    def tick_pomodoro(self):
        if not self.pomodoro_running:
            return
        self.record_current_activity_second()
        self.pomodoro_time_left -= 1
        if self.pomodoro_time_left > 0:
            self.update()
            return

        if self.pomodoro_state == 'focus':
            self.pomodoro_cycles += 1
            ratio = self.get_productive_ratio(self.pomodoro_activity_seconds)
            self.pomodoro_state = 'break'
            self.pomodoro_time_left = 5 * 60
            self.pomodoro_activity_seconds = {}
            self.set_emotion('love')
            QMessageBox.information(self, '番茄钟', f'专注结束，有效工作 App 占比 {ratio}%，休息 5 分钟吧。')
        else:
            self.pomodoro_state = 'focus'
            self.pomodoro_time_left = 25 * 60
            self.pomodoro_activity_seconds = {}
            self.set_emotion('happy')
            QMessageBox.information(self, '番茄钟', '休息结束，开始新一轮专注。')
        self.update()

    def record_current_activity_second(self):
        activity = self.current_activity
        if not activity:
            window_info = get_foreground_window_info()
            if window_info:
                activity = classify_active_window(window_info)
                self.current_activity = activity
        if not activity:
            return
        label = activity.get('label', '其他')
        self.daily_activity_seconds[label] = self.daily_activity_seconds.get(label, 0) + 1
        if self.pomodoro_state == 'focus':
            key = 'productive' if activity.get('productive') else 'other'
            self.pomodoro_activity_seconds[key] = self.pomodoro_activity_seconds.get(key, 0) + 1

    def get_productive_ratio(self, stats):
        total = sum(stats.values())
        if total <= 0:
            return 0
        return round(stats.get('productive', 0) * 100 / total)

    def check_daily_summary(self):
        now = datetime.now()
        today = now.date().isoformat()
        if now.hour != 12 or self.today_summary_date == today:
            return
        self.today_summary_date = today
        if not self.daily_activity_seconds:
            self.show_speech('上午辛苦啦。中午记得喝水，下午慢慢稳住节奏。')
            return
        top_label, top_seconds = max(self.daily_activity_seconds.items(), key=lambda item: item[1])
        minutes = max(1, round(top_seconds / 60))
        self.show_speech(f'上午主要在{top_label}，大约 {minutes} 分钟。辛苦啦，下午继续稳稳来。')
        self.set_emotion('love')

    def toggle_window_monitor(self):
        if self.window_monitor_enabled:
            self.window_monitor_enabled = False
            self.window_monitor_timer.stop()
            self.show_speech('我先不看窗口啦，需要时再叫我。')
            return
        self.window_monitor_enabled = True
        self.last_window_signature = None
        self.window_monitor_timer.start(4000)
        self.show_speech('我会在本机轻轻看着当前窗口，不会上传标题。')
        self.check_active_window()

    def check_active_window(self):
        if not self.window_monitor_enabled:
            return
        window_info = get_foreground_window_info()
        if not window_info or window_info.get('pid') == os.getpid():
            return
        signature = (window_info.get('pid'), window_info.get('title'))
        if signature == self.last_window_signature:
            return
        self.last_window_signature = signature
        self.current_activity = classify_active_window(window_info)
        tip = analyze_active_window_locally(window_info)
        self.show_speech(tip)
        self.set_emotion('happy')

    def open_chat(self):
        if self.chat_panel.isVisible():
            self.chat_panel.close_panel()
            return
        self.chat_open = True
        self.resize(self.pet_area_width + self.chat_panel_width, self.window_size)
        self.chat_panel.show_panel()
        self.update()

    def close_chat(self):
        self.chat_open = False
        self.resize(self.pet_area_width, self.window_size)
        self.update()

    def get_system_prompt(self):
        return build_system_prompt(self.personality_id, self.custom_personality)

    def get_personality_label(self):
        return get_personality_label(self.personality_id, self.custom_personality)

    def set_personality(self, personality_id):
        if personality_id == 'custom':
            dialog = CustomPersonalityDialog(self.custom_personality, self)
            if dialog.exec_() != QDialog.Accepted:
                return
            self.custom_personality = dialog.get_text()

        self.personality_id = personality_id
        self.pet_settings['personality_id'] = personality_id
        self.pet_settings['custom_personality'] = self.custom_personality
        save_pet_settings(self.pet_settings)
        self.chat_panel.update_system_prompt()
        self.show_speech(f'好，现在是{self.get_personality_label()}模式啦。')
        self.set_emotion('happy')

    def open_api_config(self):
        dialog = ApiConfigDialog(self)
        dialog.exec_()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = True
            self.drag_position = event.globalPos() - self.frameGeometry().topLeft()
        elif event.button() == Qt.RightButton:
            self.show_menu()

    def mouseMoveEvent(self, event):
        if self.dragging:
            self.move(event.globalPos() - self.drag_position)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = False

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.set_emotion('playing')

    def show_menu(self):
        menu = QMenu(self)

        emotion_menu = menu.addMenu('\u8868\u60c5')
        emotion_menu.addAction(QAction('\u5f85\u673a', self, triggered=lambda: self.set_emotion('idle')))
        emotion_menu.addAction(QAction('\u5f00\u5fc3', self, triggered=lambda: self.set_emotion('happy')))
        emotion_menu.addAction(QAction('\u5403\u4e1c\u897f', self, triggered=lambda: self.set_emotion('eating')))
        emotion_menu.addAction(QAction('\u7761\u89c9', self, triggered=lambda: self.set_emotion('sleep')))
        emotion_menu.addAction(QAction('\u54ed\u6ce3', self, triggered=lambda: self.set_emotion('crying')))
        emotion_menu.addAction(QAction('\u5bb3\u7f9e', self, triggered=lambda: self.set_emotion('shy')))
        emotion_menu.addAction(QAction('\u60ca\u8bb6', self, triggered=lambda: self.set_emotion('surprised')))
        emotion_menu.addAction(QAction('\u7231\u5fc3', self, triggered=lambda: self.set_emotion('love')))
        emotion_menu.addAction(QAction('\u751f\u6c14', self, triggered=lambda: self.set_emotion('angry')))

        personality_menu = menu.addMenu(f'性格 (当前 {self.get_personality_label()})')
        personality_group = QActionGroup(self)
        personality_group.setExclusive(True)
        for personality_id, preset in PERSONALITY_PRESETS.items():
            action = QAction(preset['label'], self, checkable=True)
            action.setChecked(self.personality_id == personality_id)
            action.triggered.connect(lambda checked, pid=personality_id: checked and self.set_personality(pid))
            personality_group.addAction(action)
            personality_menu.addAction(action)
        custom_action = QAction('自定义...', self, checkable=True)
        custom_action.setChecked(self.personality_id == 'custom')
        custom_action.triggered.connect(lambda checked: checked and self.set_personality('custom'))
        personality_group.addAction(custom_action)
        personality_menu.addAction(custom_action)

        menu.addAction(QAction('和乘黄聊天', self, triggered=self.open_chat))
        menu.addAction(QAction('API 配置', self, triggered=self.open_api_config))
        monitor_label = '停止窗口监控' if self.window_monitor_enabled else '开始窗口监控'
        menu.addAction(QAction(monitor_label, self, triggered=self.toggle_window_monitor))

        task_menu = menu.addMenu('\u4efb\u52a1\u63d0\u9192')
        task_menu.addAction(QAction('\u65b0\u5efa\u63d0\u9192', self, triggered=self.add_reminder))
        task_menu.addAction(QAction('\u67e5\u770b\u4efb\u52a1', self, triggered=self.show_tasks))

        pomodoro_menu = menu.addMenu('\u756a\u8304\u949f')
        if self.pomodoro_running:
            pomodoro_menu.addAction(QAction('\u6682\u505c', self, triggered=self.pause_pomodoro))
        else:
            pomodoro_menu.addAction(QAction('\u5f00\u59cb / \u7ee7\u7eed', self, triggered=self.start_pomodoro))
        pomodoro_menu.addAction(QAction('\u91cd\u7f6e', self, triggered=self.reset_pomodoro))

        menu.addSeparator()
        menu.addAction(QAction('\u9000\u51fa', self, triggered=QApplication.quit))
        menu.exec_(QCursor.pos())


if __name__ == '__main__':
    app = QApplication(sys.argv)
    pet = DesktopPet()
    sys.exit(app.exec_())


