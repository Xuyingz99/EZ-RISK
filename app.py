import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import warnings
import os
from datetime import datetime
import base64
from pathlib import Path

from utils.logic_credit import process_credit_report
from utils.logic_XS import process_overdue_sales
from utils.style import display_pretty_report
from utils.logic_CG import process_overdue_purchase
from utils.logic_init import process_margin_deposit_logic
from utils.logic_add import process_additional_margin_logic
from utils.logic_prepay import process_prepay
from utils.logic_credit_sale import process_credit_sale
from utils.stats import track_page_visit, track_module_usage, get_dashboard_stats, MODULE_LABELS

warnings.filterwarnings('ignore')

st.set_page_config(
    page_title="Take It Easy - 智能办公助手",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 素材本地化：从 static/ 读取素材并以 base64 data URI 内联，绕开 CDN 与静态文件服务
_STATIC_DIR = Path(__file__).parent / "static"
_MIME_TYPES = {".png": "image/png", ".svg": "image/svg+xml", ".webp": "image/webp", ".ttf": "font/ttf"}

@st.cache_data(show_spinner=False)
def _data_uri(filename):
    path = _STATIC_DIR / filename
    return f"data:{_MIME_TYPES[path.suffix]};base64," + base64.b64encode(path.read_bytes()).decode()

nunito_css = "\n".join(
    f"@font-face {{ font-family: 'Nunito'; font-style: normal; font-weight: {w}; "
    f"font-display: swap; src: url('{_data_uri(f'nunito-{w}.ttf')}') format('truetype'); }}"
    for w in (400, 700, 900)
)

# ==========================================
# 🎨 动态主题配置引擎
# ==========================================
THEMES = {
    "🏝️ 狸克海岛": {
        "--ac-bg": "#F9F6ED",         "--ac-text": "#604F43",
        "--ac-green": "#59C19A",      "--ac-green-dark": "#439E7C",
        "--ac-yellow": "#F7D273",     "--ac-yellow-dark": "#D4A93E",
        "--ac-wood": "#D2BA99",       "--ac-card": "#FFFFFF",
        "--ac-info-bg": "#FFF8E6",
        "--ac-card-bg": "rgb(247, 243, 223)",  "--ac-card-border": "#c4b89e",
        "--ac-bg-img": f"linear-gradient(rgba(249, 246, 237, 0.92), rgba(249, 246, 237, 0.92)), url('{_data_uri('menu_bg.svg')}')",
        "--ac-bg-size": "220px auto",
        "--ac-bg-position": "top left"
    },
    "🌊 冲浪海滩": {
        "--ac-bg": "#F2F9FF",         "--ac-text": "#2C4C5E",
        "--ac-green": "#6AC4D9",      "--ac-green-dark": "#4A9EAF",
        "--ac-yellow": "#E6F4F1",     "--ac-yellow-dark": "#8BD3E6",
        "--ac-wood": "#B5C8D6",       "--ac-card": "#FFFFFF",
        "--ac-info-bg": "#EAF4FC",
        "--ac-card-bg": "#F5FAFE",    "--ac-card-border": "#B5C8D6",
        "--ac-bg-img": "radial-gradient(rgba(106, 196, 217, 0.2) 2px, transparent 2px), radial-gradient(rgba(106, 196, 217, 0.1) 2px, transparent 2px)",
        "--ac-bg-size": "30px 30px",
        "--ac-bg-position": "0 0, 15px 15px"
    }
}

# 初始化 Session State 中的当前主题（首次加载随机二选一，后续 rerun 保持稳定）
if "current_theme" not in st.session_state:
    themes = list(THEMES.keys())
    st.session_state.current_theme = themes[int(datetime.now().timestamp() * 1000) % len(themes)]

# 提取当前主题的 CSS 变量
current_theme_vars = THEMES[st.session_state.current_theme]
css_vars_string = "\n".join([f"        {k}: {v};" for k, v in current_theme_vars.items()])

# 动态注入 CSS
st.markdown(f"""
<style>
    /* 引入圆润可爱的字体 */
    {nunito_css}

    html {{ font-size: 18px !important; }}

    /* ✨ 动态注入的主题色板 */
    :root {{
{css_vars_string}
    }}

    /* 全局背景与字体 (动态调用主题底纹与色盘) */
    .stApp {{
        background-color: var(--ac-bg) !important;
        background-image: var(--ac-bg-img) !important;
        background-size: var(--ac-bg-size) !important;
        background-position: var(--ac-bg-position) !important;
        background-attachment: fixed !important;
        font-family: 'Nunito', 'PingFang SC', 'Microsoft YaHei', sans-serif !important;
        color: var(--ac-text) !important;
        cursor: url('{_data_uri('cursor-icon.png')}'), auto !important;
    }}

    /* 关键修复：强制让 Streamlit 的顶层容器与内部视图透明，确保底层底纹完全暴露 */
    [data-testid="stAppViewContainer"],
    [data-testid="stHeader"] {{
        background: transparent !important;
    }}

    /* 缩紧 Streamlit 默认的全局外围边距，让 UI 更紧凑 */
    [data-testid="block-container"] {{
        padding-top: 1.2rem !important;
        padding-bottom: 2rem !important;
        padding-left: 3rem !important;
        padding-right: 3rem !important;
        max-width: 96% !important;
    }}

    /* 强制所有交互元素及其内部文字使用动森光标 */
    button, button *, div[role="radiogroup"] label, div[role="radiogroup"] label *, a, a *, input, [data-testid="stFileUploader"] section, [data-testid="stFileUploader"] section * {{
        cursor: url('{_data_uri('cursor-icon.png')}'), auto !important;
    }}

    /* 覆盖 Streamlit 默认标题颜色 */
    h1, h2, h3, h4, h5, h6, p, span {{
        color: var(--ac-text) !important;
    }}

    /* 1. 网页标题美化 */
    .header-container {{ text-align: center; padding: 2rem 0 1rem 0; }}
    .main-title {{
        font-size: 4rem !important; font-weight: 900; color: var(--ac-green);
        text-shadow: 3px 3px 0px #FFFFFF, 6px 6px 0px var(--ac-wood); letter-spacing: 2px; margin: 0;
    }}
    .sub-title {{ font-size: 1.1rem; color: var(--ac-wood) !important; font-weight: 700; letter-spacing: 2px; margin-top: 1rem; }}
    .greeting-text {{ font-size: 1.6rem; font-weight: 700; color: var(--ac-text); text-align: center; margin-bottom: 2rem; }}

    /* 2. 顶部功能切换卡片 (原始动森风格) */
    div[role="radiogroup"] > label > div:first-child {{ display: none !important; }}
    div[role="radiogroup"] {{
        display: flex !important; flex-wrap: wrap !important; justify-content: flex-start !important;
        gap: 16px; width: 100% !important; margin: 0 0 30px 0 !important;
    }}
    div[role="radiogroup"] label {{
        background: var(--ac-card); border: 1px solid #E5E7EB !important; border-radius: 12px !important;
        padding: 10px 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.04) !important;
        flex: 0 0 180px !important; width: 180px !important; height: 85px !important; box-sizing: border-box !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1); display: flex; align-items: center; justify-content: center; text-align: center;
        font-weight: 700; color: var(--ac-text) !important; font-size: 0.95rem !important; line-height: 1.3 !important;
    }}
    div[role="radiogroup"] label[data-checked="true"] {{
        background: var(--ac-yellow); border-color: var(--ac-yellow-dark) !important;
        box-shadow: 0 4px 12px rgba(0,0,0,0.08) !important; transform: translateY(-2px);
    }}
    div[role="radiogroup"] label:hover:not([data-checked="true"]) {{ transform: translateY(-2px); box-shadow: 0 6px 12px rgba(0,0,0,0.08) !important; }}

    /* 2.5 动森风格复选框 (专门针对逾期销售周报的 checkbox) */
    [data-testid="stCheckbox"] label > div:first-child {{
        background: var(--ac-card-bg) !important;
        border: 2px solid var(--ac-card-border) !important;
        border-radius: 8px !important;
        width: 22px !important; height: 22px !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
    }}
    /* 选中状态变成主题绿 */
    [data-testid="stCheckbox"] label[data-checked="true"] > div:first-child {{
        background: var(--ac-green) !important;
        border-color: var(--ac-green-dark) !important;
    }}
    /* 确保里面的原生对勾为白色 */
    [data-testid="stCheckbox"] label > div:first-child svg {{
        fill: white !important;
        stroke: white !important;
    }}

    /* 3. 注意事项/信息框 (有机形态与 NookPhone 色卡) */
    .info-box {{
        background: var(--ac-info-bg) !important;
        border: 2.5px solid var(--ac-wood) !important; border-left: none !important;
        padding: 20px 25px;
        border-radius: 40px 35px 45px 38px / 38px 45px 35px 40px !important;
        margin-bottom: 25px; color: var(--ac-text) !important;
        font-size: 1rem; font-weight: 500;
        box-shadow: 0 4px 10px rgba(107, 92, 67, 0.08) !important; line-height: 1.8;
    }}
    .info-title {{ font-weight: 800; color: var(--ac-green); font-size: 1.15rem; margin-bottom: 12px; display: flex; align-items: center; gap: 8px; }}

    /* 4. NookPhone 圆润文件上传区 */
    [data-testid="stFileUploader"] section {{
        border-radius: 20px !important; background-color: var(--ac-card) !important;
        border: 3px dashed var(--ac-green) !important;
        padding: 1rem 0.5rem !important; /* 收紧内边距，给双列留出空间 */
        transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
    }}
    [data-testid="stFileUploader"] section:hover {{
        background-color: var(--ac-info-bg) !important;
        border-color: var(--ac-green-dark) !important;
        transform: translateY(-4px) !important;
        box-shadow: 0 8px 24px rgba(114, 93, 66, 0.15) !important;
    }}

    /* 4.1 强制穿透修改上传区内部文字与图标大小 (防止溢出) — 缩小至更紧凑 */
    [data-testid="stFileUploader"] section * {{
        font-size: 0.75rem !important;
    }}
    [data-testid="stFileUploader"] section small {{
        font-size: 0.65rem !important;
    }}
    [data-testid="stFileUploader"] section svg {{
        width: 24px !important; height: 24px !important; margin-bottom: 4px !important;
    }}

    /* 4.5 NookPhone 胶囊化文本输入框 */
    [data-testid="stTextInput"] [data-baseweb="input"] {{
        border-radius: 50px !important;
        border: 2.5px solid var(--ac-wood) !important;
        background-color: var(--ac-card) !important;
        transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
        overflow: hidden;
    }}
    [data-testid="stTextInput"] [data-baseweb="input"]:focus-within {{
        border-color: var(--ac-green) !important;
        box-shadow: 0 3px 0 0 var(--ac-green-dark), 0 0 0 3px rgba(89, 193, 154, 0.15) !important;
    }}
    [data-testid="stTextInput"] input {{ color: var(--ac-text) !important; font-weight: 600 !important; }}

    /* 5. 核心操作与下载按钮 */
    div.stButton > button, div[data-testid="stDownloadButton"] > button {{
        width: 100%; height: 55px; border-radius: 12px; font-size: 1.15rem; font-weight: 700;
        background-color: var(--ac-green); color: white !important; border: none;
        box-shadow: 0 6px 0 var(--ac-green-dark); transition: all 0.15s cubic-bezier(0.4, 0, 0.2, 1);
    }}
    div.stButton > button:hover, div[data-testid="stDownloadButton"] > button:hover {{ background-color: var(--ac-green); transform: translateY(2px); box-shadow: 0 4px 0 var(--ac-green-dark); opacity: 0.9; }}
    div.stButton > button:active, div[data-testid="stDownloadButton"] > button:active {{ transform: translateY(6px); box-shadow: none; }}

    /* 6. Pills / SegmentedControl 标签 */
    [data-testid="stPills"],
    [data-testid="stSegmentedControl"] {{ display: flex; gap: 12px; flex-wrap: wrap; margin-bottom: 20px; }}
    [data-testid="stPills"] button {{
        border-radius: 12px !important; border: 1px solid var(--ac-wood) !important; background: var(--ac-card) !important;
        color: var(--ac-text) !important; padding: 6px 20px !important; font-size: 1rem !important; font-weight: 700 !important; transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
    }}
    [data-testid="stPills"] button[aria-selected="true"] {{ background: var(--ac-green) !important; color: white !important; border-color: var(--ac-green-dark) !important; box-shadow: 0 4px 0 var(--ac-green-dark); transform: translateY(-2px); }}
    /* SegmentedControl 卡片风格 (模块选择器) */
    [data-testid="stSegmentedControl"] button {{
        border-radius: 12px !important; border: 1px solid #E5E7EB !important; background: var(--ac-card) !important;
        color: var(--ac-text) !important; padding: 10px 12px !important; font-size: 0.95rem !important; font-weight: 700 !important;
        width: 180px !important; height: 85px !important; box-shadow: 0 4px 6px rgba(0,0,0,0.04) !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1); white-space: normal !important;
    }}
    [data-testid="stSegmentedControl"] button[aria-selected="true"] {{
        background: var(--ac-yellow) !important; border-color: var(--ac-yellow-dark) !important;
        box-shadow: 0 4px 12px rgba(0,0,0,0.08) !important; transform: translateY(-2px);
    }}
    [data-testid="stSegmentedControl"] button:hover:not([aria-selected="true"]) {{ transform: translateY(-2px); box-shadow: 0 6px 12px rgba(0,0,0,0.08) !important; }}

    /* ========================================================= */
    /* 🍃 海岛专属加载动画 */
    /* ========================================================= */
    [data-testid="stSpinner"] > div > svg {{ display: none !important; }}
    [data-testid="stSpinner"] > div {{ display: flex; align-items: center; }}
    [data-testid="stSpinner"] > div::before {{
        content: '';
        display: inline-block; width: 32px; height: 32px;
        background-image: url('{_data_uri('icon-leaf.png')}');
        background-size: contain; background-repeat: no-repeat;
        animation: ac-spin 1.5s cubic-bezier(0.4, 0, 0.2, 1) infinite;
        margin-right: 15px;
    }}
    @keyframes ac-spin {{
        0% {{ transform: rotate(0deg) scale(1); }}
        50% {{ transform: rotate(180deg) scale(1.15); }}
        100% {{ transform: rotate(360deg) scale(1); }}
    }}
    [data-testid="stSpinner"] p {{
        color: var(--ac-green) !important; font-weight: 900 !important; font-size: 1.25rem !important; letter-spacing: 1.5px !important;
    }}

    #MainMenu, header, footer {{ visibility: hidden; }}

    /* 7. 动森风格原生弹窗 (Modal) 美化 */
    [data-testid="stModal"] > div {{
        background: var(--ac-card) !important;
        border: 3px solid var(--ac-green) !important;
        border-radius: 40px 35px 45px 38px / 38px 45px 35px 40px !important; /* 动森有机圆角 */
        padding: 10px !important;
        box-shadow: 0 8px 24px rgba(107, 92, 67, 0.2) !important;
    }}
    /* 修改弹窗标题栏颜色和字体 */
    [data-testid="stModal"] header {{
        background: transparent !important;
    }}
    [data-testid="stModal"] h2 {{
        color: var(--ac-green) !important;
        font-weight: 800 !important;
        font-size: 1.5rem !important;
        text-shadow: 2px 2px 0px #fff !important;
    }}
    /* 弹窗内的关闭按钮 */
    [data-testid="stModal"] header button {{
        color: var(--ac-wood) !important;
    }}
    [data-testid="stModal"] header button:hover {{
        background-color: var(--ac-yellow) !important;
        color: white !important;
    }}

    /* 8. 修复：精准锁定设置面板内的按钮 (Small 尺寸 + Ghost 幽灵形态) */
    [data-testid="stExpanderDetails"] button {{
        height: 36px !important; /* 稍微加到36px，保证中文和Emoji不被裁切 */
        padding: 0 16px !important;
        border-radius: 12px !important;
        background: transparent !important; /* Ghost 核心：透明底色 */
        border: 2px solid var(--ac-text) !important;
        box-shadow: 0 3px 0 0 var(--ac-wood) !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
        margin-top: 5px !important;
    }}

    /* 强力覆盖内部文字的样式，防止被 Streamlit 原生覆盖 */
    [data-testid="stExpanderDetails"] button p {{
        font-size: 13.5px !important;
        font-weight: 700 !important;
        color: var(--ac-text) !important;
        margin: 0 !important;
    }}

    /* Hover 状态：加深边框与文字，铺一层极浅的主题色背景 */
    [data-testid="stExpanderDetails"] button:hover {{
        background: var(--ac-info-bg) !important;
        border-color: var(--ac-text) !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 4px 0 0 var(--ac-wood) !important;
    }}

    [data-testid="stExpanderDetails"] button:hover p {{
        color: var(--ac-text) !important;
    }}

    /* Active 点击状态：真实的按压反馈 */
    [data-testid="stExpanderDetails"] button:active {{
        transform: translateY(2px) !important;
        box-shadow: 0 1px 0 0 var(--ac-wood) !important;
    }}

    /* 设置面板内界面主题下方的紧凑勾选开关（自适应下拉框宽度自动折行，防止窄屏与缩放溢出） */
    [data-testid="stExpanderDetails"] [data-testid="stCheckbox"] {{
        margin-top: 4px !important;
        margin-bottom: -2px !important;
        width: 100% !important;
        max-width: 100% !important;
        min-width: 0 !important;
        box-sizing: border-box !important;
    }}
    [data-testid="stExpanderDetails"] [data-testid="stCheckbox"] label {{
        width: 100% !important;
        max-width: 100% !important;
        min-width: 0 !important;
        display: flex !important;
        align-items: flex-start !important;
        gap: 6px !important;
        box-sizing: border-box !important;
    }}
    [data-testid="stExpanderDetails"] [data-testid="stCheckbox"] label > div:first-of-type {{
        width: 16px !important;
        height: 16px !important;
        min-width: 16px !important;
        flex: 0 0 16px !important;
        border-radius: 5px !important;
        margin-top: 2px !important;
    }}
    [data-testid="stExpanderDetails"] [data-testid="stCheckbox"] [data-testid="stWidgetLabel"],
    [data-testid="stExpanderDetails"] [data-testid="stCheckbox"] [data-testid="stMarkdownContainer"] {{
        flex: 1 1 0% !important;
        min-width: 0 !important;
        max-width: 100% !important;
    }}
    [data-testid="stExpanderDetails"] [data-testid="stCheckbox"] p {{
        font-size: 0.78rem !important;
        font-weight: 700 !important;
        margin: 0 !important;
        line-height: 1.35 !important;
        white-space: normal !important;
        word-break: break-word !important;
        overflow-wrap: anywhere !important;
    }}

    /* 9. 修复所有原生组件标题 (如 "选择报告生成范围" 等 Widget Label) 的颜色断层 */
    [data-testid="stWidgetLabel"] p {{
        color: var(--ac-text) !important;
        font-weight: 400 !important;
        font-size: 1.1rem !important;
        letter-spacing: 0.02em !important;
        margin-bottom: 8px !important;
        text-shadow: 1px 1px 0px var(--ac-bg) !important;
    }}

</style>
""", unsafe_allow_html=True)

# (方案 B 已启用，CSS 重塑红点为打钩方块，JS 隐藏逻辑暂注释)
# st.html("""
# <script>
# (function(){
#     function hideDots() {
#         document.querySelectorAll('div[role="radiogroup"] label').forEach(function(l){
#             var fd = l.querySelector(':scope > div:first-child');
#             if (fd && fd.offsetWidth < 30) { fd.style.display = 'none'; }
#         });
#     }
#     hideDots();
#     new MutationObserver(hideDots).observe(document.body, {childList:true, subtree:true});
# })();
# </script>
# """)

def format_html_content_for_credit(text):
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    list_html = ""
    for line in lines:
        if "情况如下：" in line or "【" in line:
             list_html += f"<div style='font-weight: 700; margin-top: 8px; margin-bottom: 4px; color: #794f27;'>{line.replace('**', '')}</div>"
        else:
             list_html += f"<div style='margin-left: 10px; margin-bottom: 4px; color: #725d42; line-height: 1.6;'>• {line}</div>"
    return list_html

def _safe_get_secret(key: str, default: str = "") -> str:
    """安全读取 st.secrets，未挂载 secrets.toml 或缺少键时静默返回默认值"""
    try:
        val = st.secrets.get(key, default)
        return str(val).strip() if val is not None else default
    except Exception:
        return default


# ==========================================
# 动森风格弹窗：核心数据更新 Modal
# ==========================================
@st.dialog("🔒 核心数据更新")
def core_data_update_modal():
    card_bg = st.session_state.get("card_bg", "#FFFFFF")
    card_border = st.session_state.get("card_border", "#c4b89e")

    st.markdown(f"""
        <div style="font-size: 0.85rem; color: #725d42; background: {card_bg}; padding: 16px 20px; border-radius: 20px; margin-bottom: 10px; line-height: 1.6; border: 2.5px solid {card_border}; box-shadow: 0 4px 10px rgba(107, 92, 67, 0.10);">
            <b>📌 上传规范说明：</b><br>
            1. <b>文件名称</b>：必须包含 <span style='color:#c9302c'>客户关系清单</span><br>
            2. <b>表单名称</b>：必须有 <span style='color:#4d6bfe'>总</span>、<span style='color:#4d6bfe'>内部</span> 两个Sheet<br>
            3. <b>[总]</b> 列名需含：客户名称、客户所属集团<br>
            4. <b>[内部]</b> 列名需含：客户名称、所属专业化公司
        </div>
    """, unsafe_allow_html=True)

    pwd = st.text_input("Admin", type="password", placeholder="请输入通行证以解锁上传区...", label_visibility="collapsed")
    admin_pwd = _safe_get_secret("ADMIN_PASSWORD", "xuyingzhe") or "xuyingzhe"

    if pwd == admin_pwd:
        st.success("✅ 身份验证通过")

        # --- 下载现有客户关系清单（云端 API + 本地仓库文件双通道兜底） ---
        @st.cache_data(ttl=60, show_spinner=False)
        def _fetch_existing_mapping():
            """优先从 GitHub 拉取最新客户关系清单，未配置 Token 时自动回退读取仓库本地文件"""
            local_mapping_path = Path(__file__).parent / "客户关系清单.xlsx"
            gh_token = _safe_get_secret("GITHUB_TOKEN") or _safe_get_secret("GH_TOKEN")
            target_repo = _safe_get_secret("GITHUB_REPO", "Xuyingz99/EZ-RISK") or "Xuyingz99/EZ-RISK"

            if gh_token:
                try:
                    from github import Github
                    repo = Github(gh_token).get_repo(target_repo)
                    contents = repo.get_contents("客户关系清单.xlsx")
                    return contents.decoded_content
                except Exception:
                    pass

            if local_mapping_path.exists():
                try:
                    return local_mapping_path.read_bytes()
                except Exception:
                    pass

            try:
                from github import Github
                repo = Github().get_repo(target_repo)
                contents = repo.get_contents("客户关系清单.xlsx")
                return contents.decoded_content
            except Exception:
                return None

        existing_bytes = _fetch_existing_mapping()
        if existing_bytes is not None:
            st.download_button(
                label="📥 下载现有客户关系清单 (备份)",
                data=existing_bytes,
                file_name="客户关系清单.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
        else:
            st.info("ℹ️ 暂未检测到现有清单文件，请直接上传新清单。")

        new_mapping_file = st.file_uploader("上传新清单（用于更新替换）", type=['xlsx'], label_visibility="collapsed")

        if new_mapping_file:
            if st.button("☁️ 确认并云端同步", use_container_width=True):
                with st.spinner("校验并同步中..."):
                    try:
                        import io
                        content_bytes = new_mapping_file.getvalue()
                        df_total = pd.read_excel(io.BytesIO(content_bytes), sheet_name='总')
                        df_internal = pd.read_excel(io.BytesIO(content_bytes), sheet_name='内部')
                        if '客户名称' not in df_total.columns or '客户所属集团' not in df_total.columns:
                            st.error("❌ 拦截：【总】表缺少关键列！")
                        elif '客户名称' not in df_internal.columns or '所属专业化公司' not in df_internal.columns:
                            st.error("❌ 拦截：【内部】表缺少关键列！")
                        else:
                            file_path = "客户关系清单.xlsx"
                            local_mapping_path = Path(__file__).parent / file_path
                            try:
                                local_mapping_path.write_bytes(content_bytes)
                            except Exception:
                                pass
                            _fetch_existing_mapping.clear()

                            gh_token = _safe_get_secret("GITHUB_TOKEN") or _safe_get_secret("GH_TOKEN")
                            target_repo = _safe_get_secret("GITHUB_REPO", "Xuyingz99/EZ-RISK") or "Xuyingz99/EZ-RISK"

                            if not gh_token:
                                st.warning(
                                    "⚠️ 新清单已在当前运行实例中即时生效！\n\n"
                                    "但检测到当前未配置 `GITHUB_TOKEN`，容器重启后会恢复为仓库原文件。"
                                    "如需永久同步写回 GitHub 仓库，请在 Streamlit Cloud 后台 "
                                    "**App settings → Secrets** 中添加：\n"
                                    '`GITHUB_TOKEN = "ghp_你的GitHub个人访问令牌"`'
                                )
                            else:
                                from github import Github, GithubException
                                g = Github(gh_token)
                                repo = g.get_repo(target_repo)
                                existing_contents = None
                                try:
                                    existing_contents = repo.get_contents(file_path, ref="main")
                                except GithubException as ge:
                                    if ge.status != 404:
                                        raise

                                if existing_contents is not None and existing_contents.decoded_content == content_bytes:
                                    st.info(
                                        "ℹ️ 上传的文件与 GitHub 云端现有《客户关系清单.xlsx》内容完全一致（字节无变化，"
                                        "GitHub 文件列表不会刷新修改时间）。如需测试热更新，请修改表格内任意内容保存后再上传。"
                                    )
                                else:
                                    if existing_contents is not None:
                                        res = repo.update_file(
                                            existing_contents.path,
                                            "Admin: 网页端在线热更新客户关系清单",
                                            content_bytes,
                                            existing_contents.sha,
                                            branch="main",
                                        )
                                    else:
                                        res = repo.create_file(
                                            file_path,
                                            "Admin: 网页端创建客户关系清单",
                                            content_bytes,
                                            branch="main",
                                        )

                                    commit_sha = res["commit"].sha[:7] if isinstance(res, dict) and "commit" in res else ""
                                    _fetch_existing_mapping.clear()
                                    sha_tip = f"（Commit: `{commit_sha}`）" if commit_sha else ""
                                    st.success(f"🎉 云端热更新成功{sha_tip}！网页即将自动刷新。")
                                    import time
                                    time.sleep(2)
                                    st.rerun()
                    except Exception as e:
                        st.error(f"❌ 更新失败: {str(e)}")
    elif pwd != "":
        st.error("❌ 密码错误")


# ==========================================
# 动森风格弹窗：终端使用统计（独立一级弹窗，需通行证解锁）
# ==========================================
@st.dialog("📊 终端使用统计")
def usage_stats_modal():
    card_bg = st.session_state.get("card_bg", "#FFFFFF")
    card_border = st.session_state.get("card_border", "#c4b89e")

    pwd = st.text_input("StatsAdmin", type="password", placeholder="请输入通行证以查看终端统计...", label_visibility="collapsed")
    admin_pwd = _safe_get_secret("ADMIN_PASSWORD", "xuyingzhe") or "xuyingzhe"

    if pwd == admin_pwd:
        st.success("✅ 身份验证通过")

        total_visits, usage_stats, _ = get_dashboard_stats(list(MODULE_LABELS.keys()))
        total_usage = sum(usage_stats.values())
        max_module_count = max(usage_stats.values()) if total_usage > 0 else 1

        rows_html = ""
        for k, label in MODULE_LABELS.items():
            cnt = usage_stats.get(k, 0)
            bar_pct = int(round(cnt / max_module_count * 100)) if cnt > 0 else 0
            rows_html += (
                f'<div style="background:rgba(255,255,255,0.75);padding:9px 12px;border-radius:12px;'
                f'border:1.5px solid {card_border};margin-bottom:8px;">'
                f'<div style="display:flex;justify-content:space-between;align-items:center;font-size:0.88rem;color:#604F43;">'
                f'<span style="font-weight:700;">{label}</span>'
                f'<span style="font-weight:800;color:var(--ac-green-dark);background:var(--ac-info-bg);'
                f'padding:2px 10px;border-radius:999px;border:1px solid {card_border};">{cnt} 次</span>'
                f'</div>'
                f'<div style="height:6px;background:rgba(196,184,158,0.28);border-radius:999px;margin-top:6px;overflow:hidden;">'
                f'<div style="width:{bar_pct}%;height:100%;background:var(--ac-green);border-radius:999px;"></div>'
                f'</div>'
                f'</div>'
            )

        st.markdown(
            f'<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-bottom:14px;">'
            f'<div style="background:{card_bg};padding:14px 16px;border-radius:20px;border:2.5px solid {card_border};'
            f'text-align:center;box-shadow:0 4px 10px rgba(107,92,67,0.08);">'
            f'<div style="font-size:0.82rem;font-weight:700;color:#725d42;margin-bottom:4px;">👣 累计访客浏览</div>'
            f'<div style="font-size:1.65rem;font-weight:900;color:var(--ac-green);line-height:1.2;">{total_visits}'
            f'<span style="font-size:0.82rem;font-weight:700;color:#725d42;margin-left:4px;">人次</span></div>'
            f'</div>'
            f'<div style="background:{card_bg};padding:14px 16px;border-radius:20px;border:2.5px solid {card_border};'
            f'text-align:center;box-shadow:0 4px 10px rgba(107,92,67,0.08);">'
            f'<div style="font-size:0.82rem;font-weight:700;color:#725d42;margin-bottom:4px;">⚡ 累计业务处理</div>'
            f'<div style="font-size:1.65rem;font-weight:900;color:var(--ac-green);line-height:1.2;">{total_usage}'
            f'<span style="font-size:0.82rem;font-weight:700;color:#725d42;margin-left:4px;">次</span></div>'
            f'</div>'
            f'</div>'
            f'<div style="background:{card_bg};padding:14px 16px 8px 16px;border-radius:22px;border:2.5px solid {card_border};'
            f'box-shadow:0 4px 10px rgba(107,92,67,0.08);">'
            f'<div style="font-size:0.88rem;font-weight:800;color:#725d42;margin-bottom:10px;">📂 各风控模块调用明细</div>'
            f'{rows_html}'
            f'</div>'
            f'<div style="text-align:right;font-size:0.76rem;color:#8c7a65;margin-top:8px;padding-right:4px;">'
            f'自2026年12月17日起'
            f'</div>',
            unsafe_allow_html=True,
        )
    elif pwd != "":
        st.error("❌ 密码错误")

# ==========================================
# 动森风格弹窗：网页说明（极客工程架构与算子矩阵说明书）
# ==========================================
@st.dialog("📖 EZ-RISK · 架构设计与核心算子说明书", width="large")
def help_modal():
    card_bg = st.session_state.get("card_bg", "rgb(247, 243, 223)")
    card_border = st.session_state.get("card_border", "#c4b89e")

    pill_style = (
        f"display:inline-block;background:var(--ac-card);border:1.5px solid {card_border};"
        "border-radius:999px;padding:3px 11px;font-size:0.76rem;font-weight:700;"
        "font-family:'Nunito',Consolas,monospace;margin:3px 5px 3px 0;"
        "box-shadow:0 2px 4px rgba(107,92,67,0.06);"
    )
    sec_title_style = (
        "font-size:1.1rem;font-weight:900;color:var(--ac-green) !important;"
        "margin:22px 0 10px 0;display:flex;align-items:center;gap:6px;"
    )
    sub_card_style = (
        f"background:{card_bg};border:2px solid {card_border};border-radius:18px;"
        "padding:14px 16px;box-shadow:0 4px 10px rgba(107,92,67,0.07);"
    )

    html = (
        '<div style="font-size:0.9rem;color:var(--ac-text);line-height:1.65;">'
        # --- 顶部 Hero 定位卡片 ---
        f'<div style="background:var(--ac-info-bg);border:2.5px solid {card_border};border-radius:24px;padding:18px 22px;margin-bottom:16px;box-shadow:0 4px 12px rgba(107,92,67,0.08);">'
        '<div style="font-size:1.16rem;font-weight:900;color:var(--ac-green) !important;margin-bottom:6px;">🏝️ In-Memory Commodity Risk ETL &amp; OpenXML Document Compiler</div>'
        '<div style="font-size:0.88rem;line-height:1.7;">'
        '<b>Take It Easy (EZ-RISK)</b> 是一套面向大宗商品现货与基差贸易场景独立构建的<b>纯内存流式风控计算与公文编译引擎</b>。系统将非标 ERP 导出的异构脏表抽象为标准化的内存编译管线：<code>Adaptive Header Parser → Dual-Hash Entity Resolver → Vectorized Domain Operators → OpenXML / Grid Raster Compilers</code>，在<b>零磁盘落盘（Zero-Disk I/O）</b>前提下一键构建核算台账、分级催收报文与双端像素级锁定公文。'
        '</div>'
        '<div style="margin-top:10px;">'
        f'<b style="{pill_style}">Python 3.10+ · Streamlit 1.53</b>'
        f'<b style="{pill_style}">Pandas · NumPy · OpenPyXL</b>'
        f'<b style="{pill_style}">OpenXML AST/DOM (python-docx)</b>'
        f'<b style="{pill_style}">AST Safe Formula Eval + Matplotlib 350DPI</b>'
        f'<b style="{pill_style}">PyGithub Hot-Reload</b>'
        f'<b style="{pill_style}">Upstash Redis REST (2s Circuit-Breaker)</b>'
        f'<b style="{pill_style}">Headless Puppeteer Keep-Alive</b>'
        '</div>'
        '</div>'

        # --- 一、架构范式对比 ---
        f'<div style="{sec_title_style}">⚡ 一、架构定位：为什么通用 BI 与本地 VBA/PQ 无法收敛此类场景？</div>'
        '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;">'
        f'<div style="{sub_card_style}">'
        '<div style="font-weight:800;color:var(--ac-green-dark) !important;margin-bottom:4px;">📄 从“指标可视化”跨越到“公文级排版编译”</div>'
        '<div style="font-size:0.84rem;">BI 工具的终点是图表渲染，无法交付正式汇报文档。本引擎直接操纵底层 OpenXML 节点树，编译输出<b>含动态红字阈值高亮、跨行复合表头、正文纵向与 15 列附表横向分节混排</b>的出版级 <code>.docx</code> 与即时催收报文。</div>'
        '</div>'
        f'<div style="{sub_card_style}">'
        '<div style="font-weight:800;color:var(--ac-green-dark) !important;margin-bottom:4px;">🧠 非结构化语义解析与领域算子内聚</div>'
        '<div style="font-size:0.84rem;">将传统公式难以表达的复杂逻辑（如<b>自由备注文本正则状态机抽离、跨周断档向上非空回溯、<code>[1,49]</code> 吨至万吨动态量纲跃迁、盯市浮亏安全垫判定</b>）完全代码化封装，消除手工公式链断裂风险。</div>'
        '</div>'
        f'<div style="{sub_card_style}">'
        '<div style="font-weight:800;color:var(--ac-green-dark) !important;margin-bottom:4px;">🛡️ Ephemeral 瞬态内存沙箱（零落盘合规）</div>'
        '<div style="font-size:0.84rem;">全链路输入输出均驻留于内存 <code>io.BytesIO</code> 字节流缓冲区，无任何临时业务文件写入宿主磁盘；计算生命周期与单次会话严格绑定，从架构底层杜绝授信与客商敏感数据残留。</div>'
        '</div>'
        f'<div style="{sub_card_style}">'
        '<div style="font-weight:800;color:var(--ac-green-dark) !important;margin-bottom:4px;">🍃 高亲和度“动森”双主题 UI 状态机</div>'
        '<div style="font-size:0.84rem;">基于 CSS Custom Properties 动态注入<b>“🏝️ 狸克海岛 / 🌊 冲浪海滩”双色盘</b>，静态字体与矢量纹理经 <code>@st.cache_data</code> 内存驻留内联，以有机圆角与海岛交互反馈对冲高频风控作业的认知负荷。</div>'
        '</div>'
        '</div>'

        # --- 二、七大风控引擎能力与架构代差矩阵 ---
        f'<div style="{sec_title_style}">🧬 二、七大风控引擎能力与架构代差矩阵</div>'
        f'<div style="overflow-x:auto;border:2px solid {card_border};border-radius:16px;background:var(--ac-card);">'
        '<table style="width:100%;border-collapse:collapse;font-size:0.81rem;line-height:1.58;">'
        f'<tr style="background:var(--ac-info-bg);border-bottom:2px solid {card_border};">'
        '<th style="padding:10px 11px;text-align:left;width:16%;">业务模块</th>'
        '<th style="padding:10px 11px;text-align:left;width:23%;">核心业务职能</th>'
        '<th style="padding:10px 11px;text-align:left;width:39%;">工程优势与传统工具代差 (vs. BI / Power Query / VBA)</th>'
        '<th style="padding:10px 11px;text-align:left;width:22%;">标准化编译产物</th>'
        '</tr>'
        f'<tr style="border-bottom:1px solid {card_border};">'
        '<td style="padding:9px 11px;font-weight:800;">📈 初始保证金监控</td>'
        '<td style="padding:9px 11px;">双期保证金台账自动化对账、历史逾期归因继承、当期销账识别与长账龄挂账预警</td>'
        '<td style="padding:9px 11px;"><b>对比 <code>PQ / VLOOKUP</code> 静态表关联：</b>摆脱对固定文件名与规范表头的依赖，支持多格式日期盲传与前导空行自清洗；通过跨期主键集合差集运算，自动捕获传统单表透视无法感知的<b>“上期逾期、当期回清”隐性销账流</b>，并以 <code>180d / 365d</code> 双周期向量掩码分层锁定长期未决合同。</td>'
        '<td style="padding:9px 11px;">• 多页签条件染色台账 <code>.xlsx</code><br>• 分经营部标准催收报文<br>• 跨期销账与长账龄审计卡片</td>'
        '</tr>'
        f'<tr style="border-bottom:1px solid {card_border};background:rgba(249,246,237,0.45);">'
        '<td style="padding:9px 11px;font-weight:800;">📉 追加保证金监控</td>'
        '<td style="padding:9px 11px;">存续合同追保敞口清洗、涨跌价风险分类聚合及总部/大区双视角决策简报生成</td>'
        '<td style="padding:9px 11px;"><b>对比 <code>BI</code> 固定看板与硬编码模板：</b>内置<b>组织维度基数感知路由</b>——无需人工切换模板，系统依据有效大区基数自动在“总部全局汇总”与“单大区经营部下钻”两套报告拓扑间动态切换；支持 <code>[1, 49]</code> 吨至万吨动态量纲跃迁，并逐格无损克隆源表视觉样式。</td>'
        '<td style="padding:9px 11px;">• 含内嵌报告页的追保台账 <code>.xlsx</code><br>• 业务单位与分客户风险双栏简报</td>'
        '</tr>'
        f'<tr style="border-bottom:1px solid {card_border};">'
        '<td style="padding:9px 11px;font-weight:800;">⏱️ 逾期销售履约中枢</td>'
        '<td style="padding:9px 11px;">多源异构逾期提货数据归并、客商集团股权穿透归类及多维风险评级周报编译</td>'
        '<td style="padding:9px 11px;"><b>对比 <code>Power Query</code> 刚性 Schema 约束：</b>突破传统 ETL 要求多表列结构严格一致的限制，单次挂载内存句柄即可混合盲传分批次（<code>I~VI</code> 期）与一次性异构台账；基于 <code>mtime</code> 热更新缓存驱动<b>全半角括号双哈希归一化匹配</b>消除战略客商漏配，并通过底层 OpenXML 编译<b>单文档正文竖排 + 15 列宽表横排</b>分节公文。</td>'
        '<td style="padding:9px 11px;">• 双色溯源合并监控台账 <code>.xlsx</code><br>• 分级催收通报报文<br>• 横竖分节混排正式周报 <code>.docx</code></td>'
        '</tr>'
        f'<tr style="border-bottom:1px solid {card_border};background:rgba(249,246,237,0.45);">'
        '<td style="padding:9px 11px;font-weight:800;">🛒 逾期采购与盯市评估</td>'
        '<td style="padding:9px 11px;">多表采购日报幂等对齐、特殊港口组织重映射及违约涨价风险敞口压力测试</td>'
        '<td style="padding:9px 11px;"><b>对比静态汇总表与手工盈亏测算：</b>采用 9 维业务复合主键消除多源冗余，自动剥离重映射港口平台组织；内嵌 <b>Mark-to-Market (<code>MTM</code>) 盯市算子</b>，实时联动现货市价与合同单价向量化测算违约浮亏，在合同级与供应商级双重判定已收保证金安全垫覆盖率。</td>'
        '<td style="padding:9px 11px;">• 25 列标准化采购监控台账 <code>.xlsx</code><br>• 网页即时风险通报摘要<br>• 含 16 列定宽风险矩阵的 <code>.docx</code> 报告</td>'
        '</tr>'
        f'<tr style="border-bottom:1px solid {card_border};">'
        '<td style="padding:9px 11px;font-weight:800;">📊 信用风险管理日报</td>'
        '<td style="padding:9px 11px;">战略客户跨品种线逾期提炼、外部授信限额及专项额度监控表高保真分发</td>'
        '<td style="padding:9px 11px;"><b>对比本地 <code>VBA</code> 强绑定 Windows Office：</b>直接解析跨行合并单元格拓扑区间与底纹特征生成三品种线标准公文；构建<b>跨操作系统双轨渲染引擎</b>——Windows 走隔离态 <code>DispatchEx</code> COM 原生导 PDF，Linux 云端自动降级为<b>双工作簿并发挂载 + Python <code>ast</code> 语法树安全公式自求值 + <code>350 DPI</code> 物理网格栅格化</b>，彻底解除服务端 Office 依赖。</td>'
        '<td style="padding:9px 11px;">• 三品种线分级预警预览卡<br>• 标准公文格式日报 <code>.docx</code><br>• 授信限额监控 PDF / 高清长图</td>'
        '</tr>'
        f'<tr style="border-bottom:1px solid {card_border};background:rgba(249,246,237,0.45);">'
        '<td style="padding:9px 11px;font-weight:800;">📋 预付款全景与台账续写</td>'
        '<td style="padding:9px 11px;">多品种预付周报合并、保证金/货款性质分流及历史周度时间序列自动续写</td>'
        '<td style="padding:9px 11px;"><b>对比人工维护历史底表与公式拖拽：</b>支持双行复合表头自适应评分对齐并动态注入 <code>SUBTOTAL</code> 聚合公式；按业务性质自动拆解政策性保证金与货款子表，通过<b>时间序列首空行探针</b>在历史汇总表中原子追加当期快照，闭环完成跨周环比联算。</td>'
        '<td style="padding:9px 11px;">• 合并主表与性质分流子表 <code>.xlsx</code><br>• 自动续写当期快照的历史汇总 <code>.xlsx</code><br>• 标准公文预付周报 <code>.docx</code></td>'
        '</tr>'
        '<tr>'
        '<td style="padding:9px 11px;font-weight:800;">📝 逾期赊销周报引擎</td>'
        '<td style="padding:9px 11px;">日报、逾期汇总与历史台账三表联动核算、非结构化催收备注解析与同环比复盘</td>'
        '<td style="padding:9px 11px;"><b>对比 <code>BI</code> 止步图表与传统公式无法解析自由文本：</b>单次反序列化跨 4 阶段共享工作簿句柄；通过<b>多模式正则状态机</b>直接从非结构化业务备注中抽离实际逾期、历史曾逾期及回清节点；针对节假日台账断档设计<b>时间序列“向上动态追溯”算法</b>自动回补有效基期，配合 <code>&lt;w:tcW&gt;</code> 物理列宽锁输出 MS Word 与 WPS 双端零坍塌的复合表头周报。</td>'
        '<td style="padding:9px 11px;">• 三对比页签自动回填的汇总 <code>.xlsx</code><br>• 含双层跨列合并表头与年度十大逾期客商榜的 <code>.docx</code> 周报</td>'
        '</tr>'
        '</table>'
        '</div>'

        # --- 三、四大底层硬核工程突破 ---
        f'<div style="{sec_title_style}">🔬 三、核心工程突破（Hardcore Engineering Deep-Dive）</div>'
        '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;">'
        f'<div style="{sub_card_style}">'
        '<div style="font-weight:800;color:var(--ac-green-dark) !important;margin-bottom:4px;">1️⃣ OpenXML 三重物理宽度锁（MS Word &amp; WPS 零坍塌）</div>'
        '<div style="font-size:0.83rem;">直接操纵底层 <code>lxml</code> 节点树：清理冗余属性并同步写入 <code>&lt;w:tblLayout w:type="fixed"/&gt;</code>、按 <code>1cm ≈ 567 dxa</code> 重建全局 <code>&lt;w:tblGrid&gt;</code>，并对合并后每一单元格强制注入 WPS 引擎严格依赖的 <code>&lt;w:tcW w:type="dxa"/&gt;</code> 与 <code>&lt;w:tblHeader/&gt;</code> 跨页表头锁。</div>'
        '</div>'
        f'<div style="{sub_card_style}">'
        '<div style="font-weight:800;color:var(--ac-green-dark) !important;margin-bottom:4px;">2️⃣ 基于 AST 抽象语法树的安全公式自求值渲染</div>'
        '<div style="font-size:0.83rem;">彻底摒弃存在代码注入风险的裸 <code>eval()</code>，在展开 Excel <code>IFERROR / SUM / SUBTOTAL / ROW()</code> 区间引用后，通过 Python <code>ast.parse</code> 构建纯算术语法树求值器（仅白名单放行数值常量与四则运算节点，原生支持科学计数法与零除容错），配合 <code>lru_cache</code> 字体度量绘制高清网格图。</div>'
        '</div>'
        f'<div style="{sub_card_style}">'
        '<div style="font-weight:800;color:var(--ac-green-dark) !important;margin-bottom:4px;">3️⃣ 隐形空白清洗与 mtime 驱动的双哈希实体缓存</div>'
        '<div style="font-size:0.83rem;">针对 ERP 导出混杂的 <code>U+3000</code> 全角空格与 <code>U+00A0</code> 不间断空格统一正则剥离；以 <code>(filepath, os.path.getmtime)</code> 为键构建原始客商名与全半角括号归一化双哈希缓存——日常匹配 <code>0 ms</code> 内存直出，热更新写盘后因 <code>mtime</code> 跃迁自动穿透刷新。</div>'
        '</div>'
        f'<div style="{sub_card_style}">'
        '<div style="font-weight:800;color:var(--ac-green-dark) !important;margin-bottom:4px;">4️⃣ 隔离态 COM 进程管理与单遍句柄复用</div>'
        '<div style="font-size:0.83rem;">Windows 本地 PDF 导出采用 <code>DispatchEx</code> 独立进程实例配合 <code>CoInitialize / try-finally</code> 确定性回收，绝不干扰宿主已打开的办公文档；多文件上传链路复用单次 <code>ExcelFile / Workbook</code> 内存句柄，大幅压缩 ZIP/XML 重复解压开销。</div>'
        '</div>'
        '</div>'

        # --- 四、零成本 Serverless 云原生闭环架构 ---
        f'<div style="{sec_title_style}">☁️ 四、零运维成本的 Serverless 云原生生产架构</div>'
        f'<div style="{sub_card_style}">'
        '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;font-size:0.83rem;">'
        '<div><b>⚡ 状态与静态缓存层：</b><code>session_state</code> 维护跨 Rerun 结果快照；静态字体与矢量图经 <code>@st.cache_data</code> 进程级单次编码驻留内存，零重复磁盘读取、零外部 CDN 耦合。</div>'
        '<div><b>🔄 主数据热更新层：</b>管理端直连 GitHub REST API 实现《客户关系清单》Schema 校验、字节幂等比对、<code>main</code> 分支原子提交、60s TTL 缓存即时失效及本地文件三级回退兜底。</div>'
        '<div><b>📊 熔断式无状态遥测：</b>独立封装 Upstash Redis REST 客户端（<code>POST /incr</code> &amp; <code>GET /mget</code> 单次批量拉取），内置 <b>2s 硬超时熔断与本地会话静默降级</b>，任何网络异常均不阻塞核心风控计算。</div>'
        '<div><b>🤖 无头浏览器保活守护：</b>GitHub Actions 每小时双半点调度 Headless Puppeteer（配齐低内存防崩参数与动态时间戳缓存击穿），自动探测并物理点击唤醒休眠容器。</div>'
        '</div>'
        '</div>'

        '<div style="text-align:right;font-weight:800;margin-top:16px;font-size:0.84rem;opacity:0.75;">Designed &amp; Engineered by Xuyingzhe</div>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


# 主界面逻辑
# ==========================================

def _extract_date_from_filename(fname):
    """从文件名中提取日期，返回 datetime.date 或 None。
    支持格式：YYYY.M.D, YYYY-MM-DD, YYYYMMDD, M.D, MM.DD, MMDD（自动补当年）"""
    import re as _re
    today = datetime.now().date()
    candidates = []

    # YYYYMMDD（8位数字）
    for m in _re.finditer(r'(\d{4})(\d{2})(\d{2})', fname):
        try:
            d = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3))).date()
            candidates.append(d)
        except ValueError:
            pass

    # YYYY.M.D / YYYY-MM-DD / YYYY/MM/DD
    for m in _re.finditer(r'(\d{4})[.\-/:](\d{1,2})[.\-/:](\d{1,2})', fname):
        try:
            d = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3))).date()
            candidates.append(d)
        except ValueError:
            pass

    # M.D / MM.DD / M-DD 等（无年份，自动补当年）
    for m in _re.finditer(r'(?<!\d)(\d{1,2})[.\-/:](\d{1,2})(?!\d)', fname):
        try:
            d = datetime(today.year, int(m.group(1)), int(m.group(2))).date()
            candidates.append(d)
        except ValueError:
            pass

    # MMDD（4位数字，非8位年份的一部分）
    for m in _re.finditer(r'(?<!\d)(\d{2})(\d{2})(?!\d)', fname):
        # 排除已匹配过的 YYYYMMDD
        start, end = m.start(), m.end()
        if any(cm.start() <= start and end <= cm.end() for cm in
               _re.finditer(r'\d{8}', fname)):
            continue
        try:
            d = datetime(today.year, int(m.group(1)), int(m.group(2))).date()
            candidates.append(d)
        except ValueError:
            pass

    if not candidates:
        return None
    # 返回距离 today 最近的日期
    return min(candidates, key=lambda d: abs((d - today).days))


