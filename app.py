from flask import Flask, request, render_template_string, redirect

from core import (
    # state & data
    utxo_set,
    blockchain,
    mempool,
    buyer_addr,
    seller_addr,
    market_addr,
    # util
    get_balance,
    pretty_utxo_dict,
    # transaksi
    create_payment_tx,
    sign_tx,
    verify_tx,
    apply_tx_to_utxo,
    # PoW & security
    mine_block,
    is_chain_valid,
    # mempool helper
    add_to_mempool,
    clear_mempool,
)
from webui import wrap_page

app = Flask(__name__)

# log hasil transaksi terakhir
last_result = ""
mempool_msg = ""  # info hasil mining mempool


@app.route("/")
def root():
    return redirect("/dashboard")


@app.route("/dashboard")
def dashboard():
    buyer_balance = get_balance(buyer_addr)
    seller_balance = get_balance(seller_addr)
    market_balance = get_balance(market_addr)
    last_block = blockchain[-1] if blockchain else None
    last_hash = last_block["hash"] if last_block else "-"
    utxo_count = len(utxo_set)

    body = f"""
    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <div class="card-title">Ringkasan Address</div>
          <div class="pill"><span class="pill-dot"></span> Local Testnet</div>
        </div>
        <p class="balance-label">Buyer</p>
        <p class="balance-value">{buyer_balance} BTC</p>
        <p class="tx-meta"><code>{buyer_addr}</code></p>

        <p class="balance-label" style="margin-top:10px;">Seller</p>
        <p class="balance-value">{seller_balance} BTC</p>
        <p class="tx-meta"><code>{seller_addr}</code></p>

        <p class="balance-label" style="margin-top:10px;">Marketplace</p>
        <p class="balance-value">{market_balance} BTC</p>
        <p class="tx-meta"><code>{market_addr}</code></p>
      </div>

      <div class="card">
        <div class="card-header">
          <div class="card-title">Info Blockchain</div>
          <div class="pill"><span class="pill-dot"></span> PoW Enabled</div>
        </div>
        <p>Total block: <b>{len(blockchain)}</b></p>
        <p>Total UTXO: <b>{utxo_count}</b></p>
        <p>Tx di mempool: <b>{len(mempool)}</b></p>
        <p>Hash block terakhir:</p>
        <p><code>{last_hash}</code></p>
        <p class="hint">
          Flow: TX → Mempool → Mining → Masuk block. Explorer ini menampilkan semua tahap tersebut.
        </p>
      </div>
    </div>
    """
    html = wrap_page("Dashboard", "dashboard", body)
    return render_template_string(html)


@app.route("/wallets")
def wallets_page():
    buyer_balance = get_balance(buyer_addr)
    seller_balance = get_balance(seller_addr)
    market_balance = get_balance(market_addr)

    body = f"""
    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <div class="card-title">Buyer</div>
          <span class="tag">Pengirim utama</span>
        </div>
        <p class="balance-label">Balance</p>
        <p class="balance-value">{buyer_balance} BTC</p>
        <p class="tx-meta"><code>{buyer_addr}</code></p>
      </div>

      <div class="card">
        <div class="card-header">
          <div class="card-title">Seller</div>
          <span class="tag">Penerima</span>
        </div>
        <p class="balance-label">Balance</p>
        <p class="balance-value">{seller_balance} BTC</p>
        <p class="tx-meta"><code>{seller_addr}</code></p>
      </div>

      <div class="card">
        <div class="card-header">
          <div class="card-title">Marketplace</div>
          <span class="tag">Pihak ketiga</span>
        </div>
        <p class="balance-label">Balance</p>
        <p class="balance-value">{market_balance} BTC</p>
        <p class="tx-meta"><code>{market_addr}</code></p>
      </div>
    </div>
    """
    html = wrap_page("Wallets", "wallets", body)
    return render_template_string(html)


