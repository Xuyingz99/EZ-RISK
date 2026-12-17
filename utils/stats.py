from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import re
import requests
import streamlit as st

MODULE_LABELS: dict[str, str] = {
    "init_margin": "📈 初始保证金处理",
    "add_margin": "📉 追加保证金处理",
    "overdue_sales": "⏱️ 逾期销售处理",
    "overdue_purchase": "🛒 逾期采购处理",
    "credit_report": "📊 信用风险管理日报",
    "prepay": "📋 预付款业务处理",
    "credit_sale": "📝 逾期赊销周报",
}

# 独立真人会话计数键 + 校准基线（归为 8 次起算）
VISIT_KEY = "ezrisk:visits:human_v3"
VISIT_BASELINE = 8
# 每次代码修改部署时更新此标识：自动抵扣部署后首次打开/刷新校验所产生的 1 次访客记录
DEPLOY_SKIP_ID = "20261217_v2beacon_cal8_v1"
STATS_START_DATE = date(2026, 12, 17)
_BJ_TZ = timezone(timedelta(hours=8))

_SAFE_TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{6,64}$")

_BOT_UA_RE = re.compile(
    r"(headlesschrome|puppeteer|playwright|selenium|phantomjs|"
    r"uptimerobot|pingdom|statuscake|baiduspider|bytespider|"
    r"googlebot|bingbot|yandexbot|duckduckbot|slurp|"
    r"facebookexternalhit|telegrambot|slackbot|discordbot|twitterbot|"
    r"petalbot|ahrefsbot|semrushbot|\bbot\b|\bcrawler\b|\bspider\b|"
    r"curl/|wget/|python-requests|go-http-client)",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# 前端真人前台会话探针（基于 Streamlit Components v2 主文档原生作用域）
# 彻底解决：
# 1. Streamlit Cloud 反向代理剥离自定义 Cookie 导致服务端防抖失效的问题；
# 2. 浏览器后台挂起标签页每隔 5~6 分钟 WebSocket 断线自动重连造成每小时虚增约 10 次的问题；
# 3. GitHub Actions keep_alive 无头浏览器、预渲染与同浏览器 F5 刷新重复计数问题。
# ---------------------------------------------------------------------------
_VISIT_BEACON_JS = """
export default function(component) {
    const { setTriggerValue } = component;
    const win = window;
    const doc = document;

    // 1. 拦截自动化无头浏览器与爬虫（Puppeteer / Playwright / Selenium / HeadlessChrome）
    if (navigator.webdriver) return;
    const ua = navigator.userAgent || "";
    if (/HeadlessChrome|Puppeteer|Playwright|PhantomJS|Selenium|UptimeRobot|Pingdom|StatusCake|bot|crawler|spider/i.test(ua)) {
        return;
    }

    // 2. 拦截带保活巡检参数的 URL（同时检查当前窗口与外层容器窗口）
    const hasPingParam = (s) => /[?&](ping|keep_alive|healthcheck)(=|&|$)/i.test(s || "");
    if (hasPingParam(win.location && win.location.search)) return;
    try {
        if (win.top && win.top !== win && hasPingParam(win.top.location && win.top.location.search)) {
            return;
        }
    } catch (e) {}

    const TAB_KEY = "ezrisk_visit_tab_v3";
    const LS_TS_KEY = "ezrisk_visit_ts_v3";
    const LS_CID_KEY = "ezrisk_visit_cid_v3";
    const SESSION_WINDOW_MS = 30 * 60 * 1000; // 30 分钟滑动会话窗口

    function randomId() {
        return Date.now().toString(36) + "_" + Math.random().toString(36).slice(2, 12);
    }

    function getOrCreateClientId() {
        try {
            let cid = win.localStorage.getItem(LS_CID_KEY);
            if (!cid || !/^[A-Za-z0-9_-]{6,64}$/.test(cid)) {
                cid = "c_" + randomId();
                win.localStorage.setItem(LS_CID_KEY, cid);
            }
            return cid;
        } catch (e) {
            try {
                let scid = win.sessionStorage.getItem(LS_CID_KEY);
                if (!scid || !/^[A-Za-z0-9_-]{6,64}$/.test(scid)) {
                    scid = "s_" + randomId();
                    win.sessionStorage.setItem(LS_CID_KEY, scid);
                }
                return scid;
            } catch (e2) {
                return "m_" + randomId();
            }
        }
    }

    function touchSlidingWindow() {
        try {
            win.localStorage.setItem(LS_TS_KEY, String(Date.now()));
        } catch (e) {}
    }

    function tryReportVisit() {
        if (win.__EZRISK_VISIT_SENT__) return;
        // 后台隐藏标签页（如静默断线重连）或浏览器预渲染绝不触发计数
        if (doc.prerendering || doc.visibilityState !== "visible") return;

        const now = Date.now();
        let alreadyCounted = false;

        try {
            if (win.sessionStorage.getItem(TAB_KEY) === "1") {
                alreadyCounted = true;
            }
        } catch (e) {}

        try {
            const lastTs = parseInt(win.localStorage.getItem(LS_TS_KEY) || "0", 10);
            if (lastTs > 0 && (now - lastTs) < SESSION_WINDOW_MS) {
                alreadyCounted = true;
            }
        } catch (e) {}

        win.__EZRISK_VISIT_SENT__ = true;
        try {
            win.sessionStorage.setItem(TAB_KEY, "1");
        } catch (e) {}
        touchSlidingWindow();

        if (alreadyCounted) return;

        const cid = getOrCreateClientId();
        const nonce = "n_" + randomId();
        setTriggerValue("visit", cid + ":" + nonce);
    }

    // 活跃操作期间顺延 30 分钟滑动会话窗口（每 60s 最多写一次 localStorage）
    let lastTouch = 0;
    function onActivity() {
        const t = Date.now();
        if (t - lastTouch > 60000) {
            lastTouch = t;
            touchSlidingWindow();
        }
    }
    win.addEventListener("pointerdown", onActivity, { passive: true });
    win.addEventListener("keydown", onActivity, { passive: true });

    let timerId = null;
    function scheduleCheck() {
        if (win.__EZRISK_VISIT_SENT__) return;
        if (doc.prerendering || doc.visibilityState !== "visible") return;
        if (timerId) clearTimeout(timerId);
        // 前台可见停留满 600ms 再上报，过滤瞬时预加载与后台闪断重连
        timerId = setTimeout(tryReportVisit, 600);
    }

    function onVisChange() {
        if (doc.visibilityState === "visible") {
            scheduleCheck();
        }
    }

    doc.addEventListener("visibilitychange", onVisChange);
    scheduleCheck();

    return () => {
        if (timerId) clearTimeout(timerId);
        doc.removeEventListener("visibilitychange", onVisChange);
        win.removeEventListener("pointerdown", onActivity);
        win.removeEventListener("keydown", onActivity);
    };
}
"""

@st.cache_resource(show_spinner=False)
def _get_visit_beacon_component():
    """在当前活跃 Streamlit Runtime 中单次注册前端访客探针组件（避免跨 Runtime 缓存失配与重复注册警告）。"""
    return st.components.v2.component(
        "ezrisk_visit_beacon",
        css=":host { display: block; height: 0; overflow: hidden; margin: 0; padding: 0; }",
        js=_VISIT_BEACON_JS,
    )


def _is_automated_traffic() -> bool:
    """屏蔽 GitHub Actions keep_alive 巡检（?ping= / HeadlessChrome）及自动化爬虫请求。"""
    try:
        qp = st.query_params
        if "ping" in qp or "keep_alive" in qp or "healthcheck" in qp:
            return True
    except Exception:
        pass

    try:
        headers = st.context.headers
        if headers:
            ua = str(headers.get("User-Agent") or headers.get("user-agent") or "")
            if ua and _BOT_UA_RE.search(ua):
                return True
    except Exception:
        pass

    return False


def _get_upstash_credentials() -> tuple[str | None, str | None]:
    """从 st.secrets 安全读取 Upstash Redis REST 配置，未配置或异常时静默返回 (None, None)。"""
    try:
        url = st.secrets.get("UPSTASH_REDIS_REST_URL", "")
        token = st.secrets.get("UPSTASH_REDIS_REST_TOKEN", "")
        if not url or not token:
            return None, None
        return str(url).strip().rstrip("/"), str(token).strip()
    except Exception:
        return None, None


def _redis_set_nx(url: str, token: str, key: str, ttl_seconds: int) -> bool:
    """在 Upstash Redis 中原子写入带过期时间的幂等锁（SET NX EX），首次成功返回 True。"""
    try:
        resp = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            json=["SET", key, "1", "NX", "EX", str(ttl_seconds)],
            timeout=2,
        )
        if resp.status_code == 200 and resp.json().get("result") == "OK":
            return True
    except Exception:
        pass
    return False


