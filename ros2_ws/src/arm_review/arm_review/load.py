# =================================================================
#  第十五週 載入 student.py：寫錯語法時用中文說明第幾行、怎麼改
#  其他程式一律 from arm_review.load import st，不要直接 import student
# =================================================================
import importlib
import re
import sys
import traceback

# Python 的英文訊息 → 白話（由上往下比，先符合先用）
SYNTAX = [
    (r"invalid character '(.)'", '用到全形符號「%s」：切換成英文輸入法重打'),
    (r'invalid non-printable character', '有看不見的特殊字元（常從網頁複製來）：刪掉整行重打'),
    (r"expected ':'", '少了冒號：def、if、for、else 這一行最後要有英文的 :'),
    (r'expected an indented block', '下一行要縮排：def、if、for 裡面的程式要往右 4 格'),
    (r'unexpected indent', '縮排太多：和上一行對齊'),
    (r'unindent does not match', '縮排對不齊：同一層要一樣多格，用 4 個空格'),
    (r'inconsistent use of tabs', 'Tab 和空格混用：全部改成 4 個空格'),
    (r"'(.)' was never closed", '左括號「%s」沒有對應的右括號'),
    (r"unmatched '(.)'", '多了一個「%s」，或前面少了左括號'),
    (r'closing parenthesis', '括號不成對：( ) 和 [ ] 混用了'),
    (r'unterminated|EOL while scanning', "引號沒有成對：字串前後都要有 '"),
    (r"Maybe you meant '=='|cannot assign", '比較要用兩個等號 ==，一個 = 是設定變數'),
    (r"'return' outside function", 'return 跑到函式外面：檢查縮排'),
    (r'forgot a comma', '可能少了逗號或運算符號'),
    (r'unexpected EOF|EOF while', '程式還沒寫完就結束：檢查括號'),
]
RUNTIME = [
    (r"name '(.+?)' is not defined", '沒有「%s」這個名字：拼錯了，或還沒有先算出來'),
    (r"local variable '(.+?)'|variable '(.+?)' where", '「%s」還沒有給值就先用了'),
    (r'matmul|shapes .* not aligned', '矩陣大小接不起來：3 個數字要先補 1 變成 4 個，再乘 4×4'),
    (r'could not be broadcast', '兩個陣列的大小不同，不能直接相加、相乘或比較'),
    (r'truth value of an array', '整個陣列不能直接放在 if：用 .any()（任何一個）或 .all()（全部）'),
    (r"'NoneType'", '有一個值是 None：前面少算了，或少了 return'),
    (r'is not callable', '把變數當成函式用了：檢查小括號，陣列取值要用 [ ]'),
    (r'not enough values|too many values', '等號左邊的變數個數，和右邊的個數不一樣'),
    (r"has no attribute '(.+?)'", '沒有「%s」這個功能：拼字或前面的變數不對'),
    (r'out of (?:range|bounds)', '編號超過範圍：從 0 開始數，最後一個是「個數 − 1」'),
    (r'division by zero', '除以 0：檢查分母'),
]


def translate(msg, table):
    for pattern, text in table:
        m = re.search(pattern, msg)
        if m:
            got = [g for g in m.groups() if g]
            return text % got[0] if '%s' in text else text
    return ''


def function_at(lines, no):
    """第 no 行在哪一個函式裡"""
    for k in range(min(no, len(lines)), 0, -1):
        m = re.match(r'def (\w+)', lines[k - 1])
        if m:
            return m.group(1)
    return ''


def explain_syntax(e, say=print):
    try:
        lines = open(e.filename, encoding='utf-8').read().splitlines()
    except (OSError, TypeError, UnicodeDecodeError):
        lines = []
    no = e.lineno or 1
    where = function_at(lines, no)
    say('✗ student.py 第 %d 行有語法錯誤%s：六個函式都要等它改好才能檢查' % (no, '（在 %s 裡）' % where if where else ''))
    for k in range(max(1, no - 1), min(len(lines), no) + 1):
        say('    %s %3d | %s' % ('→' if k == no else ' ', k, lines[k - 1]))
    say('    提示：%s' % (translate(str(e.msg), SYNTAX) or '檢查這一行和上一行的括號、冒號、引號、逗號'))
    say('    Python 的訊息：%s' % e.msg)
    if no > 1:
        say('    （有時候真正的錯在上一行）')


def explain_runtime(e, path, say=print):
    """函式執行到一半出錯：第幾行、那一行寫什麼、可能的原因"""
    at = [f for f in traceback.extract_tb(e.__traceback__) if f.filename == path]
    if at:
        say('      student.py 第 %d 行：%s' % (at[-1].lineno, at[-1].line))
    text = translate(str(e), RUNTIME)
    if text:
        say('      提示：%s' % text)
    say('      Python 的訊息：%s: %s' % (type(e).__name__, e))


def load(say=print):
    try:
        return importlib.import_module('arm_review.student')
    except SyntaxError as e:                        # 縮排錯誤也是 SyntaxError 的一種
        explain_syntax(e, say)
    except Exception as e:                          # 寫在函式外面的程式出錯
        say('✗ student.py 載入時就出錯（寫在函式外面的那幾行）')
        frames = [f for f in traceback.extract_tb(e.__traceback__) if f.filename.endswith('student.py')]
        explain_runtime(e, frames[-1].filename if frames else '', say)
    sys.exit(1)


st = load()