@app.route("/tx", methods=["GET", "POST"])
def tx_page():
    global last_result

    # default values (GET pertama kali)
    if request.method == "GET":
        receiver_choice = request.args.get("receiver", "seller")
        amount_str = request.args.get("amount", "0.4")
        fee_str = request.args.get("fee", "0.001")
        signers_selected = ["buyer", "market"]  # default 2-of-3
    else:
        receiver_choice = request.form.get("receiver", "seller")
        amount_str = request.form.get("amount", "0")
        fee_str = request.form.get("fee", "0")
        signers_selected = request.form.getlist("signers")

        try:
            amount = float(amount_str)
            fee = float(fee_str)

            if receiver_choice == "seller":
                receiver_addr = seller_addr
            else:
                receiver_addr = market_addr

            required_signers = [buyer_addr, seller_addr, market_addr]

            tx = create_payment_tx(
                sender_addr=buyer_addr,
                receiver_addr=receiver_addr,
                amount=amount,
                fee=fee,
                required_signers=required_signers,
            )

            # multisign sesuai pilihan
            from core import buyer_sk, seller_sk, market_sk

            if "buyer" in signers_selected:
                sign_tx(tx, buyer_addr, buyer_sk)
            if "seller" in signers_selected:
                sign_tx(tx, seller_addr, seller_sk)
            if "market" in signers_selected:
                sign_tx(tx, market_addr, market_sk)

            if verify_tx(tx, sender_addr=buyer_addr):
                # JANGAN langsung apply ke UTXO & mining.
                # Simpan dulu di mempool.
                add_to_mempool(tx)
                last_result = (
                    "Transaksi VALID dan masuk MEMPOOL\n"
                    f"TXID   : {tx['txid']}\n"
                    f"Amount : {amount} BTC\n"
                    f"Fee    : {fee} BTC\n"
                    f"Signed : {', '.join(signers_selected) if signers_selected else '-'}"
                )
            else:
                last_result = "Transaksi TIDAK VALID (cek saldo / multisign)"
        except Exception as e:
            last_result = f"Error: {e}"

    body = f"""
    <div class="card">
      <div class="card-header">
        <div class="card-title">Buat Transaksi Baru</div>
        <span class="tag">Buyer → Seller / Marketplace</span>
      </div>
      <form method="post">
        <label>Sender (fixed): Buyer</label>
        <p class="tx-meta"><code>{buyer_addr}</code></p>

        <label>Receiver</label>
        <select name="receiver">
          <option value="seller" {"selected" if receiver_choice == "seller" else ""}>Seller</option>
          <option value="market" {"selected" if receiver_choice == "market" else ""}>Marketplace</option>
        </select>

        <label>Amount (BTC)</label>
        <input type="text" name="amount" value="{amount_str}">

        <label>Fee (BTC)</label>
        <input type="text" name="fee" value="{fee_str}">

        <div class="signers-group">
          <span>Pilih penandatangan (Multisign 2-of-3):</span><br>
          <label>
            <input type="checkbox" name="signers" value="buyer" {"checked" if "buyer" in signers_selected else ""}>
            Buyer
          </label>
          <label>
            <input type="checkbox" name="signers" value="seller" {"checked" if "seller" in signers_selected else ""}>
            Seller
          </label>
          <label>
            <input type="checkbox" name="signers" value="market" {"checked" if "market" in signers_selected else ""}>
            Marketplace
          </label>
          <p class="hint">Minimal 2 pihak harus menyetujui transaksi.</p>
        </div>

        <button type="submit">Broadcast TX (→ Mempool)</button>
      </form>
    </div>

    <div class="card">
      <div class="card-header">
        <div class="card-title">TX Log</div>
        <span class="tag">Last Result</span>
      </div>
      <pre>{last_result}</pre>
      <p class="hint">
        Setelah transaksi masuk mempool, buka menu <b>Mempool</b> untuk melakukan mining dan memasukkan TX ke dalam block.
      </p>
    </div>
    """
    html = wrap_page("New TX", "tx", body)
    return render_template_string(html)


