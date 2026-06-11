"""
API 通用助手函式
提供重試、超時、日誌、錯誤處理的統一接口
"""

import logging
import time
from functools import wraps
from typing import Callable, Any, Optional, TypeVar
import requests

logger = logging.getLogger(__name__)

T = TypeVar('T')


def retry_on_exception(
    max_retries: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: tuple = (requests.RequestException, Exception),
) -> Callable:
    """
    裝飾器：自動重試失敗的 API 請求

    Args:
        max_retries: 最大重試次數
        delay: 初始延遲時間（秒）
        backoff: 延遲時間乘數（指數退避）
        exceptions: 要捕捉的異常元組

    Example:
        @retry_on_exception(max_retries=3, delay=1.0)
        def fetch_data():
            return requests.get("https://api.example.com/data")
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            current_delay = delay
            last_exception = None

            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)

                except exceptions as e:
                    last_exception = e
                    if attempt < max_retries:
                        logger.warning(
                            f"[API] {func.__name__} 嘗試 {attempt + 1}/{max_retries + 1} 失敗：{e}。"
                            f"在 {current_delay:.1f} 秒後重試..."
                        )
                        time.sleep(current_delay)
                        current_delay *= backoff
                    else:
                        logger.error(
                            f"[API] {func.__name__} 在 {max_retries + 1} 次嘗試後仍失敗："
                            f"{last_exception}"
                        )

            # 所有重試都失敗
            raise last_exception

        return wrapper

    return decorator


def safe_api_call(
    func: Callable[..., T],
    *args,
    default: Optional[T] = None,
    log_errors: bool = True,
    **kwargs,
) -> Optional[T]:
    """
    安全執行 API 調用，失敗時返回默認值

    Args:
        func: 要執行的函式
        *args: 函式的位置參數
        default: 失敗時返回的默認值
        log_errors: 是否記錄錯誤日誌
        **kwargs: 函式的關鍵字參數

    Returns:
        函式的返回值，或默認值如果失敗

    Example:
        result = safe_api_call(
            requests.get,
            "https://api.example.com/data",
            default={},
            timeout=10
        )
    """
    try:
        return func(*args, **kwargs)

    except Exception as e:
        if log_errors:
            logger.error(f"[API] {func.__name__} 執行失敗：{e}")
        return default


def rate_limit(calls_per_second: float = 10) -> Callable:
    """
    裝飾器：對 API 調用進行速率限制

    Args:
        calls_per_second: 每秒允許的最大調用次數

    Example:
        @rate_limit(calls_per_second=10)
        def fetch_market_data():
            return requests.get("https://api.example.com/market")
    """
    min_interval = 1.0 / calls_per_second

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        last_call = [0.0]  # 使用列表以在閉包中修改

        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            elapsed = time.time() - last_call[0]

            if elapsed < min_interval:
                time.sleep(min_interval - elapsed)

            result = func(*args, **kwargs)
            last_call[0] = time.time()

            return result

        return wrapper

    return decorator


class APIClient:
    """通用 API 客户端，提供統一的錯誤處理和重試機制"""

    def __init__(
        self,
        base_url: str,
        timeout: int = 10,
        max_retries: int = 3,
        retry_delay: float = 1.0,
    ):
        """
        初始化 API 客户端

        Args:
            base_url: API 基礎 URL
            timeout: 請求超時時間（秒）
            max_retries: 最大重試次數
            retry_delay: 重試延遲時間（秒）
        """
        self.base_url = base_url
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.session = requests.Session()

    @retry_on_exception(max_retries=3, delay=1.0, backoff=2.0)
    def get(
        self,
        endpoint: str,
        params: Optional[dict] = None,
        headers: Optional[dict] = None,
    ) -> dict:
        """
        發送 GET 請求

        Args:
            endpoint: API 端點
            params: 查詢參數
            headers: 自訂請求頭

        Returns:
            API 響應的 JSON 字典
        """
        url = f"{self.base_url}{endpoint}"
        response = self.session.get(
            url,
            params=params,
            headers=headers,
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()

    @retry_on_exception(max_retries=3, delay=1.0, backoff=2.0)
    def post(
        self,
        endpoint: str,
        data: Optional[dict] = None,
        headers: Optional[dict] = None,
    ) -> dict:
        """
        發送 POST 請求

        Args:
            endpoint: API 端點
            data: 請求體
            headers: 自訂請求頭

        Returns:
            API 響應的 JSON 字典
        """
        url = f"{self.base_url}{endpoint}"
        response = self.session.post(
            url,
            json=data,
            headers=headers,
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()


def validate_response(response: dict, required_keys: list) -> bool:
    """
    驗證 API 響應是否包含必要的字段

    Args:
        response: API 響應字典
        required_keys: 必要字段列表

    Returns:
        True 如果所有必要字段都存在，False 否則
    """
    for key in required_keys:
        if key not in response:
            logger.warning(f"[API] 響應缺少必要字段：{key}")
            return False

    return True
