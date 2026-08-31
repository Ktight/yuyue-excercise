# ADR 0005：V2 提供 JWT，同时保留 V1 Session 兼容

Status: accepted

老板的分步实施方案明确把 JWT、token 登录和原生客户端作为 V2 验收要求，因此 V2 必须提供短期 access token、可轮换 refresh token及 `/api/token/`、`/api/auth/login/` 接缝；已经冻结并被现有客户端使用的 V1 Session/CSRF API 暂时保留，直到 V2 客户端迁移完成后再单独决定退役。两套认证只能共享同一账号状态与权限判断，停用账号必须同时失去两种认证能力，不能形成两套角色语义。