@app.route("/mempool", methods=["GET", "POST"])
def mempool_page():
    global mempool_msg

    if request.method == "POST":
        # Tombol "Mine Block dari Mempool" ditekan
        if not mempool:
            mempool_msg = "Mempool kosong, tidak ada transaksi untuk di-mining."
        else:
            # Ambil semua transaksi di mempool untuk dimasukkan ke block
            txs_to_mine = list(mempool)
            prev_hash = blockchain[-1]["hash"]
            # Terapkan ke UTXO
            for tx in txs_to_mine:
                apply_tx_to_utxo(tx)
            # Mining block baru
            new_block = mine_block(txs_to_mine, prev_hash, index=len(blockchain))
            blockchain.append(new_block)
            count = len(txs_to_mine)
            clear_mempool()
            mempool_msg = (
                f"Berhasil mining 1 block dengan {count} transaksi.\n"
                f"Block hash: {new_block['hash']}"
            )

    # ====== RINGKASAN / VISUAL CALON BLOCK DARI MEMPOOL ======
    total_txs = len(mempool)
    total_fee = 0.0
    total_output = 0.0

    for tx in mempool:
        total_fee += float(tx.get("fee", 0) or 0)
        for o in tx.get("outputs", []):
            total_output += float(o.get("amount", 0) or 0)

    # chip kecil per TX (id + fee) buat visual block
    chips_html = ""
    for tx in mempool:
        txid = tx.get("txid", "-")
        fee = tx.get("fee", 0)
        chips_html += f"""
        <div class="mempool-tx-chip">
          <span class="mempool-tx-id">{txid[:8]}...</span>
          <span class="mempool-tx-fee">{fee} BTC fee</span>
        </div>
        """

    if total_txs > 0:
        block_preview_html = f"""
        <div class="card mempool-block">
          <div class="card-header">
            <div class="card-title">Next Block Preview</div>
            <span class="tag">Estimasi dari Mempool</span>
          </div>

          <div class="mempool-block-meta">
            <div>
              <p class="balance-label">Tx count</p>
              <p class="balance-value">{total_txs}</p>
            </div>
            <div>
              <p class="balance-label">Total fee</p>
              <p class="balance-value">{total_fee:.6f} BTC</p>
            </div>
            <div>
              <p class="balance-label">Total output</p>
              <p class="balance-value">{total_output:.6f} BTC</p>
            </div>
          </div>

          <div class="mempool-block-grid">
            {chips_html}
          </div>

          <p class="hint" style="margin-top:8px;">
            Visual ini menganggap semua transaksi pending akan diambil ke dalam 1 block berikut.
            Di jaringan asli, miner bisa memilih TX dengan fee tertinggi terlebih dahulu.
          </p>
        </div>
        """
    else:
        block_preview_html = """
        <div class="card mempool-block">
          <div class="card-header">
            <div class="card-title">Next Block Preview</div>
            <span class="tag">Mempool kosong</span>
          </div>
          <p class="hint">
            Belum ada TX di mempool. Buat transaksi baru di menu <b>New TX</b> untuk melihat
            preview block dan ringkasan fee di sini.
          </p>
        </div>
        """

    # ====== LIST DETAIL ISI MEMPOOL (kode kamu yang lama, sedikit dirapikan) ======
    items_html = ""
    for tx in mempool:
        sender = tx.get("sender", "-")
        outputs = ", ".join(
            [f"{o['amount']} BTC → {o['address']}" for o in tx.get("outputs", [])]
        )
        fee = tx.get("fee", 0)
        txid = tx.get("txid", "-")
        items_html += f"""
        <div class="card">
          <div class="card-header">
            <div class="card-title">TX {txid[:16]}...</div>
            <span class="tag">Pending in Mempool</span>
          </div>
          <p class="tx-meta">TXID: <code>{txid}</code></p>
          <p class="balance-label" style="margin-top:6px;">Sender</p>
          <p class="tx-meta"><code>{sender}</code></p>
          <p class="balance-label" style="margin-top:8px;">Outputs</p>
          <p>{outputs}</p>
          <p class="balance-label" style="margin-top:8px;">Fee</p>
          <p>{fee} BTC</p>
        </div>
        """

    if not items_html:
        items_html = "<p>Tidak ada transaksi di mempool.</p>"

    msg_html = ""
    if mempool_msg:
        msg_html = f"<pre>{mempool_msg}</pre>"

    body = f"""
    {block_preview_html}

    <div class="card">
      <div class="card-header">
        <div class="card-title">Mempool</div>
        <span class="tag">Pending Transactions</span>
      </div>
      {items_html}
      <form method="post" style="margin-top:12px;">
        <button type="submit">Mine Block dari Mempool</button>
      </form>
      <p class="hint">
        Konsepnya sama seperti mempool di jaringan Bitcoin: transaksi valid ngumpul di sini
        sampai akhirnya diambil miner dan dimasukkan ke dalam block.
      </p>
      {msg_html}
    </div>
    """
    html = wrap_page("Mempool", "mempool", body)
    return render_template_string(html)



@app.route("/blocks")
def blocks_page():
    block_html = ""
    for b in blockchain:
        idx = b["header"]["index"]
        hash_ = b["hash"]
        prev = b["header"]["prev_hash"]
        tx_count = len(b["transactions"])
        block_html += f"""
        <div class="card">
          <div class="card-header">
            <div class="card-title">Block #{idx}</div>
            <a class="btn-outline" href="/blocks/{idx}">Detail</a>
          </div>
          <p>Tx count: <b>{tx_count}</b></p>
          <p>Hash:</p>
          <p><code>{hash_}</code></p>
          <p>Prev:</p>
          <p><code>{prev}</code></p>
        </div>
        """

    if not blockchain:
        block_html = "<p>Belum ada block.</p>"

    body = block_html
    html = wrap_page("Blocks", "blocks", body)
    return render_template_string(html)


