BASE_STYLE = """
<style>
  :root {
    --bg: #050816;
    --bg-card: rgba(15, 23, 42, 0.9);
    --bg-card-soft: rgba(15, 23, 42, 0.7);
    --accent: #22d3ee;
    --accent-soft: rgba(34, 211, 238, 0.18);
    --accent-strong: #38bdf8;
    --border-subtle: rgba(148, 163, 184, 0.35);
    --text-main: #e5e7eb;
    --text-muted: #94a3b8;
    --danger: #fb7185;
    --success: #22c55e;
  }

  * { box-sizing: border-box; }

  body {
    font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    max-width: 1100px;
    margin: 0 auto;
    padding: 24px 16px 40px;
    background:
      radial-gradient(circle at top, #0f172a 0, #020617 50%, #000 100%);
    color: var(--text-main);
  }

  h1 {
    font-size: 28px;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin: 0 0 6px 0;
    background: linear-gradient(90deg, #38bdf8, #a855f7, #22c55e);
    -webkit-background-clip: text;
    color: transparent;
  }

  .subtitle {
    font-size: 14px;
    color: var(--text-muted);
    margin-bottom: 20px;
  }

  a { color: var(--accent-strong); text-decoration: none; }
  a:hover { text-decoration: underline; }

  nav {
    background: rgba(15, 23, 42, 0.85);
    border-radius: 999px;
    padding: 8px 12px;
    margin-bottom: 24px;
    border: 1px solid rgba(148, 163, 184, 0.3);
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
    position: sticky;
    top: 12px;
    backdrop-filter: blur(18px);
    z-index: 10;
  }

  nav a {
    padding: 6px 12px;
    border-radius: 999px;
    font-size: 13px;
    color: var(--text-muted);
  }

  nav a.active {
    color: var(--text-main);
    background: rgba(15, 23, 42, 0.9);
    border: 1px solid var(--accent-soft);
    box-shadow: 0 0 0 1px rgba(15, 23, 42, 1), 0 8px 20px rgba(15, 23, 42, 0.9);
  }

  nav a:not(.active):hover {
    background: rgba(15, 23, 42, 0.8);
  }

  .grid-2 {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
    gap: 16px;
  }

  .card {
    border-radius: 18px;
    padding: 16px 18px;
    margin-bottom: 16px;
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    box-shadow: 0 18px 60px rgba(15, 23, 42, 0.65);
  }

  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
  }

  .card-title {
    font-size: 16px;
    font-weight: 600;
  }

  .pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 11px;
    padding: 4px 10px;
    border-radius: 999px;
    background: rgba(15, 23, 42, 0.9);
    border: 1px solid var(--accent-soft);
    color: var(--accent-strong);
  }

  .pill-dot {
    width: 6px;
    height: 6px;
    border-radius: 999px;
    background: var(--accent);
  }

  .card p {
    margin: 4px 0;
    font-size: 13px;
    color: var(--text-muted);
  }

  .balance-label {
    font-size: 12px;
    color: var(--text-muted);
  }

  .balance-value {
    font-size: 18px;
    font-weight: 600;
  }

  code {
    font-size: 11px;
    background: #020617;
    padding: 2px 6px;
    border-radius: 999px;
  }

  pre {
    background: #020617;
    border-radius: 12px;
    padding: 12px;
    font-size: 12px;
    overflow-x: auto;
    border: 1px solid rgba(15, 23, 42, 1);
  }

  label {
    display: block;
    margin-top: 10px;
    font-size: 13px;
    color: var(--text-muted);
  }

  input, select {
    margin-top: 4px;
    padding: 7px 10px;
    width: 100%;
    max-width: 320px;
    border-radius: 999px;
    border: 1px solid rgba(148, 163, 184, 0.5);
    background: rgba(15, 23, 42, 0.9);
    color: var(--text-main);
    font-size: 13px;
  }

  input:focus, select:focus {
    outline: none;
    border-color: var(--accent);
    box-shadow: 0 0 0 1px rgba(34, 211, 238, 0.5);
  }

  button, .btn {
    margin-top: 16px;
    padding: 9px 16px;
    border-radius: 999px;
    border: none;
    font-size: 13px;
    font-weight: 500;
    cursor: pointer;
    background: linear-gradient(90deg, #38bdf8, #a855f7);
    color: white;
    box-shadow: 0 12px 30px rgba(59, 130, 246, 0.35);
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }

  button:hover, .btn:hover {
    transform: translateY(-1px);
    box-shadow: 0 18px 40px rgba(59, 130, 246, 0.4);
  }

  .btn-outline {
    background: transparent;
    border: 1px solid rgba(148, 163, 184, 0.5);
    box-shadow: none;
    color: var(--text-main);
  }

  .btn-outline:hover {
    border-color: var(--accent);
    box-shadow: 0 0 0 1px rgba(34, 211, 238, 0.5);
  }

  .tag {
    display: inline-flex;
    align-items: center;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 11px;
    background: rgba(15, 23, 42, 1);
    border: 1px solid rgba(148, 163, 184, 0.45);
    color: var(--text-muted);
  }

  .tx-meta {
    font-size: 12px;
    color: var(--text-muted);
  }

  .tx-ok { color: var(--success); }
  .tx-bad { color: var(--danger); }

  .signers-group {
    margin-top: 10px;
    font-size: 13px;
  }

  .signers-group label {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    margin-right: 10px;
    margin-top: 6px;
  }

  .hint {
    font-size: 12px;
    color: var(--text-muted);
    margin-top: 4px;
  }

  /* ====== VISUAL MEMPOOL BLOCK (Next Block Preview) ====== */
  .mempool-block {
    background: linear-gradient(135deg, rgba(15,23,42,0.98), rgba(15,23,42,0.9));
    border: 1px solid var(--accent-soft);
    box-shadow: 0 22px 70px rgba(15, 23, 42, 0.9);
  }

  .mempool-block-meta {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
    gap: 12px;
    margin-top: 4px;
    margin-bottom: 8px;
  }

  .mempool-block-meta .balance-value {
    font-size: 16px;
  }

  .mempool-block-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 6px;
  }

  .mempool-tx-chip {
    border-radius: 999px;
    padding: 6px 10px;
    font-size: 11px;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(15, 23, 42, 0.95);
    border: 1px dashed var(--border-subtle);
  }

  .mempool-tx-id {
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas,
      "Liberation Mono", "Courier New", monospace;
    font-size: 11px;
  }

  .mempool-tx-fee {
    font-size: 11px;
    color: var(--accent-strong);
  }

  @media (max-width: 640px) {
    body { padding: 16px 10px 32px; }
    nav { border-radius: 16px; }
  }
</style>
"""

