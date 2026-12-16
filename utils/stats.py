from __future__ import annotations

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


def track_module_usage(module_key: str) -> int | None:
    """递增指定业务模块的使用计数；未配置或网络异常时静默降级返回 None。"""
    if not module_key:
        return None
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
    """通过 Upstash REST mget 接口一次性拉取所有模块计数；未配置或异常时静默返回 0。"""
    stats: dict[str, int] = {k: 0 for k in module_keys}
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
                    if val is not None:
                        try:
                            stats[key] = int(val)
                        except (ValueError, TypeError):
                            stats[key] = 0
    except Exception:
        pass
    return stats