def _classify_init_margin_files(files):
    """给定恰好2个文件，返回 (today_file, prev_file) 或 (None, None)"""
    if len(files) != 2:
        return None, None

    f1, f2 = files[0], files[1]
    n1, n2 = f1.name, f2.name
    today = datetime.now().date()

    d1 = _extract_date_from_filename(n1)
    d2 = _extract_date_from_filename(n2)

    has_ws1 = 'wsbzjqkb' in n1.lower()
    has_ws2 = 'wsbzjqkb' in n2.lower()

    # 根据日期比较，返回 (更近的, 更远的) 或 None
    def _resolve_by_date():
        if d1 is None and d2 is None:
            return None
        if d1 is None:
            return (f2, f1) if d2 == today else None
        if d2 is None:
            return (f1, f2) if d1 == today else None
        dist1 = abs((d1 - today).days)
        dist2 = abs((d2 - today).days)
        if dist1 < dist2:
            return (f1, f2)
        elif dist2 < dist1:
            return (f2, f1)
        return None  # 同一天，无法区分

    # Rule 1: 日期优先
    result = _resolve_by_date()
    if result is not None:
        return result

    # Rule 2: WSBZJQKB 优先
    if has_ws1 and not has_ws2:
        return (f1, f2)
    if has_ws2 and not has_ws1:
        return (f2, f1)

    # Rule 3: 日期有无兜底确认
    # 3a: 一个有非今日日期，一个无日期 → 有日期的为对照，无日期的为今日
    # 3b: 一个有今日日期，一个无日期 → 有日期的为今日，无日期的为对照
    if d1 is not None and d2 is None:
        if d1 == today:
            return (f1, f2)   # f1有今日日期→今日
        else:
            return (f2, f1)   # f1有非今日日期→对照
    if d2 is not None and d1 is None:
        if d2 == today:
            return (f2, f1)   # f2有今日日期→今日
        else:
            return (f1, f2)   # f2有非今日日期→对照

    # 三规则均无法区分
    return None, None


