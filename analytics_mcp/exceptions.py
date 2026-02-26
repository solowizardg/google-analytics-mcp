"""Google Analytics MCP 自定义异常类。"""

from __future__ import annotations


class AnalyticsMCPError(Exception):
    """Analytics MCP 基础异常类。"""
    pass


class UnauthorizedError(AnalyticsMCPError):
    """未授权错误：当无法获取有效的 GA token 时抛出。
    
    该异常会传递到 MCP 调用方，表示当前请求未授权或凭证无效。
    """
    
    def __init__(self, message: str, site_id: str | None = None, tenant_id: str | None = None):
        """初始化未授权错误。
        
        Args:
            message: 错误消息。
            site_id: 站点 ID（可选）。
            tenant_id: 租户 ID（可选）。
        """
        self.site_id = site_id
        self.tenant_id = tenant_id
        super().__init__(message)
    
    def __str__(self) -> str:
        """返回错误信息字符串。"""
        msg = super().__str__()
        if self.site_id and self.tenant_id:
            return f"{msg} (site_id={self.site_id}, tenant_id={self.tenant_id})"
        return msg