def _consume_deploy_skip(url: str, token: str) -> bool:
    """原子消费当前部署版本的首次刷新抵扣额度（SET NX），减去代码修改后刷新验证造成的访客数。"""
    if not DEPLOY_SKIP_ID:
        return False
    return _redis_set_nx(url, token, f"ezrisk:visits:deploy_skip:{DEPLOY_SKIP_ID}", 2592000)


def _parse_beacon_payload(beacon_payload: str | None) -> tuple[str, str] | None:
    """校验并解析前端探针上报的 'cid:nonce' 载荷，非法或缺失时拒绝计数。"""
    if not beacon_payload or ":" not in beacon_payload:
        return None
    cid, nonce = beacon_payload.split(":", 1)
    if not (_SAFE_TOKEN_RE.match(cid) and _SAFE_TOKEN_RE.match(nonce)):
        return None
    return cid, nonce


def track_page_visit(beacon_payload: str | None = None) -> int | None:
    """仅统计经前端真人探针确认的真实前台会话访问量；后台 WebSocket 重连与自动化巡检均不计入。"""
    if datetime.now(_BJ_TZ).date() < STATS_START_DATE:
        return VISIT_BASELINE

    parsed = _parse_beacon_payload(beacon_payload)
    if parsed is None:
        return None
    cid, nonce = parsed

    if _is_automated_traffic():
        return None

    url, token = _get_upstash_credentials()
    if not url or not token:
        try:
            st.session_state["_local_visits"] = int(st.session_state.get("_local_visits", 0)) + 1
        except Exception:
            pass
        return None

    # 1. 事件级幂等锁：同一 nonce 绝不重复累加
    if not _redis_set_nx(url, token, f"ezrisk:visits:nonce:{nonce}", 86400):
        return None

    # 2. 部署验证抵扣：每次修改代码部署后的首次验收打开自动抵扣
    deploy_skipped = _consume_deploy_skip(url, token)

    # 3. 终端浏览器级 30 分钟服务端防抖锁（与前端 localStorage 双重保险）
    is_fresh_client_session = _redis_set_nx(url, token, f"ezrisk:visits:cid:{cid}", 1800)

    if deploy_skipped or not is_fresh_client_session:
        return None

    try:
        resp = requests.post(
            f"{url}/incr/{VISIT_KEY}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=2,
        )
        if resp.status_code == 200:
            result = resp.json().get("result")
            return (VISIT_BASELINE + int(result)) if result is not None else None
    except Exception:
        pass
    return None