@app.route("/blocks/<int:block_index>")
def block_detail(block_index):
    if block_index < 0 or block_index >= len(blockchain):
        return "Block tidak ditemukan", 404
    b = blockchain[block_index]
    header = b["header"]
    hash_ = b["hash"]

    tx_html = ""
    for tx in b["transactions"]:
        sender = tx.get("sender", "-")
        outputs = ", ".join(
            [f"{o['amount']} BTC → {o['address']}" for o in tx.get("outputs", [])]
        )
        fee = tx.get("fee", 0)
        sigs = tx.get("signatures", {})
        sig_addrs = ", ".join(sigs.keys()) if sigs else "-"
        tx_html += f"""
        <div class="card" style="background: var(--bg-card-soft);">
          <div class="card-header">
            <div class="card-title">Transaction</div>
          </div>
          <p class="tx-meta">TXID: <code>{tx.get('txid','-')}</code></p>
          <p class="balance-label" style="margin-top:6px;">Sender</p>
          <p class="tx-meta"><code>{sender}</code></p>
          <p class="balance-label" style="margin-top:8px;">Outputs</p>
          <p>{outputs}</p>
          <p class="balance-label" style="margin-top:8px;">Fee</p>
          <p>{fee} BTC</p>
          <p class="balance-label" style="margin-top:8px;">Signatures</p>
          <p class="tx-meta">{sig_addrs}</p>
        </div>
        """

    if not tx_html:
        tx_html = "<p>Block ini tidak berisi transaksi.</p>"

    body = f"""
    <div class="card">
      <div class="card-header">
        <div class="card-title">Detail Block #{header['index']}</div>
        <span class="tag">Explorer View</span>
      </div>
      <p>Hash:</p>
      <p><code>{hash_}</code></p>
      <p style="margin-top:8px;">Prev hash:</p>
      <p><code>{header['prev_hash']}</code></p>
      <p class="hint" style="margin-top:10px;">
        Konsepnya sama seperti blockchain.com explorer: tiap block punya hash unik,
        terhubung ke block sebelumnya via prev_hash.
      </p>
    </div>

    {tx_html}
    """
    html = wrap_page(f"Block {block_index}", "blocks", body)
    return render_template_string(html)


@app.route("/utxo")
def utxo_page():
    utxo_printable = pretty_utxo_dict(utxo_set)
    import json as _json

    utxo_text = _json.dumps(utxo_printable, indent=2)

    body = f"""
    <div class="card">
      <div class="card-header">
        <div class="card-title">UTXO Set</div>
        <span class="tag">Unspent Outputs</span>
      </div>
      <pre>{utxo_text}</pre>
      <p class="hint">
        Mirip dengan "unspent outputs" di Bitcoin: hanya UTXO yang ada di sini yang bisa dipakai
        sebagai input transaksi berikutnya.
      </p>
    </div>
    """
    html = wrap_page("UTXO", "utxo", body)
    return render_template_string(html)


@app.route("/tx/history")
def tx_history():
    items = []
    for b in blockchain:
        idx = b["header"]["index"]
        for tx in b["transactions"]:
            items.append((idx, b["hash"], tx))

    history_html = ""
    for idx, block_hash, tx in items:
        sender = tx.get("sender", "-")
        outputs = ", ".join(
            [f"{o['amount']} BTC → {o['address']}" for o in tx.get("outputs", [])]
        )
        fee = tx.get("fee", 0)
        txid = tx.get("txid", "-")
        history_html += f"""
        <div class="card">
          <div class="card-header">
            <div class="card-title">TX {txid[:14]}...</div>
            <span class="tag">Block #{idx}</span>
          </div>
          <p class="tx-meta">TXID: <code>{txid}</code></p>
          <p class="balance-label" style="margin-top:6px;">Sender</p>
          <p class="tx-meta"><code>{sender}</code></p>
          <p class="balance-label" style="margin-top:8px;">Outputs</p>
          <p>{outputs}</p>
          <p class="balance-label" style="margin-top:8px;">Fee</p>
          <p>{fee} BTC</p>
        </div>
        """

    if not history_html:
        history_html = "<p>Belum ada transaksi yang tercatat.</p>"

    body = history_html
    html = wrap_page("Transactions", "history", body)
    return render_template_string(html)


@app.route("/check_chain")
def check_chain_route():
    ok = is_chain_valid()
    status_text = (
        "Blockchain VALID (hash, prev_hash, dan PoW konsisten)."
        if ok
        else "Blockchain TIDAK VALID / terdeteksi modifikasi."
    )
    status_class = "tx-ok" if ok else "tx-bad"

    body = f"""
    <div class="card">
      <div class="card-header">
        <div class="card-title">Security Check</div>
        <span class="tag">Network Security</span>
      </div>
      <p class="{status_class}"><b>{status_text}</b></p>
      <p class="hint">
        Fitur ini mirip konsep verifikasi node di jaringan Bitcoin: setiap block dicek kembali hash-nya
        dan keterkaitan prev_hash-nya, plus memastikan PoW masih valid.
      </p>
    </div>
    """
    html = wrap_page("Security", "check", body)
    return render_template_string(html)


if __name__ == "__main__":
    print("Buyer Address      :", buyer_addr)
    print("Seller Address     :", seller_addr)
    print("Marketplace Address:", market_addr)
    print("Running on http://127.0.0.1:5000")
    app.run(debug=True)