def _render_winter_snowfall(snow_enabled: bool, current_theme: str) -> None:
    """挂载零侵入冬日轻霜与飘雪引擎（7.5s 待机触发 / 四角非对称冰晶 / 父窗口原生作用域执行）"""
    mode = "auto" if snow_enabled else "off"
    theme_tone = "warm" if "狸克海岛" in current_theme else "cool"

    components.html(
        f"""
        <script>
        (function() {{
            const parentWin = window.parent;
            const parentDoc = parentWin.document;
            if (!parentDoc || !parentDoc.body || !parentDoc.head) return;

            // 写入 15 分钟同浏览器会话防抖 Cookie，避免调缩放/刷新页面或热重载重复计入访客数
            try {{
                const secureFlag = parentWin.location && parentWin.location.protocol === "https:" ? "; Secure" : "";
                parentDoc.cookie = "ezrisk_vsession=1; max-age=900; path=/; SameSite=Lax" + secureFlag;
            }} catch (e) {{}}

            const NEXT_CFG = {{
                mode: "{mode}",
                theme: "{theme_tone}",
                idleMs: 7500
            }};

            // 若存在旧版引擎实例，先安全销毁再挂载新版 V3
            if (parentWin.__EZRISK_SNOW_VERSION__ !== 3) {{
                if (parentWin.__EZRISK_SNOW__ && typeof parentWin.__EZRISK_SNOW__.destroy === "function") {{
                    parentWin.__EZRISK_SNOW__.destroy();
                }}
                const oldScript = parentDoc.getElementById("ezrisk-snow-engine-script");
                if (oldScript) oldScript.remove();

                const engineScript = parentDoc.createElement("script");
                engineScript.id = "ezrisk-snow-engine-script";
                engineScript.textContent = `
                (function() {{
                    const win = window;
                    const doc = document;
                    win.__EZRISK_SNOW_VERSION__ = 3;

                    const FROST_ID = "ezrisk-snow-vignette";
                    const CANVAS_ID = "ezrisk-snow-canvas";
                    const svgShadow = "filter:drop-shadow(0 0 4px rgba(100,172,220,0.42));";

                    // 四角独立非对称冰晶几何构图（尺寸错落、疏密有致，拒绝呆板镜像）
                    const svgTL = '<svg viewBox="0 0 136 102" width="136" height="102" xmlns="http://www.w3.org/2000/svg" style="opacity:0.58;' + svgShadow + '">'
                        + '<g stroke="rgba(255,255,255,0.92)" stroke-width="1.6" stroke-linecap="round" fill="none">'
                        + '<path d="M2,3 L112,16 M28,6 L49,24 M64,11 L82,27 M2,3 L14,76 M6,26 L24,42"/>'
                        + '<path d="M3,3 L58,46 M24,20 L42,13 M24,20 L17,36" stroke="rgba(175,222,248,0.82)" stroke-width="1.25"/>'
                        + '<circle cx="58" cy="46" r="1.9" fill="rgba(255,255,255,0.9)"/>'
                        + '<circle cx="112" cy="16" r="1.6" fill="rgba(220,244,255,0.88)"/>'
                        + '</g></svg>';

                    const svgTR = '<svg viewBox="0 0 106 124" width="106" height="124" xmlns="http://www.w3.org/2000/svg" style="opacity:0.50;' + svgShadow + '">'
                        + '<g stroke="rgba(255,255,255,0.9)" stroke-width="1.5" stroke-linecap="round" fill="none">'
                        + '<path d="M103,3 L34,14 M76,7 L60,22 M103,3 L91,106 M98,38 L80,56 M94,72 L79,88"/>'
                        + '<path d="M80,24 L64,40 M72,22 L72,42 M63,32 L81,32" stroke="rgba(182,226,250,0.85)" stroke-width="1.2"/>'
                        + '<circle cx="34" cy="14" r="1.6" fill="rgba(225,245,255,0.88)"/>'
                        + '</g></svg>';

                    const svgBL = '<svg viewBox="0 0 94 86" width="94" height="86" xmlns="http://www.w3.org/2000/svg" style="opacity:0.46;' + svgShadow + '">'
                        + '<g stroke="rgba(255,255,255,0.88)" stroke-width="1.45" stroke-linecap="round" fill="none">'
                        + '<path d="M2,84 Q24,56 54,48 M18,67 L14,49 M33,57 L46,66"/>'
                        + '<path d="M2,84 L74,76 M36,80 L52,69" stroke="rgba(176,222,248,0.78)" stroke-width="1.2"/>'
                        + '</g></svg>';

                    const svgBR = '<svg viewBox="0 0 124 96" width="124" height="96" xmlns="http://www.w3.org/2000/svg" style="opacity:0.54;' + svgShadow + '">'
                        + '<g stroke="rgba(255,255,255,0.9)" stroke-width="1.55" stroke-linecap="round" fill="none">'
                        + '<path d="M122,93 L24,81 M86,89 L66,73 M52,84 L38,72 M122,93 L111,26 M117,62 L101,47"/>'
                        + '<path d="M121,92 L74,54 M96,72 L99,56" stroke="rgba(175,222,248,0.8)" stroke-width="1.2"/>'
                        + '<circle cx="74" cy="54" r="1.8" fill="rgba(255,255,255,0.88)"/>'
                        + '<circle cx="92" cy="36" r="1.4" fill="rgba(220,244,255,0.8)"/>'
                        + '</g></svg>';

                    let frost = doc.getElementById(FROST_ID);
                    if (!frost) {{
                        frost = doc.createElement("div");
                        frost.id = FROST_ID;
                        Object.assign(frost.style, {{
                            position: "fixed",
                            inset: "0",
                            width: "100vw",
                            height: "100vh",
                            pointerEvents: "none",
                            zIndex: "9989",
                            opacity: "0",
                            transition: "opacity 1.0s ease"
                        }});
                        doc.body.appendChild(frost);
                    }}
                    frost.innerHTML =
                        '<div style="position:absolute;top:0;left:0;">' + svgTL + '</div>'
                        + '<div style="position:absolute;top:0;right:0;">' + svgTR + '</div>'
                        + '<div style="position:absolute;bottom:0;left:0;">' + svgBL + '</div>'
                        + '<div style="position:absolute;bottom:0;right:0;">' + svgBR + '</div>';

                    let canvas = doc.getElementById(CANVAS_ID);
                    if (!canvas) {{
                        canvas = doc.createElement("canvas");
                        canvas.id = CANVAS_ID;
                        Object.assign(canvas.style, {{
                            position: "fixed",
                            inset: "0",
                            width: "100vw",
                            height: "100vh",
                            pointerEvents: "none",
                            zIndex: "9990",
                            opacity: "0",
                            transition: "opacity 1.0s ease"
                        }});
                        doc.body.appendChild(canvas);
                    }}

                    const ctx = canvas.getContext("2d");
                    let width = 0, height = 0, dpr = 1;
                    let flakes = [];
                    let rafId = null;
                    let idleTimer = null;
                    let fadeOutTimer = null;
                    let active = false;
                    let cfg = {{ mode: "auto", theme: "warm", idleMs: 7500 }};

                    function applyFrostStyle() {{
                        // 收窄结冰边缘面积（中心 68% 完全清透）并调淡冰霜浓度，保持克制通透
                        if (cfg.theme === "warm") {{
                            frost.style.background =
                                "radial-gradient(ellipse at center, transparent 68%, rgba(176, 222, 246, 0.09) 86%, rgba(112, 182, 228, 0.23) 100%)";
                            frost.style.boxShadow =
                                "inset 0 0 54px 10px rgba(125, 192, 234, 0.23), inset 0 0 18px 3px rgba(236, 249, 255, 0.60)";
                        }} else {{
                            frost.style.background =
                                "radial-gradient(ellipse at center, transparent 68%, rgba(165, 216, 245, 0.11) 86%, rgba(96, 170, 222, 0.26) 100%)";
                            frost.style.boxShadow =
                                "inset 0 0 58px 11px rgba(110, 182, 230, 0.26), inset 0 0 20px 4px rgba(238, 250, 255, 0.65)";
                        }}
                    }}

                    function resize() {{
                        dpr = Math.min(win.devicePixelRatio || 1, 2);
                        width = win.innerWidth || 1280;
                        height = win.innerHeight || 800;
                        canvas.width = Math.floor(width * dpr);
                        canvas.height = Math.floor(height * dpr);
                        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
                    }}

                    function createFlake(randomY) {{
                        const r = Math.random();
                        const layer = r < 0.38 ? 0 : (r < 0.78 ? 1 : 2);
                        const radius = layer === 0 ? (1.9 + Math.random() * 1.5)
                                     : layer === 1 ? (3.3 + Math.random() * 2.2)
                                     : (6.5 + Math.random() * 3.4);
                        return {{
                            layer: layer,
                            x: Math.random() * width,
                            y: randomY ? Math.random() * height : -20,
                            r: radius,
                            vy: layer === 0 ? (0.52 + Math.random() * 0.42)
                              : layer === 1 ? (0.88 + Math.random() * 0.65)
                              : (1.2 + Math.random() * 0.8),
                            swayAmp: layer === 0 ? 0.28 : (layer === 1 ? 0.62 : 0.95),
                            swayFreq: 0.01 + Math.random() * 0.013,
                            phase: Math.random() * Math.PI * 2,
                            angle: Math.random() * Math.PI * 2,
                            spin: (Math.random() - 0.5) * 0.018,
                            alpha: layer === 0 ? (0.68 + Math.random() * 0.2)
                                 : layer === 1 ? (0.82 + Math.random() * 0.14)
                                 : (0.88 + Math.random() * 0.1)
                        }};
                    }}

                    function initFlakes() {{
                        flakes = [];
                        for (let i = 0; i < 62; i++) {{
                            flakes.push(createFlake(true));
                        }}
                    }}

                    function buildCrystalPath(radius) {{
                        for (let i = 0; i < 6; i++) {{
                            const theta = (Math.PI / 3) * i;
                            const cos = Math.cos(theta);
                            const sin = Math.sin(theta);
                            ctx.moveTo(0, 0);
                            ctx.lineTo(cos * radius, sin * radius);
                            const b1x = cos * radius * 0.52, b1y = sin * radius * 0.52;
                            const b1Len = radius * 0.32;
                            ctx.moveTo(b1x, b1y);
                            ctx.lineTo(b1x + Math.cos(theta + 0.58) * b1Len, b1y + Math.sin(theta + 0.58) * b1Len);
                            ctx.moveTo(b1x, b1y);
                            ctx.lineTo(b1x + Math.cos(theta - 0.58) * b1Len, b1y + Math.sin(theta - 0.58) * b1Len);
                            const b2x = cos * radius * 0.78, b2y = sin * radius * 0.78;
                            const b2Len = radius * 0.18;
                            ctx.moveTo(b2x, b2y);
                            ctx.lineTo(b2x + Math.cos(theta + 0.58) * b2Len, b2y + Math.sin(theta + 0.58) * b2Len);
                            ctx.moveTo(b2x, b2y);
                            ctx.lineTo(b2x + Math.cos(theta - 0.58) * b2Len, b2y + Math.sin(theta - 0.58) * b2Len);
                        }}
                    }}

                    function drawCrystal(x, y, radius, angle) {{
                        ctx.save();
                        ctx.translate(x, y);
                        ctx.rotate(angle);
                        ctx.beginPath();
                        buildCrystalPath(radius);
                        ctx.strokeStyle = "rgba(96, 170, 220, 0.78)";
                        ctx.lineWidth = 2.4;
                        ctx.lineCap = "round";
                        ctx.stroke();
                        ctx.beginPath();
                        buildCrystalPath(radius);
                        ctx.strokeStyle = "rgba(255, 255, 255, 0.98)";
                        ctx.lineWidth = 1.25;
                        ctx.lineCap = "round";
                        ctx.stroke();
                        ctx.restore();
                    }}

                    function drawOrb(x, y, radius) {{
                        const grad = ctx.createRadialGradient(x - radius * 0.25, y - radius * 0.25, radius * 0.1, x, y, radius);
                        grad.addColorStop(0, "rgba(255, 255, 255, 1)");
                        grad.addColorStop(0.7, "rgba(234, 247, 255, 0.95)");
                        grad.addColorStop(1, "rgba(142, 200, 238, 0.84)");
                        ctx.fillStyle = grad;
                        ctx.beginPath();
                        ctx.arc(x, y, radius, 0, Math.PI * 2);
                        ctx.fill();
                    }}

                    function tick() {{
                        if (!active || doc.hidden) {{
                            rafId = null;
                            return;
                        }}
                        ctx.clearRect(0, 0, width, height);

                        for (let i = 0; i < flakes.length; i++) {{
                            const f = flakes[i];
                            f.phase += f.swayFreq;
                            f.x += Math.sin(f.phase) * f.swayAmp;
                            f.y += f.vy;
                            f.angle += f.spin;

                            if (f.y > height + 22) {{
                                flakes[i] = createFlake(false);
                                continue;
                            }}
                            if (f.x < -22) f.x = width + 20;
                            if (f.x > width + 22) f.x = -20;

                            ctx.save();
                            ctx.globalAlpha = f.alpha;
                            ctx.shadowColor = "rgba(72, 150, 206, 0.58)";
                            ctx.shadowBlur = f.layer === 0 ? 4 : 7;
                            if (f.layer === 2) {{
                                drawCrystal(f.x, f.y, f.r, f.angle);
                            }} else {{
                                drawOrb(f.x, f.y, f.r);
                            }}
                            ctx.restore();
                        }}
                        rafId = win.requestAnimationFrame(tick);
                    }}

                    function startSnow() {{
                        if (fadeOutTimer) {{
                            win.clearTimeout(fadeOutTimer);
                            fadeOutTimer = null;
                        }}
                        active = true;
                        if (width === 0 || height === 0) resize();
                        if (!flakes.length) initFlakes();
                        canvas.style.transition = "opacity 1.0s ease";
                        frost.style.transition = "opacity 1.0s ease";
                        canvas.style.opacity = "1";
                        frost.style.opacity = "1";
                        if (rafId) {{
                            win.cancelAnimationFrame(rafId);
                            rafId = null;
                        }}
                        rafId = win.requestAnimationFrame(tick);
                    }}

                    function stopSnow(immediate) {{
                        active = false;
                        canvas.style.transition = immediate ? "opacity 0.2s ease" : "opacity 0.45s ease";
                        frost.style.transition = immediate ? "opacity 0.2s ease" : "opacity 0.45s ease";
                        canvas.style.opacity = "0";
                        frost.style.opacity = "0";
                        if (fadeOutTimer) win.clearTimeout(fadeOutTimer);
                        fadeOutTimer = win.setTimeout(function() {{
                            if (!active) {{
                                if (rafId) {{
                                    win.cancelAnimationFrame(rafId);
                                    rafId = null;
                                }}
                                ctx.clearRect(0, 0, width, height);
                            }}
                        }}, immediate ? 210 : 460);
                    }}

                    function scheduleIdle() {{
                        if (idleTimer) win.clearTimeout(idleTimer);
                        if (cfg.mode !== "auto") return;
                        idleTimer = win.setTimeout(function() {{
                            if (cfg.mode === "auto" && !doc.hidden) {{
                                startSnow();
                            }}
                        }}, cfg.idleMs);
                    }}

                    function onUserActivity() {{
                        if (cfg.mode !== "auto") return;
                        if (active) stopSnow(false);
                        scheduleIdle();
                    }}

                    function onVisibilityChange() {{
                        if (doc.hidden) {{
                            if (rafId) {{
                                win.cancelAnimationFrame(rafId);
                                rafId = null;
                            }}
                        }} else if (active && !rafId) {{
                            rafId = win.requestAnimationFrame(tick);
                        }} else if (cfg.mode === "auto" && !active) {{
                            scheduleIdle();
                        }}
                    }}

                    function syncMode() {{
                        applyFrostStyle();
                        if (idleTimer) {{
                            win.clearTimeout(idleTimer);
                            idleTimer = null;
                        }}
                        if (cfg.mode === "off") {{
                            stopSnow(true);
                        }} else if (cfg.mode === "always") {{
                            startSnow();
                        }} else {{
                            stopSnow(false);
                            scheduleIdle();
                        }}
                    }}

                    const activityEvents = ["mousemove", "mousedown", "keydown", "wheel", "touchstart", "scroll"];
                    resize();
                    initFlakes();
                    win.addEventListener("resize", resize, {{ passive: true }});
                    activityEvents.forEach(function(evt) {{
                        win.addEventListener(evt, onUserActivity, {{ passive: true }});
                        doc.addEventListener(evt, onUserActivity, {{ passive: true }});
                    }});
                    doc.addEventListener("visibilitychange", onVisibilityChange);

                    win.__EZRISK_SNOW__ = {{
                        updateConfig: function(nextCfg) {{
                            const modeChanged = nextCfg.mode !== cfg.mode || nextCfg.idleMs !== cfg.idleMs;
                            cfg = Object.assign(cfg, nextCfg);
                            applyFrostStyle();
                            if (modeChanged) {{
                                syncMode();
                            }} else if (cfg.mode === "always" && !active) {{
                                startSnow();
                            }} else if (cfg.mode === "auto" && !active && !idleTimer) {{
                                scheduleIdle();
                            }}
                        }},
                        destroy: function() {{
                            active = false;
                            if (idleTimer) win.clearTimeout(idleTimer);
                            if (fadeOutTimer) win.clearTimeout(fadeOutTimer);
                            if (rafId) win.cancelAnimationFrame(rafId);
                            win.removeEventListener("resize", resize);
                            activityEvents.forEach(function(evt) {{
                                win.removeEventListener(evt, onUserActivity);
                                doc.removeEventListener(evt, onUserActivity);
                            }});
                            doc.removeEventListener("visibilitychange", onVisibilityChange);
                        }}
                    }};
                }})();
                `;
                parentDoc.head.appendChild(engineScript);
            }}

            if (parentWin.__EZRISK_SNOW__) {{
                parentWin.__EZRISK_SNOW__.updateConfig(NEXT_CFG);
            }}
        }})();
        </script>
        """,
        height=0,
    )


