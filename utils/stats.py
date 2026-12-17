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

# 独立真人会话计数键 + 校准基线（归为 3 次起算）
VISIT_KEY = "ezrisk:visits:human_v2"
VISIT_BASELINE = 3
# 每次代码修改部署时更新此标识：自动抵扣部署后首次打开/刷新校验所产生的 1 次访客记录
DEPLOY_SKIP_ID = "20261217_default_snow_13s_v1"
VISIT_SESSION_COOKIE = "ezrisk_vsession"
STATS_START_DATE = date(2026, 12, 17)
_BJ_TZ = timezone(timedelta(hours=8))

_BOT_UA_RE = re.compile(
    r"(headlesschrome|puppeteer|playwright|selenium|phantomjs|"
    r"uptimerobot|pingdom|statuscake|baiduspider|bytespider|"
    r"googlebot|bingbot|yandexbot|duckduckbot|slurp|"
    r"facebookexternalhit|telegrambot|slackbot|discordbot|twitterbot|"
    r"petalbot|ahrefsbot|semrushbot|\bbot\b|\bcrawler\b|\bspider\b|"
    r"curl/|wget/|python-requests|go-http-client)",
    re.IGNORECASE,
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


def _has_active_visit_cookie() -> bool:
    """同一浏览器活跃会话防抖期内（15 分钟 Cookie）刷新页面或容器重连不重复累加访客数。"""
    try:
        cookies = st.context.cookies
        if cookies and str(cookies.get(VISIT_SESSION_COOKIE, "")) == "1":
            return True
    except Exception:
        pass
    return False


def _consume_deploy_skip(url: str, token: str) -> bool:
    """原子消费当前部署版本的首次刷新抵扣额度（SET NX），减去代码修改后刷新验证造成的访客数。"""
    if not DEPLOY_SKIP_ID:
        return False
    try:
        skip_key = f"ezrisk:visits:deploy_skip:{DEPLOY_SKIP_ID}"
        resp = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            json=["SET", skip_key, "1", "NX", "EX", "2592000"],
            timeout=2,
        )
        if resp.status_code == 200 and resp.json().get("result") == "OK":
            return True
    except Exception:
        pass
    return False


def track_page_visit() -> int | None:
    """记录真人单次会话访问量（自动过滤保活脚本、爬虫、同会话刷新与代码部署首次验证）；异常时静默降级。"""
    if datetime.now(_BJ_TZ).date() < STATS_START_DATE:
        return VISIT_BASELINE

    if _is_automated_traffic():
        return None

    has_session_cookie = _has_active_visit_cookie()
    url, token = _get_upstash_credentials()
    if not url or not token:
        if not has_session_cookie:
            try:
                st.session_state["_local_visits"] = int(st.session_state.get("_local_visits", 0)) + 1
            except Exception:
                pass
        return None

    # 先尝试消费本次部署的首次刷新抵扣额度；若属于部署验证或同浏览器活跃会话刷新则不累加
    deploy_skipped = _consume_deploy_skip(url, token)
    if deploy_skipped or has_session_cookie:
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
