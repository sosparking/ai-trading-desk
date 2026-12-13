# AI Trading Desk — cloud collector bootstrap v1.3

PAPER ONLY / REAL DATA ONLY. This package is a **diagnostic collector**, not a trading engine. No order methods, no exchange credentials, no synthetic data. It is not deployed or connected to a live DB yet. The included MASTER_PROMPT.md is the unchanged v1.2 specification.

## Cloud setup (administrator / deployment agent, not user's PC)
1. Create a dedicated Supabase Free project `ai_trading_desk` after organization selection and cost confirmation. Do not touch other projects.
2. Apply schema.sql in that project and verify tables and RLS. Create a dedicated non-admin database login; grant only the rights described in schema.sql and role-specific RLS policies (not included, pending project provisioning). Store the secret in hosting environment, never in chat or source control. Use SSL and a compatible Supabase session-mode connection (port 5432). Do not open public endpoints.
3. Put this package into a private GitHub repository and authorize Northflank in the mobile browser. Create one Sandbox combined build/deploy service, Dockerfile build, one instance, no public port. Confirm current plan and resource/egress limits before deploying; do not upgrade or allow charges. Set DATABASE_URL through the Northflank secret settings. Use a dedicated database account, not an exchange key. Build and verify the resolved package versions and lock dependencies before production acceptance.
4. Check cloud logs and query `trading_desk.feed_status` through the authorized Supabase connector. Reject stale heartbeats older than 15 seconds and stream timestamps older than 30 seconds. Require both venues with distinct fresh book/trade updates for at least 60 seconds. The collector reports receipt-only diagnostics, NOT source latency or validated cross-venue price agreement. Confirm timestamp semantics, exchange time synchronization, sequence continuity and compare USD prices separately before marking a feed accepted. No simulated trading is enabled even if both pass.
5. Query `trading_desk.market_samples` for real sampled events and verify stored hashes. This starter retains only the latest valid sample per stream at most once per minute, top 10 book levels, for 7 days. It is deliberately not a full replay-grade archive; extend durable storage and verify quotas before full capture. No historical backfill in this bootstrap.
6. Future: implement full provenance, snapshot/replay, history, independent risk and paper execution, reconciliation, dashboard and six role pipeline. The state table is a locked bootstrap configuration, not an active ledger.

## Verification
Six unit tests for health and numeric validation plus Python syntax check executed locally. These are not market data. CCXT and psycopg are missing in this environment; installation, Docker build, database integration and live WebSocket tests have not been performed. All paper execution remains disabled.

Official references: https://github.com/ccxt/ccxt/wiki/ccxt.pro.manual ; https://northflank.com/pricing ; https://supabase.com/docs/guides/database/connecting-to-postgres