NAVBAR = """
<nav>
  <a href="/dashboard" class="{dashboard_active}">Dashboard</a>
  <a href="/wallets" class="{wallets_active}">Wallets</a>
  <a href="/tx" class="{tx_active}">New TX</a>
  <a href="/mempool" class="{mempool_active}">Mempool</a>
  <a href="/blocks" class="{blocks_active}">Blocks</a>
  <a href="/tx/history" class="{history_active}">Transactions</a>
  <a href="/utxo" class="{utxo_active}">UTXO</a>
  <a href="/check_chain" class="{check_active}">Security</a>
</nav>
"""


def wrap_page(title, active_page, body_html: str) -> str:
    nav = NAVBAR.format(
        dashboard_active="active" if active_page == "dashboard" else "",
        wallets_active="active" if active_page == "wallets" else "",
        tx_active="active" if active_page == "tx" else "",
        mempool_active="active" if active_page == "mempool" else "",
        blocks_active="active" if active_page == "blocks" else "",
        history_active="active" if active_page == "history" else "",
        utxo_active="active" if active_page == "utxo" else "",
        check_active="active" if active_page == "check" else "",
    )
    full = f"""
    <!doctype html>
    <html>
    <head>
      <meta charset="utf-8">
      <title>{title}</title>
      {BASE_STYLE}
    </head>
    <body>
      <h1>Mini Bitcoin Explorer</h1>
      <div class="subtitle">
        Simulasi blockchain Bitcoin sederhana: UTXO, transaksi, mempool, blok, PoW, dan multisignature 2-of-3.
      </div>
      {nav}
      {body_html}
    </body>
    </html>
    """
    return full
