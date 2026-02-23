# Frontend Design (zh-TW Dark Mode, Import + Ask/Learn + Graph)

**Date:** 2026-02-23  
**Status:** In implementation

## Goal

提供可直接驗收的前端體驗：
- 深色模式
- 繁中介面
- 首頁專注 Ask + Learn 回答
- 下方/右側即時顯示知識圖譜
- 獨立 Import 頁做 URL/檔案匯入
- 無 Diff 頁

## IA

- `/prototype`：首頁（Ask + Learn + graph）
- `/prototype/import`：Import（URL / file）

## Reliability for “no missed updates”

- Ask 成功後立即 refresh graph
- Home page 定時自動 refresh graph（目前 12 秒）
- 下一階段可加 WebSocket + outbox durable event replay

## Visual

- 暗色高對比、技術資訊可讀
- 桌面雙欄（左互動右圖譜）
- 手機單欄堆疊

## Acceptance

- `/prototype` 與 `/prototype/import` 可開啟
- Import 成功後，回首頁可看到新節點（自動或手動刷新）
- Ask 回答成功並顯示來源資訊與狀態
- 驗證命令通過：`make verify-compat`, `make verify-e2e`, `make verify-fast`, `make verify`