def main():
    # 根据当前主题设置卡片色板（供全局 inline style 使用）
    t = THEMES[st.session_state.current_theme]
    st.session_state.card_bg = t["--ac-card-bg"]
    st.session_state.card_border = t["--ac-card-border"]

    # 全局结果缓存：处理完成后存入 session_state，跨 rerun 保持状态
    # 仅当用户主动刷新浏览器或关闭标签页时清除
    if "module_results" not in st.session_state:
        st.session_state.module_results = {}

    # 单次会话访问计数（每次新打开页面仅统计一次，切换模块不重复累加）
    if "visit_tracked" not in st.session_state:
        st.session_state.visit_tracked = True
        track_page_visit()

    col_l, col_center, col_admin = st.columns([1, 6, 1])
    
    with col_center:
        st.markdown("""
            <div class="header-container" style="padding-bottom: 0rem; padding-top: 1rem;">
                <h1 class="main-title">Take It Easy</h1>
                <div class="sub-title">Crafted by Xuyingzhe</div>
            </div>
        """, unsafe_allow_html=True)

    with col_admin:
        st.markdown("<div style='margin-top: 30px;'></div>", unsafe_allow_html=True)
        with st.expander("⚙️ 设置", expanded=False):

            # --- 🎨 开放功能：主题切换 ---
            st.markdown("<div style='font-size:0.85rem; font-weight:bold; color:var(--ac-text); margin-bottom:8px;'>🎨 界面主题</div>", unsafe_allow_html=True)

            theme_keys = list(THEMES.keys())
            current_index = theme_keys.index(st.session_state.current_theme)

            selected_theme = st.selectbox(
                "选择主题",
                theme_keys,
                index=current_index,
                label_visibility="collapsed"
            )

            if selected_theme != st.session_state.current_theme:
                st.session_state.current_theme = selected_theme
                st.rerun()

            if "snow_enabled" not in st.session_state:
                st.session_state.snow_enabled = True

            selected_snow_enabled = st.checkbox(
                "❄️ 冬日待机飘雪",
                value=st.session_state.snow_enabled,
                key="snow_enabled_chk"
            )
            if selected_snow_enabled != st.session_state.snow_enabled:
                st.session_state.snow_enabled = selected_snow_enabled
                st.rerun()

            st.markdown("<hr style='margin: 10px 0; border: 1px solid #eaeaea;'>", unsafe_allow_html=True)

            # --- 🔒 私密功能：核心数据更新 ---
            # (已移除多余的文本标题，仅保留操作按钮，使界面更清爽)
            if st.button("数据更新管理", use_container_width=True):
                core_data_update_modal()

            if st.button("终端使用统计", use_container_width=True):
                usage_stats_modal()

            if st.button("网页说明", use_container_width=True):
                help_modal()

    col_space_l, col_center_main, col_space_r = st.columns([1, 6, 1])

    with col_center_main:
        st.markdown('<div class="greeting-text">有什么我能帮你的么？</div>', unsafe_allow_html=True)

        function_map = {
            "📈 初始保证金处理": "init_margin",
            "📉 追加保证金处理": "add_margin",
            "⏱️ 逾期销售处理": "overdue_sales",
            "🛒 逾期采购处理": "overdue_purchase",
            "📊 信用风险管理日报": "credit_report",
            "📋 预付款业务处理": "prepay",
            "📝 逾期赊销周报": "credit_sale"
        }

        mode = st.radio("选择功能", list(function_map.keys()), horizontal=True, label_visibility="collapsed")
        
        # --- 模块 1: 初始保证金处理 ---
        if mode == "📈 初始保证金处理":
            st.markdown("""
            <div class="info-box">
                <div class="info-title">⚠️ 注意事项</div>
                <div style="margin-left: 2px;">
                    <div>请同时上传今日与对照日两个报表文件</div>
                    <div style="margin-top: 4px;">系统将根据文件称呼标识自动区分今日与对照日报表</div>
                    <div style="margin-top: 4px;">原始表单 Sheet 名称必须包含 WSBZJQKB</div>
                    <div style="margin-top: 4px;">生成结果将包含清洗后的明细表及 A 类逾期汇总</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            # === 最上方：上传区 + 处理按钮 ===
            uploaded_files = st.file_uploader(
                "📂 上传【今日 + 对照日】报表（两个文件）",
                type=['xlsx'],
                accept_multiple_files=True,
                key="init_margin_upload"
            )

            if st.button("🚀 开始处理 / Analyze"):
                if not uploaded_files or len(uploaded_files) != 2:
                    st.warning("⚠️ 请上传恰好两个文件！")
                else:
                    current_file, prev_file = _classify_init_margin_files(uploaded_files)
                    if current_file is None:
                        st.error("❌ 无法自动区分今日与对照日报表。请确保文件名中包含日期（如 7.9、0709）或 WSBZJQKB 标识，修改后重新上传。")
                    else:
                        with st.spinner("正在进行数据比对与清洗，请稍候..."):
                            excel_data, report_logs = process_margin_deposit_logic(current_file, prev_file)

                            if excel_data:
                                track_module_usage("init_margin")
                                st.session_state.module_results["init_margin"] = {
                                    "excel_data": excel_data,
                                    "report_logs": report_logs,
                                    "today_file": current_file.name,
                                    "prev_file": prev_file.name,
                                }
                                st.rerun()
                            else:
                                st.session_state.module_results["init_margin"] = None
                                st.error("处理失败，请查看下方错误日志")
                                st.code(report_logs[-1])

            # === 中间 + 最下方：检查缓存 → 展示结果与下载按钮 ===
            cached = st.session_state.module_results.get("init_margin")
            if cached is not None:
                today_dt = datetime.now()
                custom_filename = f"{today_dt.month}.{today_dt.day}(未收保证金情况表)--沿海大区.xlsx"
                # 复用其他模块 st.success 绿色气泡配色
                st.markdown(f"""
                <div style="background: #d4edda; padding: 16px 22px; border-radius: 12px;
                            border: 2px solid #c3e6cb; margin-bottom: 12px;">
                    <div style="font-size: 1rem; font-weight: 700; color: #155724; margin-bottom: 6px;">
                        ✅ 处理完成！
                    </div>
                    <div style="font-size: 0.85rem; color: #155724; text-align: left;">
                        📌 自动识别：<b>{cached['today_file']}</b> → 今日报表 | <b>{cached['prev_file']}</b> → 对照日报表
                    </div>
                </div>
                """, unsafe_allow_html=True)

                st.download_button(
                    label=f"📥 下载处理后的报表 ({custom_filename})",
                    data=cached["excel_data"],
                    file_name=custom_filename,
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

                st.markdown("### 📢 生成的通报文案")
                for log in cached["report_logs"]:
                    if str(log).startswith("<div"):
                        st.markdown(log, unsafe_allow_html=True)
                    else:
                        st.markdown(f"""
                        <div style="background: {st.session_state.card_bg}; padding: 16px 22px; border-radius: 20px;
                                    border: 2.5px solid {st.session_state.card_border}; margin-bottom: 12px;
                                    box-shadow: 0 4px 10px rgba(107, 92, 67, 0.10);">
                            <span style="color: #725d42; font-weight: 500; line-height: 1.7;">{log}</span>
                        </div>
                        """, unsafe_allow_html=True)
                    
        # --- 模块 2: 追加保证金处理 ---
        elif mode == "📉 追加保证金处理":
            st.markdown("""
            <div class="info-box">
                <div class="info-title">⚠️ 注意事项</div>
                <div style="margin-left: 2px;">
                    <div>请务必上传"追加保证金填报表"</div>
                    <div style="margin-top: 4px;">系统将自动进行筛选、数据清洗，并智能判断报告层级（总部/大区）</div>
                    <div style="margin-top: 4px;">无需手动选择范围，系统将自动生成对应层级的专属定制报告</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            # === 最上方：上传区 + 处理按钮 ===
            uploaded_file = st.file_uploader("📂 上传【追加保证金填报表】", type=['xlsx'])

            if st.button("🚀 生成报告 / Generate Report"):
                if uploaded_file:
                    with st.spinner("正在智能判断报告层级并生成专属报告..."):
                        output_file, logs, report_a, report_b, max_date_str = process_additional_margin_logic(uploaded_file)

                        if output_file:
                            today_mmdd = datetime.now().strftime('%m%d')
                            dl_filename = f"追加保证金填报表{today_mmdd}-截至{max_date_str}数据.xlsx"
                            track_module_usage("add_margin")
                            st.session_state.module_results["add_margin"] = {
                                "output_file": output_file,
                                "report_a": report_a,
                                "report_b": report_b,
                                "dl_filename": dl_filename,
                            }
                            st.rerun()
                        else:
                            st.session_state.module_results["add_margin"] = None
                            st.error("处理失败")
                            for l in logs: st.write(l)
                else:
                    st.warning("⚠️ 请先上传文件！")

            # === 中间 + 最下方：检查缓存 → 展示结果与下载按钮 ===
            cached = st.session_state.module_results.get("add_margin")
            if cached is not None:
                st.success("✅ 报告生成完成！")
                st.download_button(
                    label=f"📥 下载定制报告 ({cached['dl_filename']})",
                    data=cached["output_file"],
                    file_name=cached["dl_filename"],
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
                c_a, c_b = st.columns(2)
                with c_a:
                    display_pretty_report("业务单位报告", cached["report_a"], bold_first_para=False)
                with c_b:
                    display_pretty_report("分客户报告", cached["report_b"], bold_first_para=False)

        # --- 模块 3: 逾期销售处理 ---
        elif mode == "⏱️ 逾期销售处理":
            st.markdown("""
            <div class="info-box">
                <div class="info-title">⚠️ 注意事项</div>
                <div style="margin-left: 2px;">
                    <div>请上传【逾期销售数据】文件（支持分批次和一次性混合上传，最多12个）</div>
                    <div style="margin-top: 4px;">系统将自动识别文件类型（分批次/一次性）、整合数据、计算逾期金额、匹配客户信息</div>
                    <div style="margin-top: 4px;">勾选复选框，可同时生成周报 Word 文档及催收提醒文本</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            need_report = st.checkbox("📝 需要生成【逾期销售周报】(Word格式)", value=False)

            # === 最上方：上传区 + 处理按钮 ===
            # 合并上传组件：一次性上传所有逾期销售文件，后端自动识别分批次/一次性
            uploaded_files = st.file_uploader("📂 上传【逾期销售数据】 [最多12个]", type=["xlsx", "xls"], accept_multiple_files=True, key="xs_upload")
            if uploaded_files and len(uploaded_files) > 12:
                st.warning("⚠️ 最多只能上传12个文件，超出的部分将被忽略。")
                uploaded_files = uploaded_files[:12]

            if st.button("🚀 开始处理逾期数据", key="btn_xs"):
                if not uploaded_files:
                    st.warning("⚠️ 请先上传数据文件！")
                else:
                    with st.spinner("正在智能识别文件类型并生成报告中..."):
                        excel_io, word_io, collection_text, logs = process_overdue_sales(uploaded_files, need_report)

                        if excel_io:
                            mmdd_str = datetime.now().strftime('%m%d')
                            yyyymmdd_str = datetime.now().strftime('%Y%m%d')
                            track_module_usage("overdue_sales")
                            st.session_state.module_results["overdue_sales"] = {
                                "excel_io": excel_io,
                                "word_io": word_io,
                                "collection_text": collection_text,
                                "mmdd_str": mmdd_str,
                                "yyyymmdd_str": yyyymmdd_str,
                                "has_word": need_report,
                            }
                            st.rerun()
                        else:
                            st.session_state.module_results["overdue_sales"] = None
                            st.error("❌ 处理失败，请检查文件格式是否符合要求。")

            # === 中间 + 最下方：检查缓存 → 展示结果与下载按钮 ===
            cached = st.session_state.module_results.get("overdue_sales")
            if cached is not None:
                st.success("✅ 逾期数据处理成功！")

                st.markdown("### 📥 下载结果文件")
                dl_col1, dl_col2 = st.columns(2)
                with dl_col1:
                    st.download_button(
                        label="📊 下载【逾期销售监控表】 (Excel)",
                        data=cached["excel_io"],
                        file_name=f"逾期销售监控表_{cached['mmdd_str']}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
                if cached["has_word"] and cached["word_io"]:
                    with dl_col2:
                        st.download_button(
                            label="📝 下载【逾期销售周报】 (Word)",
                            data=cached["word_io"],
                            file_name=f"逾期销售周报_{cached['yyyymmdd_str']}.docx",
                            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                            use_container_width=True
                        )
                if cached["collection_text"]:
                    st.markdown("### 📢 生成的通报文案")
                    display_pretty_report("💬 催收提醒预览", cached["collection_text"], bold_first_para=True)

        # --- 模块 4: 逾期采购处理 ---
        elif mode == "🛒 逾期采购处理":
            st.markdown("""
            <div class="info-box">
                <div class="info-title">⚠️ 注意事项</div>
                <div style="margin-left: 2px;">
                    <div>请上传包含【逾期采购监控表-日报】数据的 Excel 文件（支持多选最多 6 个）。</div>
                    <div style="margin-top: 4px;">系统将自动对齐、合并和清洗数据，并为您生成对应完整的报告与监控台账。</div>
                    <div style="margin-top: 4px;">网页将直接预览逾期采购情况的总结文本。</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # === 最上方：上传区 + 处理按钮 ===
            cg_files = st.file_uploader("📂 上传【逾期采购数据】 [最多6个]", type=["xlsx", "xls"], accept_multiple_files=True, key="cg_upload")

            if cg_files and len(cg_files) > 6:
                st.warning("⚠️ 最多只能上传6个文件，超出的部分将被忽略。")
                cg_files = cg_files[:6]

            if st.button("🚀 开始处理逾期采购数据", key="btn_cg"):
                if not cg_files:
                    st.warning("⚠️ 请先上传数据文件！")
                else:
                    with st.spinner("正在智能比对与合并多表，生成极速简报中..."):
                        excel_io, doc_io, web_text, logs = process_overdue_purchase(cg_files)

                        if excel_io:
                            mmdd_str = datetime.now().strftime('%m%d')
                            track_module_usage("overdue_purchase")
                            st.session_state.module_results["overdue_purchase"] = {
                                "excel_io": excel_io,
                                "doc_io": doc_io,
                                "web_text": web_text,
                                "mmdd_str": mmdd_str,
                            }
                            st.rerun()
                        else:
                            st.session_state.module_results["overdue_purchase"] = None
                            st.error("❌ 处理失败。")
                            for log in logs: st.write(log)

            # === 中间 + 最下方：检查缓存 → 展示结果与下载按钮 ===
            cached = st.session_state.module_results.get("overdue_purchase")
            if cached is not None:
                st.success("✅ 逾期采购数据清洗成功，报表已生成！")

                st.markdown("### 📥 下载专属文件")
                dl_col1, dl_col2 = st.columns(2)
                with dl_col1:
                    st.download_button(
                        label="📊 下载【逾期采购监控表】 (Excel)",
                        data=cached["excel_io"],
                        file_name=f"逾期采购监控表Z_{cached['mmdd_str']}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
                if cached["doc_io"]:
                    with dl_col2:
                        st.download_button(
                            label="📝 下载【逾期采购报告】 (Word)",
                            data=cached["doc_io"],
                            file_name=f"逾期采购报告_{cached['mmdd_str']}.docx",
                            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                            use_container_width=True
                        )
                if cached["web_text"]:
                    st.markdown("### 📢 采购情况通报")
                    display_pretty_report("💬 逾期采购情况摘要", cached["web_text"], bold_first_para=True)

        # --- 模块 5: 信用风险管理日报 ---
        elif mode == "📊 信用风险管理日报":
            st.markdown("""
            <div class="info-box">
                <div class="info-title">⚠️ 注意事项</div>
                <div style="margin-left: 2px;">
                    <div>请上传包含「信用风险管理日报」及相应通报 Sheet 的 Excel 文件</div>
                    <div style="margin-top: 4px;">系统将自动抓取逾期数据生成 Word 简报，并导出相关 Sheet</div>
                    <div style="margin-top: 4px;">由于跨平台特性，云端部署时 PDF 导出将降级为高清图片输出</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            # === 最上方：上传区 + 处理按钮 ===
            uploaded_file = st.file_uploader("📂 上传【信用风险管理日报】Excel 表", type=['xlsx'])

            if st.button("🚀 生成报告与导出文件 / Generate"):
                if uploaded_file:
                    with st.spinner("正在解析 Excel 数据并渲染跨平台文件，请稍候..."):
                        word_bytes, word_text_dict, export_files, logs, env_msg = process_credit_report(uploaded_file)

                        if word_bytes or export_files:
                            original_base = os.path.splitext(uploaded_file.name)[0]
                            track_module_usage("credit_report")
                            st.session_state.module_results["credit_report"] = {
                                "word_bytes": word_bytes,
                                "word_text_dict": word_text_dict,
                                "export_files": export_files,
                                "env_msg": env_msg,
                                "uploaded_file_name": original_base,
                            }
                            st.rerun()
                        else:
                            st.session_state.module_results["credit_report"] = None
                            st.error("处理失败，未能提取到有效数据。")
                else:
                    st.warning("⚠️ 请先上传 Excel 文件！")

            # === 中间 + 最下方：检查缓存 → 展示结果与下载按钮 ===
            cached = st.session_state.module_results.get("credit_report")
            if cached is not None:
                st.info(f"💡 {cached['env_msg']}")
                st.success("✅ 任务处理完成！")

                if cached["word_text_dict"]:
                    st.markdown("<h3 style='margin-top: 10px; margin-bottom: 20px; color: #794f27;'>信用风险管理日报</h3>", unsafe_allow_html=True)
                    center_themes = {
                        "玉米": {"bg": "#eef5ff", "bd": "#d1e3ff", "bar": "#4d6bfe"},
                        "粮谷": {"bg": "#ebf9f1", "bd": "#c3e8d1", "bar": "#28a745"},
                        "大豆": {"bg": "#fff6e5", "bd": "#ffe2b3", "bar": "#fd7e14"}
                    }
                    for center_name, content in cached["word_text_dict"].items():
                        theme = center_themes.get(center_name, {"bg": "#fcf8f2", "bd": "#f0e6d2", "bar": "#6c757d"})
                        html_content = format_html_content_for_credit(content)
                        st.markdown(f"""
                        <div style="background-color: {theme['bg']}; padding: 20px 25px; border-radius: 20px; border: 2.5px solid {theme['bd']}; margin-bottom: 20px; box-shadow: 0 4px 10px rgba(107, 92, 67, 0.12);">
                            {html_content}
                        </div>
                        """, unsafe_allow_html=True)

                st.markdown("### 📥 下载生成文件")
                dl_cols = st.columns(1 + len(cached["export_files"]))
                with dl_cols[0]:
                    if cached["word_bytes"]:
                        st.download_button(
                            label="📄 下载 Word 报告",
                            data=cached["word_bytes"],
                            file_name=f"{cached['uploaded_file_name']}.docx",
                            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                            use_container_width=True
                        )
                for i, export_file in enumerate(cached["export_files"], 1):
                    with dl_cols[i]:
                        label = "📉 下载高清图" if export_file["type"] == "png" else "📊 下载 PDF"
                        mime = "image/png" if export_file["type"] == "png" else "application/pdf"
                        st.download_button(
                            label=f"{label} ({export_file['name']})",
                            data=export_file["data"],
                            file_name=export_file["name"],
                            mime=mime,
                            use_container_width=True
                        )
                png_files = [f for f in cached["export_files"] if f["type"] == "png"]
                if png_files:
                    st.markdown("#### 👁️ 图片预览")
                    for p_f in png_files:
                        st.image(p_f["data"], caption=p_f["name"], use_container_width=True)

        # --- 模块 6: 预付款业务处理 ---
        elif mode == "📋 预付款业务处理":
            st.markdown("""
            <div class="info-box">
                <div class="info-title">⚠️ 注意事项</div>
                <div style="margin-left: 2px;">
                    <div>请上传预付款业务情况表（支持多份同时上传）</div>
                    <div style="margin-top: 4px;">文件名需包含"预付款"及品种关键词（粮谷/玉米/大豆）</div>
                    <div style="margin-top: 4px;">可同时上传【预付款业务周度明细汇总】文件（文件名含"汇总"），用于环比计算与数据更新</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            # === 最上方：上传区 + 处理按钮 ===
            prepay_files = st.file_uploader("📂 上传【预付款周报 + 汇总文件】", type=["xlsx", "xls"],
                                            accept_multiple_files=True, key="prepay_upload")

            if st.button("🚀 开始处理预付款数据", key="btn_prepay"):
                if not prepay_files:
                    st.warning("⚠️ 请先上传数据文件！")
                else:
                    with st.spinner("正在智能合并多表并生成专项报告，请稍候..."):
                        excel_io, doc_io, summary_io, logs = process_prepay(prepay_files)

                        if excel_io:
                            mmdd_str = datetime.now().strftime('%m%d')
                            track_module_usage("prepay")
                            st.session_state.module_results["prepay"] = {
                                "excel_io": excel_io,
                                "doc_io": doc_io,
                                "summary_io": summary_io,
                                "has_summary": summary_io is not None,
                                "mmdd_str": mmdd_str,
                            }
                            st.rerun()
                        else:
                            st.session_state.module_results["prepay"] = None
                            st.error("❌ 处理失败，请检查文件格式。")
                            for log in logs:
                                st.write(log)

            # === 中间 + 最下方：检查缓存 → 展示结果与下载按钮 ===
            cached = st.session_state.module_results.get("prepay")
            if cached is not None:
                st.success("✅ 预付款处理完成")

                st.markdown("### 📥 下载生成文件")

                if cached["has_summary"]:
                    dl_col1, dl_col2, dl_col3 = st.columns(3)
                else:
                    dl_col1, dl_col2 = st.columns(2)

                with dl_col1:
                    st.download_button(
                        label="📊 下载【预付款业务情况表】 (Excel)",
                        data=cached["excel_io"],
                        file_name=f"2026年中粮贸易预付款业务情况表-{cached['mmdd_str']}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
                with dl_col2:
                    st.download_button(
                        label="📝 下载【预付款业务报告】 (Word)",
                        data=cached["doc_io"],
                        file_name=f"2026年中粮贸易预付款业务情况表-{cached['mmdd_str']}.docx",
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        use_container_width=True
                    )
                if cached["has_summary"]:
                    with dl_col3:
                        st.download_button(
                            label="📋 下载【更新后汇总表】 (Excel)",
                            data=cached["summary_io"],
                            file_name="预付款业务周度明细汇总.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            use_container_width=True
                        )

        # --- 模块 7: 逾期赊销周报 ---
        elif mode == "📝 逾期赊销周报":
            st.markdown("""
            <div class="info-box">
                <div class="info-title">⚠️ 注意事项</div>
                <div style="margin-left: 2px;">
                    <div>请同时上传以下3个Excel文件（文件名需含对应关键词）</div>
                    <div style="margin-top: 4px;"><b>1. 赊销日报表</b>（含赊销明细/额度/海大/经营部表单）、<b>逾期明细汇总表</b>（含2026年汇总表单）— 需确保相应表单数据已更新</div>
                    <div style="margin-top: 4px;"><b>2. 赊销数据汇总</b>（含周赊销余额对比/周逾期赊销对比/赊销外部余额）— 可自动更新，建议上传前检查历史数据</div>
                    <div style="margin-top: 4px; color: #725d42;">📌 逾期分类列须含"A"及"实际已逾期"方可识别为当期逾期合同；含"曾逾期"则为历史逾期</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            upload_files = st.file_uploader(
                "📂 上传【赊销日报表 + 逾期明细汇总表 + 赊销数据汇总】",
                type=["xlsx", "xls"],
                accept_multiple_files=True,
                key="credit_sale_upload"
            )

            if st.button("🚀 生成逾期赊销周报", key="btn_credit_sale"):
                if not upload_files or len(upload_files) < 3:
                    st.warning("⚠️ 请上传至少3个文件（赊销日报表、逾期明细汇总表、赊销数据汇总）！")
                else:
                    with st.spinner("正在处理数据并生成报告，请稍候..."):
                        excel_io, doc_io, logs = process_credit_sale(upload_files)

                        if excel_io:
                            mmdd_str = datetime.now().strftime('%m%d')
                            track_module_usage("credit_sale")
                            st.session_state.module_results["credit_sale"] = {
                                "excel_io": excel_io,
                                "doc_io": doc_io,
                                "mmdd_str": mmdd_str,
                            }
                            st.rerun()
                        else:
                            st.session_state.module_results["credit_sale"] = None
                            st.error("❌ 处理失败，请检查文件格式。")
                            # 仅显示错误信息，不逐条输出过程日志
                            error_logs = [log for log in logs if log.startswith("❌")]
                            for log in error_logs:
                                st.write(log)

            cached = st.session_state.module_results.get("credit_sale")
            if cached is not None:
                st.success("✅ 逾期赊销周报生成完成")
                st.markdown("### 📥 下载生成文件")
                dl_col1, dl_col2 = st.columns(2)
                with dl_col1:
                    st.download_button(
                        label="📊 下载【赊销数据汇总】 (Excel)",
                        data=cached["excel_io"],
                        file_name=f"赊销数据汇总_{cached['mmdd_str']}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
                with dl_col2:
                    st.download_button(
                        label="📝 下载【逾期赊销周报】 (Word)",
                        data=cached["doc_io"],
                        file_name=f"逾期赊销周报_{cached['mmdd_str']}.docx",
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        use_container_width=True
                    )

    # 动森风格 Footer
    current_theme = st.session_state.get("current_theme", "🏝️ 狸克海岛")
    theme = THEMES[current_theme]
    text_color = theme["--ac-text"]
    if "狸克海岛" in current_theme:
        footer_bg = _data_uri("footer-tree.webp")
        footer_h = "120px"
        footer_props = "bottom center / cover no-repeat"
    else:
        footer_bg = _data_uri("footer-sea.svg")
        footer_h = "80px"
        footer_props = "center / contain no-repeat"

    st.markdown(f"""
    <div style="
        width: 100vw; margin-left: calc(-50vw + 50%); margin-top: 150px;
        height: {footer_h};
        background: url('{footer_bg}') {footer_props}; position: relative; display: flex;
        align-items: flex-end; justify-content: center; padding-bottom: 20px; overflow: hidden;
    ">
        <div style="color:{text_color}; font-weight: 800; font-size: 1.05rem; letter-spacing: 1px; text-shadow: 1px 1px 0px #fff;">
            &copy; 2026 Take It Easy
        </div>
    </div>
    """, unsafe_allow_html=True)

    _render_winter_snowfall(bool(st.session_state.get("snow_enabled", True)), current_theme)

if __name__ == "__main__":
    main()
