# ADR 0002：首版 API 使用服务端 Session 认证

Status: accepted
Date: 2026-08-04

## 背景

首版只有受控 Vue 客户端和 Django 后端，需要账号登录、角色权限和账号停用后及时失效。当前范围没有移动端、第三方 API 客户端、跨组织单点登录或长期离线访问需求。自行维护 JWT access/refresh token 会增加浏览器存储、轮换、撤销和角色变更传播机制。

## 决定

首版 API 使用 Django 服务端 session，通过 `HttpOnly` Cookie 传递 session ID，并对所有非安全方法执行 CSRF 校验。生产部署优先让 Vue 和 API 同源；开发环境如跨端口，仅允许显式来源和凭据请求。

API 统一把缺少或失效身份返回为 `401`，CSRF 失败返回为 `403`。每次请求重新确认账号状态，停用账号的既有 session 不再获得认证身份。登录时轮换 session ID，登出时使当前 session 失效。

首版不签发 JWT、refresh token 或长期 API token。

## 结果

- 可复用 Django 成熟的 session 生命周期，并避免把长期凭证存入浏览器 JavaScript 可读存储。
- 账号停用和服务端 session 撤销可以即时阻止后续请求。
- 客户端必须实现 Cookie 凭据和 CSRF header；部署必须正确配置 HTTPS、Cookie、可信来源和代理头。
- 若未来出现原生客户端、第三方 API 或多服务无状态认证需求，应以新 ADR 重新评估 token/OIDC，而不是在首版同时维护两套认证机制。