@st.fragment
def mount_visit_beacon() -> None:
    """挂载零侵入前端真人访客探针（局部 Fragment 回调，不触发整页重绘，彻底拦截后台重连虚增）。"""
    beacon_comp = _get_visit_beacon_component()
    res = beacon_comp(key="ezrisk_visit_beacon", on_visit_change=lambda: None)
    payload = getattr(res, "visit", None)
    if payload and not st.session_state.get("visit_tracked"):
        st.session_state["visit_tracked"] = True
        track_page_visit(beacon_payload=str(payload))


def track_module_usage(module_key: str) -> int | None:
    """递增指定业务模块的使用计数；未配置或网络异常时静默降级返回 None。"""
    if not module_key:
        return None
    try:
        local_usage = st.session_state.setdefault("_local_usage", {})
        local_usage[module_key] = int(local_usage.get(module_key, 0)) + 1
    except Exception:
        pass

    url, token = _get_upstash_credentials()
    if not url or not token:
        return None
    try:
        resp = requests.post(
            f"{url}/incr/ezrisk:usage:{module_key}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=2,
        )
        if resp.status_code == 200:
            result = resp.json().get("result")
            return int(result) if result is not None else None
    except Exception:
        pass
    return None


def get_all_usage_stats(module_keys: list[str]) -> dict[str, int]:
    """通过 Upstash REST mget 接口一次性拉取所有模块计数；未配置或异常时静默返回本地/0 计数。"""
    local_usage = {}
    try:
        local_usage = st.session_state.get("_local_usage", {}) or {}
    except Exception:
        pass
    stats: dict[str, int] = {k: int(local_usage.get(k, 0)) for k in module_keys}
    if not module_keys:
        return stats
    url, token = _get_upstash_credentials()
    if not url or not token:
        return stats
    try:
        keys_path = "/".join(f"ezrisk:usage:{k}" for k in module_keys)
        resp = requests.get(
            f"{url}/mget/{keys_path}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=2,
        )
        if resp.status_code == 200:
            result = resp.json().get("result")
            if isinstance(result, list):
                for key, val in zip(module_keys, result):
                    try:
                        stats[key] = int(val) if val is not None else 0
                    except (ValueError, TypeError):
                        stats[key] = 0
    except Exception:
        pass
    return stats


def get_dashboard_stats(module_keys: list[str] | None = None) -> tuple[int, dict[str, int], bool]:
    """一次性通过 mget 拉取总访问人次与各模块处理次数，返回 (total_visits, module_stats, is_cloud_configured)。"""
    keys = list(module_keys) if module_keys is not None else list(MODULE_LABELS.keys())
    local_visits = 0
    local_usage = {}
    try:
        local_visits = int(st.session_state.get("_local_visits", 0))
        local_usage = st.session_state.get("_local_usage", {}) or {}
    except Exception:
        pass

    stats: dict[str, int] = {k: int(local_usage.get(k, 0)) for k in keys}
    url, token = _get_upstash_credentials()
    if not url or not token:
        return VISIT_BASELINE + local_visits, stats, False

    try:
        redis_keys = [VISIT_KEY] + [f"ezrisk:usage:{k}" for k in keys]
        keys_path = "/".join(redis_keys)
        resp = requests.get(
            f"{url}/mget/{keys_path}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=2,
        )
        if resp.status_code == 200:
            result = resp.json().get("result")
            if isinstance(result, list) and len(result) >= 1:
                try:
                    raw_visits = int(result[0]) if result[0] is not None else 0
                except (ValueError, TypeError):
                    raw_visits = 0
                total_visits = VISIT_BASELINE + max(raw_visits, 0)
                for key, val in zip(keys, result[1:]):
                    try:
                        stats[key] = int(val) if val is not None else 0
                    except (ValueError, TypeError):
                        stats[key] = 0
                return total_visits, stats, True
    except Exception:
        pass
    return VISIT_BASELINE + local_visits, stats, False
